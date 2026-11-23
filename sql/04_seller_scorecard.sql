-- Seller scorecard (sellers with 50+ delivered orders), worst bad-review rate first
SELECT
    main_seller_id                                 AS seller_id,
    ANY_VALUE(seller_state)                        AS seller_state,
    COUNT(*)                                       AS orders,
    ROUND(SUM(items_value), 0)                     AS gmv_brl,
    ROUND(AVG(review_score), 2)                    AS avg_review,
    ROUND(100.0 * AVG(bad_review::INT), 1)         AS pct_bad_reviews,
    ROUND(100.0 * AVG(is_late::INT), 1)            AS pct_late,
    ROUND(AVG(delivery_days), 1)                   AS avg_delivery_days
FROM order_facts
WHERE order_status = 'delivered' AND delivered_at IS NOT NULL
GROUP BY main_seller_id
HAVING COUNT(*) >= 50
ORDER BY pct_bad_reviews DESC;
