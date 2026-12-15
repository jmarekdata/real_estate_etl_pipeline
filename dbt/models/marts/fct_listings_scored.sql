WITH latest_per_url AS (
    SELECT * FROM {{ ref('dim_price_history') }} WHERE is_current = TRUE
),

portal_agg AS (
    SELECT
        property_fingerprint,
        COUNT(*) AS portal_listings_count,
        STRING_AGG(DISTINCT source_portal, ', ') AS listed_on_portals
    FROM latest_per_url
    GROUP BY property_fingerprint
),

deduplicated AS (
    SELECT
        l.property_fingerprint,
        l.offer_url AS primary_offer_url,
        l.source_portal AS primary_portal,
        l.title,
        l.city,
        l.district,
        l.area_sqm,
        l.rooms_count,
        l.price_pln,
        l.price_per_sqm,
        l.price_change_pln,
        l.price_change_pct,
        l.image_url,
        l.valid_from AS last_scraped_at,
        pa.portal_listings_count,
        pa.listed_on_portals,
        ROW_NUMBER() OVER (
            PARTITION BY l.property_fingerprint
            ORDER BY CASE WHEN l.source_portal = 'otodom' THEN 1 ELSE 2 END, l.valid_from ASC
        ) AS dedup_rank
    FROM latest_per_url l
    JOIN portal_agg pa ON l.property_fingerprint = pa.property_fingerprint
),

unique_properties AS (
    SELECT * FROM deduplicated WHERE dedup_rank = 1
),

market_benchmarks AS (
    SELECT
        up.*,
        ROUND(AVG(up.price_per_sqm) OVER (PARTITION BY up.city), 2) AS city_avg_sqm,
        COALESCE(nb.nbp_benchmark_sqm, 8500.00) AS nbp_benchmark_sqm
    FROM unique_properties up
    LEFT JOIN {{ ref('nbp_benchmarks') }} nb
        ON up.city = nb.city
),

scored AS (
    SELECT
        *,
        ROUND(((price_per_sqm - city_avg_sqm) / NULLIF(city_avg_sqm, 0)) * 100, 2) AS vs_city_avg_pct,
        ROUND(((price_per_sqm - nbp_benchmark_sqm) / nbp_benchmark_sqm) * 100, 2) AS vs_nbp_benchmark_pct,
        ROUND((nbp_benchmark_sqm - price_per_sqm) * area_sqm, 0) AS nbp_arbitrage_pln,
        ROUND(
            ((LEAST(95.0, GREATEST(38.0, nbp_benchmark_sqm * 0.0058)) * area_sqm * 12.0) / NULLIF(price_pln, 0)) * 100,
            2
        ) AS est_gross_yield_pct,
        CASE
            WHEN price_per_sqm <= nbp_benchmark_sqm * 0.95 THEN 'OKAZJA INWESTYCYJNA (Poniżej NBP)'
            WHEN price_per_sqm <= city_avg_sqm * 0.95 THEN 'PONIŻEJ ŚREDNIEJ MIASTA'
            WHEN price_per_sqm <= city_avg_sqm * 1.05 THEN 'CENA RYNKOWA'
            ELSE 'PRZEPŁACONA / PREMIUM'
        END AS investment_score
    FROM market_benchmarks
)

SELECT
    property_fingerprint,
    primary_portal,
    listed_on_portals,
    portal_listings_count,
    title,
    city,
    district,
    rooms_count,
    area_sqm,
    price_pln,
    price_per_sqm,
    price_change_pln,
    price_change_pct,
    city_avg_sqm,
    nbp_benchmark_sqm,
    vs_city_avg_pct,
    vs_nbp_benchmark_pct,
    nbp_arbitrage_pln,
    est_gross_yield_pct,
    LEAST(
        99,
        GREATEST(
            1,
            ROUND(
                0.45 * LEAST(100.0, GREATEST(0.0, 60.0 - (COALESCE(vs_nbp_benchmark_pct, 0) * 1.8))) +
                0.35 * LEAST(100.0, GREATEST(0.0, 55.0 - (COALESCE(vs_city_avg_pct, 0) * 1.6))) +
                0.20 * (
                    CASE
                        WHEN area_sqm BETWEEN 35 AND 62 AND rooms_count IN (2, 3) THEN 95.0
                        WHEN area_sqm BETWEEN 25 AND 80 THEN 80.0
                        ELSE 60.0
                    END
                ) +
                CASE WHEN COALESCE(price_change_pln, 0) < 0 THEN 10.0 ELSE 0.0 END
            )
        )
    )::INT AS investment_rating,
    investment_score,
    image_url,
    primary_offer_url,
    last_scraped_at
FROM scored
ORDER BY city ASC, price_per_sqm ASC
