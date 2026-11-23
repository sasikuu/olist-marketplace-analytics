# Olist Marketplace Health: what drives bad reviews?

On an online marketplace, a bad review hurts both the seller and buyers' trust in the platform. Using **~100k real orders from Olist**, a Brazilian online marketplace, this project builds a SQL data model from 9 linked tables and answers three questions:

1. **Delivery:** how much do late deliveries (vs. the promised date) drive 1–2★ reviews?
2. **Shipping:** do cross-state orders take longer, cost more in freight, and get worse reviews?
3. **Sellers:** are bad reviews spread evenly, or concentrated in a small group of sellers?

It then trains a model that flags orders likely to get a bad review, so a support team could contact those buyers first, and compares it against the simple rule "flag every late order".

## Results

**96,470 delivered orders · 2,959 sellers · average review 4.16★ · 12.8% bad reviews (1–2★) · 6.8% delivered late**

**1. Late delivery is the biggest driver of bad reviews.** Orders that arrive early get a bad review 9% of the time. One to three days late, that jumps to 32%; eight or more days late, to **79%**.

![Bad reviews by delivery vs. promised date](reports/figures/late_delivery_vs_bad_reviews.png)

**2. Cross-state orders are slower, pricier and rated lower.** Compared with same-state orders they take about twice as long (15.1 vs. 7.9 days), are late more often (8.0% vs. 4.5%), pay more freight relative to the item price (median 25.5% vs. 18.1%), and score lower (4.10 vs. 4.26★).

**3. A minority of sellers generate a disproportionate share of bad reviews.** Among sellers with 20+ reviewed orders, the worst 10% handle 7.4% of orders but produce 15.8% of bad reviews; the worst 20% handle 18.1% of orders and produce 31.2%.

![Bad-review concentration by seller decile](reports/figures/bad_review_concentration.png)

**4. Category matters too.** Office furniture is the lowest-rated large category (3.65★, 21.9% bad reviews).

**5. Predicting bad reviews.** Trained on orders up to May 2018 and tested on the 19,165 most recent orders, the model reaches ROC AUC 0.65. Flagging the same 3.4% of orders as the rule "flag every late order", it is slightly more precise (49.5% vs. 46.9%) and catches slightly more bad reviews (17.5% vs. 16.6%). The most important signals are lateness and the number of items in the order. The honest takeaway: **about 83% of bad reviews come from orders that were not late**, so structured order data alone can't explain most of them. Analysing the review text is the natural next step.

**Data quality:** the checks found 775 orders with no items, 551 duplicate reviews (kept the latest per order) and 8 delivered orders without a delivery date.

## How it works

| Step | Files | What it does |
|---|---|---|
| 1. Ingest | `src/ingest.py` | Loads the 8 raw CSVs into DuckDB and runs data-quality checks (duplicate keys, orders without items, missing delivery dates, duplicate reviews) |
| 2. Data model | `sql/00_build_model.sql` | Cleans timestamps, translates categories, keeps one review per order, aggregates payments, and builds `order_facts`: one row per order with delivery, shipping, seller and review attributes |
| 3. Analysis | `sql/01`–`07`, `src/analysis.py` | Late delivery vs. reviews, same- vs. cross-state shipping, seller scorecard, bad-review concentration by seller decile, category performance, monthly trend; saves CSVs and charts to `reports/` |
| 4. Model | `src/model.py` | Gradient-boosted classifier predicting 1–2★ reviews, with a time-based train/test split, baseline comparison and permutation feature importance |
| 5. Dashboard | `app.py` | Streamlit app with KPIs, trends, filterable seller scorecard and model results |

## Run it

```bash
python3.11 -m venv .venv && source .venv/bin/activate
pip install pandas duckdb scikit-learn matplotlib streamlit pyarrow
# put the Kaggle zip (or the CSVs) into data/
python src/ingest.py
python src/analysis.py
python src/model.py
streamlit run app.py
```

## Tech

Python · SQL (DuckDB) · pandas · scikit-learn · matplotlib · Streamlit

## Data

[Brazilian E-Commerce Public Dataset by Olist](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce), licensed CC BY-NC-SA 4.0. The raw data is not included in this repository.
