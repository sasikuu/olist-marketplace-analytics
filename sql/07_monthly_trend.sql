-- Monthly orders, GMV, lateness and reviews (months with 100+ orders)
SELECT
    purchase_month,
    COUNT(*)                                       AS orders,
    ROUND(SUM(items_value), 0)                     AS gmv_brl,
    ROUND(100.0 * AVG(is_late::INT), 1)            AS pct_late,
    ROUND(AVG(review_score), 2)                    AS avg_review
FROM order_facts
WHERE order_status = 'delivered' AND delivered_at IS NOT NULL
GROUP BY purchase_month
HAVING COUNT(*) >= 100
ORDER BY purchase_month;
