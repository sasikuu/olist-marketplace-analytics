"""Predict which delivered orders will get a bad review (1-2 stars), so support can reach out first.

Time-based split: train on earlier orders, test on the most recent 20%, the way it would be used in practice.
Baseline: flag every late order.
"""
import json

import duckdb
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.inspection import permutation_importance
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from ingest import DB_PATH, ROOT

BASE_NUMERIC = ["days_late", "delivery_days", "promised_days", "n_items", "n_sellers",
                "items_value", "freight_value", "freight_ratio", "installments"]
NUMERIC = BASE_NUMERIC + ["seller_past_bad_rate"]
CATEGORICAL = ["customer_state", "seller_state", "main_category", "main_payment_type", "same_state"]
SMOOTHING = 20  # pseudo-orders at the overall rate, so sellers with few orders aren't judged on noise


def load() -> pd.DataFrame:
    with duckdb.connect(str(DB_PATH), read_only=True) as con:
        df = con.execute(f"""
            SELECT purchased_at, bad_review, is_late, main_seller_id, {', '.join(BASE_NUMERIC + CATEGORICAL)}
            FROM order_facts
            WHERE order_status = 'delivered' AND delivered_at IS NOT NULL AND review_score IS NOT NULL
            ORDER BY purchased_at
        """).df()
    df[CATEGORICAL] = df[CATEGORICAL].astype(object).fillna("unknown").astype(str)
    df[BASE_NUMERIC] = df[BASE_NUMERIC].astype("float64")
    df["bad_review"] = df["bad_review"].astype(int)
    return df


def add_seller_history(train: pd.DataFrame, test: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Seller's bad-review rate from training-period orders only (leave-one-out on train, to avoid leakage)."""
    overall = train["bad_review"].mean()
    stats = train.groupby("main_seller_id")["bad_review"].agg(["sum", "count"])
    s = train["main_seller_id"].map(stats["sum"])
    c = train["main_seller_id"].map(stats["count"])
    train = train.assign(seller_past_bad_rate=(s - train["bad_review"] + SMOOTHING * overall) / (c - 1 + SMOOTHING))
    rate = (stats["sum"] + SMOOTHING * overall) / (stats["count"] + SMOOTHING)
    test = test.assign(seller_past_bad_rate=test["main_seller_id"].map(rate).fillna(overall))
    return train, test


def build_pipeline() -> Pipeline:
    pre = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="infrequent_if_exist", min_frequency=30, sparse_output=False), CATEGORICAL),
        ("num", "passthrough", NUMERIC),
    ])
    clf = HistGradientBoostingClassifier(max_iter=300, learning_rate=0.05, class_weight="balanced", random_state=0)
    return Pipeline([("pre", pre), ("clf", clf)])


def main() -> None:
    (ROOT / "models").mkdir(exist_ok=True)
    df = load()
    cut = int(len(df) * 0.8)
    train, test = add_seller_history(df.iloc[:cut], df.iloc[cut:])
    X_cols = NUMERIC + CATEGORICAL
    y_train, y_test = train["bad_review"], test["bad_review"]
    print(f"Train: {len(train):,} orders (to {train.purchased_at.max():%Y-%m-%d})  "
          f"Test: {len(test):,} orders  Bad-review rate in test: {y_test.mean():.1%}")

    base_pred = test["is_late"].astype(int)
    base_p, base_r = precision_score(y_test, base_pred), recall_score(y_test, base_pred)
    print(f"Baseline 'flag late orders': flags {base_pred.mean():.1%} of orders, precision {base_p:.1%}, recall {base_r:.1%}")

    model = build_pipeline().fit(train[X_cols], y_train)
    proba = model.predict_proba(test[X_cols])[:, 1]
    auc, ap = roc_auc_score(y_test, proba), average_precision_score(y_test, proba)

    k = max(int(base_pred.sum()), 1)
    top_k = np.zeros(len(test), dtype=int)
    top_k[np.argsort(-proba)[:k]] = 1
    model_p, model_r = precision_score(y_test, top_k), recall_score(y_test, top_k)
    print(f"Model: ROC AUC {auc:.3f}, average precision {ap:.3f}")
    print(f"Model flagging the same number of orders: precision {model_p:.1%}, recall {model_r:.1%}")

    imp = permutation_importance(model, test[X_cols], y_test, scoring="roc_auc", n_repeats=5, random_state=0)
    importance = (pd.Series(imp.importances_mean, index=X_cols).sort_values(ascending=False).round(4))
    print("\nWhat drives bad reviews (permutation importance, drop in ROC AUC):")
    print(importance.head(8).to_string())

    joblib.dump(model, ROOT / "models" / "bad_review_model.joblib")
    metrics = {
        "train_orders": len(train), "test_orders": len(test), "test_bad_review_rate": round(float(y_test.mean()), 4),
        "roc_auc": round(auc, 3), "average_precision": round(ap, 3),
        "orders_flagged": k,
        "baseline_precision": round(base_p, 3), "baseline_recall": round(base_r, 3),
        "model_precision": round(model_p, 3), "model_recall": round(model_r, 3),
        "top_features": importance.head(8).to_dict(),
    }
    (ROOT / "reports" / "model_metrics.json").write_text(json.dumps(metrics, indent=2))
    print("\nSaved models/bad_review_model.joblib and reports/model_metrics.json")


if __name__ == "__main__":
    main()
