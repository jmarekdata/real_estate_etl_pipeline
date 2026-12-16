# Polish Real Estate Intelligence — Potok ELT i System Scoringu Inwestycyjnego

Zautomatyzowany system klasy **ELT (Extract, Load, Transform)** służący do masowej ekstrakcji, historyzacji (**SCD Type 2**), deduplikacji ofert oraz wielokryterialnej oceny inwestycyjnej mieszkań z **30 największych miast Polski**.

---

## Architektura Systemu

```text
[Otodom (__NEXT_DATA__ JSON + XPath fallback)]
                 │
                 ▼ (Scrapy + PostgresPipeline: batch insert + detekcja zmian cen)
      [PostgreSQL 15: schemat raw]
                 │
                 ▼ (dbt: czyszczenie, Regex fallback, klucz MD5)
      [dbt View: stg_listings]
                 │
                 ▼ (dbt: funkcje okna LAG/LEAD -> SCD Type 2)
      [dbt Table: dim_price_history]
                 │
                 ▼ (dbt: deduplikacja + dbt seed NBP + Score 0-100)
      [dbt Table: fct_listings_scored]
                 │
                 ▼ (Prezentacja, analityka percentylowa i symulator ROI)
      [Aplikacja Webowa: Streamlit (Docker :8501)]