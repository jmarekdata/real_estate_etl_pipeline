
  create view "real_estate"."analytical"."stg_listings__dbt_tmp"
    
    
  as (
    WITH raw_source AS (
    SELECT * FROM "real_estate"."raw"."listings"
),

extracted AS (
    SELECT
        id AS raw_id,
        source_portal,
        offer_url,
        TRIM(title) AS title,
        COALESCE(
            NULLIF(REGEXP_REPLACE(price_raw, '[^0-9]', '', 'g'), '')::NUMERIC(12, 2),
            NULLIF(REGEXP_REPLACE((REGEXP_MATCH(raw_payload, '(\d[\d\s\xa0]{4,10})\s*zł'))[1], '[^0-9]', '', 'g'), '')::NUMERIC(12, 2)
        ) AS price_pln,
        COALESCE(
            NULLIF(REPLACE(REGEXP_REPLACE(area_raw, '[^0-9.,]', '', 'g'), ',', '.'), '')::NUMERIC(8, 2),
            NULLIF(REPLACE((REGEXP_MATCH(title || ' ' || raw_payload, '(\d{2,3}(?:[.,]\d{1,2})?)\s*m[²2]'))[1], ',', '.'), '')::NUMERIC(8, 2)
        ) AS area_sqm,
        COALESCE(
            NULLIF(REGEXP_REPLACE(rooms_raw, '[^0-9]', '', 'g'), '')::INT,
            NULLIF((REGEXP_MATCH(title || ' ' || raw_payload, '(\d)\s*(?:poko|-poko)'))[1], '')::INT,
            2
        ) AS rooms_count,
        location_raw,
        COALESCE(
            NULLIF(TRIM(image_url), ''),
            (REGEXP_MATCH(raw_payload, '(https://ireland\.apollo\.olxcdn\.com/[^"''\s]+)'))[1]
        ) AS image_url,
        CASE
            WHEN location_raw ILIKE '%Warszawa%' OR offer_url ILIKE '%warszawa%' THEN 'Warszawa'
            WHEN location_raw ILIKE '%Kraków%' OR offer_url ILIKE '%krakow%' THEN 'Kraków'
            WHEN location_raw ILIKE '%Wrocław%' OR offer_url ILIKE '%wroclaw%' THEN 'Wrocław'
            WHEN location_raw ILIKE '%Łódź%' OR offer_url ILIKE '%lodz%' THEN 'Łódź'
            WHEN location_raw ILIKE '%Poznań%' OR offer_url ILIKE '%poznan%' THEN 'Poznań'
            WHEN location_raw ILIKE '%Gdańsk%' OR offer_url ILIKE '%gdansk%' THEN 'Gdańsk'
            WHEN location_raw ILIKE '%Szczecin%' OR offer_url ILIKE '%szczecin%' THEN 'Szczecin'
            WHEN location_raw ILIKE '%Lublin%' OR offer_url ILIKE '%lublin%' THEN 'Lublin'
            WHEN location_raw ILIKE '%Bydgoszcz%' OR offer_url ILIKE '%bydgoszcz%' THEN 'Bydgoszcz'
            WHEN location_raw ILIKE '%Białystok%' OR offer_url ILIKE '%bialystok%' THEN 'Białystok'
            WHEN location_raw ILIKE '%Katowice%' OR offer_url ILIKE '%katowice%' THEN 'Katowice'
            WHEN location_raw ILIKE '%Gdynia%' OR offer_url ILIKE '%gdynia%' THEN 'Gdynia'
            WHEN location_raw ILIKE '%Częstochowa%' OR offer_url ILIKE '%czestochowa%' THEN 'Częstochowa'
            WHEN location_raw ILIKE '%Radom%' OR offer_url ILIKE '%radom%' THEN 'Radom'
            WHEN location_raw ILIKE '%Sosnowiec%' OR offer_url ILIKE '%sosnowiec%' THEN 'Sosnowiec'
            WHEN location_raw ILIKE '%Toruń%' OR offer_url ILIKE '%torun%' THEN 'Toruń'
            WHEN location_raw ILIKE '%Kielce%' OR offer_url ILIKE '%kielce%' THEN 'Kielce'
            WHEN location_raw ILIKE '%Gliwice%' OR offer_url ILIKE '%gliwice%' THEN 'Gliwice'
            WHEN location_raw ILIKE '%Zabrze%' OR offer_url ILIKE '%zabrze%' THEN 'Zabrze'
            WHEN location_raw ILIKE '%Bytom%' OR offer_url ILIKE '%bytom%' THEN 'Bytom'
            WHEN location_raw ILIKE '%Olsztyn%' OR offer_url ILIKE '%olsztyn%' THEN 'Olsztyn'
            WHEN location_raw ILIKE '%Bielsko-Biała%' OR offer_url ILIKE '%bielsko-biala%' THEN 'Bielsko-Biała'
            WHEN location_raw ILIKE '%Rzeszów%' OR offer_url ILIKE '%rzeszow%' THEN 'Rzeszów'
            WHEN location_raw ILIKE '%Ruda Śląska%' OR offer_url ILIKE '%ruda-slaska%' THEN 'Ruda Śląska'
            WHEN location_raw ILIKE '%Rybnik%' OR offer_url ILIKE '%rybnik%' THEN 'Rybnik'
            WHEN location_raw ILIKE '%Tychy%' OR offer_url ILIKE '%tychy%' THEN 'Tychy'
            WHEN location_raw ILIKE '%Dąbrowa Górnicza%' OR offer_url ILIKE '%dabrowa-gornicza%' THEN 'Dąbrowa Górnicza'
            WHEN location_raw ILIKE '%Płock%' OR offer_url ILIKE '%plock%' THEN 'Płock'
            WHEN location_raw ILIKE '%Elbląg%' OR offer_url ILIKE '%elblag%' THEN 'Elbląg'
            WHEN location_raw ILIKE '%Opole%' OR offer_url ILIKE '%opole%' THEN 'Opole'
            ELSE 'Łódź'
        END AS city,
        CASE
            WHEN ARRAY_LENGTH(STRING_TO_ARRAY(location_raw, ','), 1) >= 3
                THEN TRIM(SPLIT_PART(location_raw, ',', 2))
            WHEN ARRAY_LENGTH(STRING_TO_ARRAY(location_raw, ','), 1) = 2
                THEN TRIM(SPLIT_PART(location_raw, ',', 1))
            ELSE 'Centrum'
        END AS raw_district,
        raw_payload,
        scraped_at
    FROM raw_source
),

cleaned AS (
    SELECT
        raw_id,
        source_portal,
        offer_url,
        title,
        price_pln,
        area_sqm,
        rooms_count,
        location_raw,
        image_url,
        city,
        CASE
            WHEN raw_district IS NULL OR raw_district = '' OR LOWER(raw_district) = LOWER(city)
                THEN 'Centrum'
            ELSE raw_district
        END AS district,
        raw_payload,
        scraped_at
    FROM extracted
    WHERE price_pln IS NOT NULL
      AND price_pln > 50000
      AND area_sqm IS NOT NULL
      AND area_sqm BETWEEN 10 AND 500
)

SELECT
    *,
    ROUND(price_pln / NULLIF(area_sqm, 0), 2) AS price_per_sqm,
    MD5(
        LOWER(city) || '|' ||
        LOWER(district) || '|' ||
        ROUND(area_sqm, 2)::TEXT || '|' ||
        COALESCE(rooms_count, 0)::TEXT || '|' ||
        ROUND(price_pln, -2)::TEXT
    ) AS property_fingerprint
FROM cleaned
  );