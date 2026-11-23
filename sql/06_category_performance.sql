-- Category performance (categories with 500+ delivered orders), lowest-rated first
SELECT
    main_category                                  AS category,
    COUNT(*)                                       AS orders,
    ROUND(SUM(items_value), 0)                     AS gmv_brl,
    ROUND(AVG(review_score), 2)                    AS avg_review,
    ROUND(100.0 * AVG(bad_review::INT), 1)         AS pct_bad_reviews,
    ROUND(100.0 * AVG(is_late::INT), 1)            AS pct_late,
    ROUND(100.0 * MEDIAN(freight_ratio), 1)        AS median_freight_pct_of_price
FROM order_facts
WHERE order_status = 'delivered' AND delivered_at IS NOT NULL
GROUP BY main_category
HAVING COUNT(*) >= 500
ORDER BY avg_review;
