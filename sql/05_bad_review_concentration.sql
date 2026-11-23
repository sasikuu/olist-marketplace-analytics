-- Are bad reviews concentrated in a small group of sellers?
-- Sellers with 20+ reviewed orders, split into 10 equal groups by bad-review rate (decile 1 = worst).
WITH per_seller AS (
    SELECT
        main_seller_id,
        COUNT(*)               AS orders,
        SUM(bad_review::INT)   AS bad_reviews
    FROM order_facts
    WHERE order_status = 'delivered' AND review_score IS NOT NULL
    GROUP BY main_seller_id
    HAVING COUNT(*) >= 20
),
ranked AS (
    SELECT *, NTILE(10) OVER (ORDER BY bad_reviews::DOUBLE / orders DESC) AS decile
    FROM per_seller
)
SELECT
    decile                                                             AS seller_decile,
    COUNT(*)                                                           AS sellers,
    SUM(orders)                                                        AS orders,
    ROUND(100.0 * SUM(bad_reviews) / SUM(orders), 1)                   AS pct_bad_reviews,
    ROUND(100.0 * SUM(bad_reviews) / SUM(SUM(bad_reviews)) OVER (), 1) AS pct_of_all_bad_reviews,
    ROUND(100.0 * SUM(orders) / SUM(SUM(orders)) OVER (), 1)           AS pct_of_all_orders
FROM ranked
GROUP BY decile
ORDER BY decile;
