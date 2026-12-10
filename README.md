# Polish Real Estate Intelligence — Potok ELT i System Scoringu Inwestycyjnego

Zautomatyzowany system klasy **ELT (Extract, Load, Transform)** służący do masowej ekstrakcji, historyzacji (**SCD Type 2**), deduplikacji międzyportalowej oraz wielokryterialnej oceny inwestycyjnej ofert sprzedaży mieszkań z **30 największych miast Polski**.

---

## Architektura Systemu

```text
[Otodom / OLX (__NEXT_DATA__ + XPath)]
                 │
                 ▼ (Scrapy: ekstrakcja + detekcja zmian cen)
      [PostgreSQL 15: schemat raw]
                 │
                 ▼ (dbt: czyszczenie, Regex fallback, klucz MD5)
      [dbt View: stg_listings]
                 │
                 ▼ (dbt: funkcje okna LAG/LEAD -> SCD Type 2)
      [dbt Table: dim_price_history]
                 │
                 ▼ (dbt: deduplikacja + benchmarki NBP + Score 0-100)
      [dbt Table: fct_listings_scored]
                 │
                 ▼ (Prezentacja, analityka percentylowa i symulator ROI)
      [Aplikacja Webowa: Streamlit]
```

---

## Kluczowe komponenty

* **Ekstrakcja (`scraper/`)**: Pająki Scrapy parsujące JSON (`__NEXT_DATA__`) oraz XPath z Otodom i OLX dla 30 miast w Polsce.
* **Hurtownia danych (`PostgreSQL 15`)**: Konteneryzowana baza przechowująca surowe zrzuty oraz warstwę analityczną.
* **Transformacje i jakość danych (`dbt/`)**:
  * `stg_listings`: standaryzacja miast i dzielnic, fallbacki Regex dla metrażu, ceny i zdjęć, generowanie `property_fingerprint` (MD5).
  * `dim_price_history`: śledzenie historii zmian cen dla każdego URL w modelu SCD Type 2.
  * `fct_listings_scored`: deduplikacja ogłoszeń między portalami, wyznaczanie dyskonta względem benchmarków NBP, szacowanego rentowności najmu (`est_gross_yield_pct`) oraz wielokryterialnego Indeksu Inwestycyjnego (`0–100 pkt`).
  * `schema.yml`: automatyczne testy integralności (`unique`, `not_null`, `accepted_values`).
* **Frontend analityczny (`app.py`)**: Aplikacja w Streamlit z kartami ofert, rankingiem TOP 100 okazji, rozkładami percentylowymi oraz kalkulatorem ROI i cashflow kredytowego.

---

## Uruchomienie lokalne

```bash
# 1. Start bazy i usług w Dockerze
docker compose up -d

# 2. Przebudowa modeli dbt oraz testy jakości
docker compose run --rm dbt run --profiles-dir .
docker compose run --rm dbt test --profiles-dir .
```
