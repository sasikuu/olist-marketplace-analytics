"""Run the analysis queries in sql/ (01-07), save results as CSV, and draw the key charts."""
import duckdb
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from ingest import DB_PATH, ROOT

SQL_DIR = ROOT / "sql"
REPORTS = ROOT / "reports"
FIGS = REPORTS / "figures"
BLUE, RED, GREEN = "#4C72B0", "#C44E52", "#55A868"


def run_queries(con) -> dict:
    results = {}
    for path in sorted(SQL_DIR.glob("*.sql")):
        if path.name.startswith("00_"):
            continue
        df = con.execute(path.read_text()).df()
        df.to_csv(REPORTS / f"{path.stem}.csv", index=False)
        results[path.stem] = df
        print(f"\n=== {path.stem} ===\n{df.head(10).to_string(index=False)}")
    return results


def save(fig, name: str) -> None:
    fig.tight_layout()
    fig.savefig(FIGS / f"{name}.png", dpi=150)
    plt.close(fig)


def charts(r: dict) -> None:
    late = r["02_late_delivery_vs_reviews"]
    fig, ax = plt.subplots(figsize=(7.5, 4))
    colors = [GREEN if s[0] in "123" else RED for s in late["delivery_vs_promise"]]
    ax.bar(late["delivery_vs_promise"].str[3:], late["pct_bad_reviews"], color=colors)
    ax.set(title="Bad reviews (1-2 stars) by delivery vs. promised date", ylabel="% of orders with a bad review")
    ax.tick_params(axis="x", rotation=20)
    save(fig, "late_delivery_vs_bad_reviews")

    conc = r["05_bad_review_concentration"]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(conc["seller_decile"].astype(str), conc["pct_of_all_bad_reviews"], color=RED, label="% of bad reviews")
    ax.plot(conc["seller_decile"].astype(str), conc["pct_of_all_orders"], color=BLUE, marker="o", label="% of orders")
    ax.set(title="Share of bad reviews vs. orders by seller decile\n(sellers with 20+ reviewed orders; 1 = highest bad-review rate)",
           xlabel="Seller decile", ylabel="% of total")
    ax.legend()
    save(fig, "bad_review_concentration")

    route = r["03_shipping_route"].set_index("route")
    fig, axes = plt.subplots(1, 3, figsize=(9, 3.4))
    for ax, col, title in zip(axes, ["avg_delivery_days", "pct_late", "avg_review"],
                              ["Avg delivery days", "% delivered late", "Avg review"]):
        ax.bar(route.index, route[col], color=[BLUE, GREEN][: len(route)])
        ax.set_title(title)
        ax.tick_params(axis="x", rotation=15)
    fig.suptitle("Same-state vs. cross-state shipping")
    save(fig, "shipping_route")

    trend = r["07_monthly_trend"]
    fig, ax1 = plt.subplots(figsize=(8, 4))
    ax1.bar(trend["purchase_month"], trend["orders"], width=20, color=BLUE, alpha=0.7)
    ax1.set_ylabel("Delivered orders")
    ax2 = ax1.twinx()
    ax2.plot(trend["purchase_month"], trend["pct_late"], color=RED, marker="o")
    ax2.set_ylabel("% delivered late", color=RED)
    ax1.set_title("Monthly orders and late-delivery rate")
    save(fig, "monthly_trend")


def main() -> None:
    FIGS.mkdir(parents=True, exist_ok=True)
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        results = run_queries(con)
    charts(results)
    print(f"\nSaved CSVs to reports/ and charts to {FIGS}")


if __name__ == "__main__":
    main()
