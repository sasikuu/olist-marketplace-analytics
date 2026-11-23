-- Same-state vs. cross-state shipping: speed, lateness, freight cost and satisfaction
SELECT
    CASE WHEN same_state THEN 'same state' ELSE 'different state' END AS route,
    COUNT(*)                                       AS orders,
    ROUND(AVG(delivery_days), 1)                   AS avg_delivery_days,
    ROUND(100.0 * AVG(is_late::INT), 1)            AS pct_late,
    ROUND(100.0 * MEDIAN(freight_ratio), 1)        AS median_freight_pct_of_price,
    ROUND(AVG(review_score), 2)                    AS avg_review
FROM order_facts
WHERE order_status = 'delivered' AND delivered_at IS NOT NULL AND same_state IS NOT NULL
GROUP BY 1
ORDER BY 1;
