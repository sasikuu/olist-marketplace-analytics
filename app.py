"""Streamlit dashboard: delivery performance, seller quality and bad-review risk on the Olist marketplace."""
import json
import sys
from pathlib import Path

import duckdb
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from ingest import DB_PATH  # noqa: E402

st.set_page_config(page_title="Olist Marketplace Health", layout="wide")


@st.cache_resource
def connect():
    return duckdb.connect(str(DB_PATH), read_only=True)


def q(sql: str, params=None) -> pd.DataFrame:
    return connect().execute(sql, params or []).df()


def sql_file(name: str) -> pd.DataFrame:
    return q((ROOT / "sql" / name).read_text())


st.title("Olist Marketplace Health")
st.caption("~100k real orders from Olist, a Brazilian online marketplace. What drives bad reviews: late deliveries, shipping, or sellers?")

o = sql_file("01_overview.sql").iloc[0]
cols = st.columns(5)
cols[0].metric("Delivered orders", f"{int(o.delivered_orders):,}")
cols[1].metric("Sellers", f"{int(o.sellers):,}")
cols[2].metric("Avg review", f"{o.avg_review} ★")
cols[3].metric("Bad reviews (1-2★)", f"{o.pct_bad_reviews}%")
cols[4].metric("Delivered late", f"{o.pct_late}%")

left, right = st.columns(2)
with left:
    st.subheader("Late delivery vs. bad reviews")
    late = sql_file("02_late_delivery_vs_reviews.sql")
    st.bar_chart(late, x="delivery_vs_promise", y="pct_bad_reviews")
with right:
    st.subheader("Monthly orders and late rate")
    trend = sql_file("07_monthly_trend.sql")
    st.line_chart(trend, x="purchase_month", y=["pct_late"])
    st.bar_chart(trend, x="purchase_month", y="orders", height=180)

st.subheader("Seller scorecard")
c1, c2 = st.columns([1, 3])
min_orders = c1.slider("Minimum delivered orders", 20, 500, 50, step=10)
states = ["All"] + q("SELECT DISTINCT seller_state FROM order_facts WHERE seller_state IS NOT NULL ORDER BY 1")["seller_state"].tolist()
state = c1.selectbox("Seller state", states)
scorecard = q("""
    SELECT main_seller_id AS seller_id, ANY_VALUE(seller_state) AS state, COUNT(*) AS orders,
           ROUND(AVG(review_score), 2) AS avg_review, ROUND(100.0 * AVG(bad_review::INT), 1) AS pct_bad_reviews,
           ROUND(100.0 * AVG(is_late::INT), 1) AS pct_late, ROUND(AVG(delivery_days), 1) AS avg_delivery_days
    FROM order_facts
    WHERE order_status = 'delivered' AND delivered_at IS NOT NULL AND (? = 'All' OR seller_state = ?)
    GROUP BY main_seller_id HAVING COUNT(*) >= ?
    ORDER BY pct_bad_reviews DESC""", [state, state, min_orders])
c2.dataframe(scorecard, hide_index=True, width="stretch", height=320)

left, right = st.columns(2)
with left:
    st.subheader("Shipping route")
    st.dataframe(sql_file("03_shipping_route.sql"), hide_index=True, width="stretch")
    st.subheader("Bad-review concentration by seller decile")
    st.bar_chart(sql_file("05_bad_review_concentration.sql"), x="seller_decile", y="pct_of_all_bad_reviews")
with right:
    st.subheader("Categories (lowest-rated first)")
    st.dataframe(sql_file("06_category_performance.sql"), hide_index=True, width="stretch", height=420)

metrics_path = ROOT / "reports" / "model_metrics.json"
st.divider()
st.subheader("Bad-review risk model")
if metrics_path.exists():
    m = json.loads(metrics_path.read_text())
    a, b, c = st.columns(3)
    a.metric("ROC AUC", m["roc_auc"])
    b.metric("Precision (model vs. 'flag late')", f"{m['model_precision']:.0%}", f"{(m['model_precision'] - m['baseline_precision']) * 100:+.1f} pts")
    c.metric("Recall (model vs. 'flag late')", f"{m['model_recall']:.0%}", f"{(m['model_recall'] - m['baseline_recall']) * 100:+.1f} pts")
    st.caption(f"Trained on {m['train_orders']:,} earlier orders, tested on the latest {m['test_orders']:,}; "
               f"both methods flag the same {m['orders_flagged']:,} orders.")
    st.bar_chart(pd.Series(m["top_features"], name="importance"), horizontal=True)
else:
    st.warning("Run `python src/model.py` to train the model.")
