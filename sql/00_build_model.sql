-- Turn the raw Olist tables into clean, analysis-ready tables.
-- One row per order in order_facts, with delivery, shipping, seller and review attributes joined in.

CREATE OR REPLACE TABLE orders AS
SELECT
    order_id,
    customer_id,
    order_status,
    TRY_CAST(order_purchase_timestamp      AS TIMESTAMP) AS purchased_at,
    TRY_CAST(order_approved_at             AS TIMESTAMP) AS approved_at,
    TRY_CAST(order_delivered_carrier_date  AS TIMESTAMP) AS shipped_at,
    TRY_CAST(order_delivered_customer_date AS TIMESTAMP) AS delivered_at,
    TRY_CAST(order_estimated_delivery_date AS TIMESTAMP) AS estimated_at
FROM raw_orders;

CREATE OR REPLACE TABLE products AS
SELECT
    p.product_id,
    COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS category,
    p.product_weight_g   AS weight_g,
    p.product_photos_qty AS photos
FROM raw_products p
LEFT JOIN raw_category_translation t USING (product_category_name);

CREATE OR REPLACE TABLE order_items AS
SELECT
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    i.price,
    i.freight_value,
    COALESCE(p.category, 'unknown') AS category
FROM raw_order_items i
LEFT JOIN products p USING (product_id);

-- Some orders have several reviews; keep the most recently answered one.
CREATE OR REPLACE TABLE reviews AS
SELECT
    order_id,
    review_score,
    review_comment_message,
    TRY_CAST(review_creation_date AS TIMESTAMP) AS review_created_at
FROM raw_order_reviews
QUALIFY ROW_NUMBER() OVER (
    PARTITION BY order_id
    ORDER BY TRY_CAST(review_answer_timestamp AS TIMESTAMP) DESC NULLS LAST
) = 1;

CREATE OR REPLACE TABLE order_payments AS
SELECT
    order_id,
    SUM(payment_value)                  AS payment_value,
    MAX(payment_installments)           AS installments,
    ARG_MAX(payment_type, payment_value) AS main_payment_type
FROM raw_order_payments
GROUP BY order_id;

CREATE OR REPLACE TABLE order_facts AS
WITH items AS (
    SELECT
        order_id,
        COUNT(*)                    AS n_items,
        COUNT(DISTINCT seller_id)   AS n_sellers,
        SUM(price)                  AS items_value,
        SUM(freight_value)          AS freight_value,
        ARG_MAX(category, price)    AS main_category,
        ARG_MAX(seller_id, price)   AS main_seller_id
    FROM order_items
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.order_status,
    o.purchased_at,
    o.delivered_at,
    DATE_TRUNC('month', o.purchased_at)                         AS purchase_month,
    c.customer_unique_id,
    c.customer_state,
    s.seller_state,
    c.customer_state = s.seller_state                           AS same_state,
    i.n_items,
    i.n_sellers,
    i.items_value,
    i.freight_value,
    i.freight_value / NULLIF(i.items_value, 0)                  AS freight_ratio,
    i.main_category,
    i.main_seller_id,
    p.main_payment_type,
    p.installments,
    DATE_DIFF('day', o.purchased_at::DATE, o.estimated_at::DATE) AS promised_days,
    DATE_DIFF('day', o.purchased_at::DATE, o.delivered_at::DATE) AS delivery_days,
    DATE_DIFF('day', o.estimated_at::DATE, o.delivered_at::DATE) AS days_late,
    o.delivered_at::DATE > o.estimated_at::DATE                  AS is_late,
    r.review_score,
    r.review_score <= 2                                         AS bad_review
FROM orders o
JOIN items i USING (order_id)
JOIN raw_customers c USING (customer_id)
LEFT JOIN raw_sellers s ON s.seller_id = i.main_seller_id
LEFT JOIN order_payments p USING (order_id)
LEFT JOIN reviews r USING (order_id);
