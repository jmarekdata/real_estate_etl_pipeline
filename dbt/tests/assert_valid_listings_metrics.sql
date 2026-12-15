SELECT
    property_fingerprint,
    price_pln,
    area_sqm,
    price_per_sqm,
    investment_rating
FROM {{ ref('fct_listings_scored') }}
WHERE price_pln <= 0
   OR area_sqm <= 0
   OR price_per_sqm <= 0
   OR investment_rating < 1
   OR investment_rating > 99