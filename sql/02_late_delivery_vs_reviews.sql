-- How does delivering early or late compare with the promised date affect reviews?
SELECT
    CASE
        WHEN days_late <= -10 THEN '1: 10+ days early'
        WHEN days_late <= -1  THEN '2: 1-9 days early'
        WHEN days_late = 0    THEN '3: on promised day'
        WHEN days_late <= 3   THEN '4: 1-3 days late'
        WHEN days_late <= 7   THEN '5: 4-7 days late'
        ELSE                       '6: 8+ days late'
    END                                        AS delivery_vs_promise,
    COUNT(*)                                   AS orders,
    ROUND(AVG(review_score), 2)                AS avg_review,
    ROUND(100.0 * AVG(bad_review::INT), 1)     AS pct_bad_reviews
FROM order_facts
WHERE order_status = 'delivered' AND delivered_at IS NOT NULL AND review_score IS NOT NULL
GROUP BY 1
ORDER BY 1;
