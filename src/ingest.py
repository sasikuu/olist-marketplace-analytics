"""Load the 9 raw Olist CSVs into DuckDB, build the cleaned model tables, and run data-quality checks."""
import os
import zipfile
from pathlib import Path

import duckdb
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DATA = Path(os.environ.get("OLIST_DATA_DIR", ROOT / "data"))
DB_PATH = DATA / "olist.duckdb"

RAW_FILES = {
    "raw_customers": "olist_customers_dataset.csv",
    "raw_sellers": "olist_sellers_dataset.csv",
    "raw_products": "olist_products_dataset.csv",
    "raw_category_translation": "product_category_name_translation.csv",
    "raw_orders": "olist_orders_dataset.csv",
    "raw_order_items": "olist_order_items_dataset.csv",
    "raw_order_payments": "olist_order_payments_dataset.csv",
    "raw_order_reviews": "olist_order_reviews_dataset.csv",
}

QUALITY_CHECKS = {
    "duplicate order_id in orders": "SELECT COUNT(*) - COUNT(DISTINCT order_id) FROM raw_orders",
    "orders with no items": "SELECT COUNT(*) FROM raw_orders o WHERE NOT EXISTS (SELECT 1 FROM raw_order_items i WHERE i.order_id = o.order_id)",
    "delivered orders missing delivery date": "SELECT COUNT(*) FROM orders WHERE order_status = 'delivered' AND delivered_at IS NULL",
    "extra reviews dropped (kept latest per order)": "SELECT (SELECT COUNT(*) FROM raw_order_reviews) - (SELECT COUNT(*) FROM reviews)",
    "items with unknown product category": "SELECT COUNT(*) FROM order_items WHERE category = 'unknown'",
    "items with price <= 0": "SELECT COUNT(*) FROM raw_order_items WHERE price <= 0",
}


def ensure_csvs() -> None:
    missing = [f for f in RAW_FILES.values() if not (DATA / f).exists()]
    if not missing:
        return
    bundle = next(iter(sorted(DATA.glob("*.zip"))), None)
    if bundle is None:
        raise SystemExit(f"Put the Olist zip (or its CSVs) in {DATA} first.")
    print(f"Unzipping {bundle.name} ...")
    with zipfile.ZipFile(bundle) as z:
        for member in z.namelist():
            if Path(member).name in missing:
                (DATA / Path(member).name).write_bytes(z.read(member))
    still_missing = [f for f in RAW_FILES.values() if not (DATA / f).exists()]
    if still_missing:
        raise SystemExit(f"Zip is missing: {still_missing}")


def main() -> None:
    ensure_csvs()
    with duckdb.connect(str(DB_PATH)) as con:
        for table, filename in RAW_FILES.items():
            df = pd.read_csv(DATA / filename, encoding="utf-8-sig", low_memory=False)
            con.register("df", df)
            con.execute(f"CREATE OR REPLACE TABLE {table} AS SELECT * FROM df")
            con.unregister("df")
            print(f"Loaded {table:<26} {len(df):>9,} rows")

        con.execute((ROOT / "sql" / "00_build_model.sql").read_text())
        for table in ["orders", "products", "order_items", "reviews", "order_payments", "order_facts"]:
            n = con.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0]
            print(f"Built  {table:<26} {n:>9,} rows")

        print("\nData-quality checks:")
        for label, sql in QUALITY_CHECKS.items():
            print(f"  {label:<48} {con.execute(sql).fetchone()[0]:>8,}")
    print(f"\nDatabase: {DB_PATH}")


if __name__ == "__main__":
    main()
