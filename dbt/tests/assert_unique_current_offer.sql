SELECT
    offer_url,
    COUNT(*) AS current_versions_count
FROM {{ ref('dim_price_history') }}
WHERE is_current = TRUE
GROUP BY offer_url
HAVING COUNT(*) > 1