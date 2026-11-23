-- Marketplace at a glance (delivered orders)
SELECT
    COUNT(*)                                       AS delivered_orders,
    COUNT(DISTINCT customer_unique_id)             AS customers,
    COUNT(DISTINCT main_seller_id)                 AS sellers,
    ROUND(SUM(items_value), 0)                     AS gmv_brl,
    ROUND(AVG(review_score), 2)                    AS avg_review,
    ROUND(100.0 * AVG(bad_review::INT), 1)         AS pct_bad_reviews,
    ROUND(100.0 * AVG(is_late::INT), 1)            AS pct_late,
    ROUND(AVG(delivery_days), 1)                   AS avg_delivery_days
FROM order_facts
WHERE order_status = 'delivered' AND delivered_at IS NOT NULL;
