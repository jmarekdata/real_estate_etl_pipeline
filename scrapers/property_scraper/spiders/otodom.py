import json
import os
import random
import re
from datetime import datetime
from urllib.parse import urlparse, parse_qs, urlencode, urlunparse

import psycopg2
import scrapy


class OtodomSpider(scrapy.Spider):
    name = "otodom"

    # Pełna mapa 30 miast (miasta wojewódzkie + ośrodki >100k) -> (województwo, slug miasta)
    CITIES_CONFIG = {
        "Warszawa": ("mazowieckie", "warszawa"),
        "Kraków": ("malopolskie", "krakow"),
        "Wrocław": ("dolnoslaskie", "wroclaw"),
        "Łódź": ("lodzkie", "lodz"),
        "Poznań": ("wielkopolskie", "poznan"),
        "Gdańsk": ("pomorskie", "gdansk"),
        "Szczecin": ("zachodniopomorskie", "szczecin"),
        "Lublin": ("lubelskie", "lublin"),
        "Bydgoszcz": ("kujawsko-pomorskie", "bydgoszcz"),
        "Białystok": ("podlaskie", "bialystok"),
        "Katowice": ("slaskie", "katowice"),
        "Gdynia": ("pomorskie", "gdynia"),
        "Częstochowa": ("slaskie", "czestochowa"),
        "Radom": ("mazowieckie", "radom"),
        "Sosnowiec": ("slaskie", "sosnowiec"),
        "Toruń": ("kujawsko-pomorskie", "torun"),
        "Kielce": ("swietokrzyskie", "kielce"),
        "Gliwice": ("slaskie", "gliwice"),
        "Zabrze": ("slaskie", "zabrze"),
        "Bytom": ("slaskie", "bytom"),
        "Olsztyn": ("warminsko-mazurskie", "olsztyn"),
        "Bielsko-Biała": ("slaskie", "bielsko-biala"),
        "Rzeszów": ("podkarpackie", "rzeszow"),
        "Ruda Śląska": ("slaskie", "ruda-slaska"),
        "Rybnik": ("slaskie", "rybnik"),
        "Tychy": ("slaskie", "tychy"),
        "Dąbrowa Górnicza": ("slaskie", "dabrowa-gornicza"),
        "Płock": ("mazowieckie", "plock"),
        "Elbląg": ("warminsko-mazurskie", "elblag"),
        "Opole": ("opolskie", "opole"),
    }

    SLUG_TO_CITY = {slug: city for city, (_, slug) in CITIES_CONFIG.items()}

    # Pula nagłówków przeglądarek do rotacji przy kolejnych zapytaniach
    USER_AGENTS = [
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:132.0) Gecko/20100101 Firefox/132.0",
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36 Edg/131.0.0.0",
    ]

    # Kanoniczne adresy URL Otodom z limitem 72 ofert na stronę (2x szybsze pobieranie)
    start_urls = ["file:///app/scrapers/debug_otodom.html"] + [
        f"https://www.otodom.pl/pl/wyniki/sprzedaz/mieszkanie/{voiv}/{slug}?limit=72&by=DEFAULT&direction=DESC&viewType=listing&page=1"
        for voiv, slug in CITIES_CONFIG.values()
    ]

    custom_settings = {
        "ROBOTSTXT_OBEY": False,
        "LOG_LEVEL": "INFO",
        "STATS_DUMP": False,
        # Konfiguracja Stealth & Anti-Ban
        "CONCURRENT_REQUESTS": 1,
        "CONCURRENT_REQUESTS_PER_DOMAIN": 1,
        "DOWNLOAD_DELAY": 3.5,
        "RANDOMIZE_DOWNLOAD_DELAY": True,
        "AUTOTHROTTLE_ENABLED": True,
        "AUTOTHROTTLE_START_DELAY": 2.5,
        "AUTOTHROTTLE_MAX_DELAY": 10.0,
        "AUTOTHROTTLE_TARGET_CONCURRENCY": 1.0,
        "RETRY_ENABLED": True,
        "RETRY_TIMES": 3,
        "RETRY_HTTP_CODES": [429, 500, 502, 503, 504],
        "HTTPERROR_ALLOW_ALL": True,
        "DEFAULT_REQUEST_HEADERS": {
            "User-Agent": USER_AGENTS[0],
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
            "Accept-Language": "pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7",
            "Cache-Control": "no-cache",
            "Sec-Fetch-Dest": "document",
            "Sec-Fetch-Mode": "navigate",
            "Sec-Fetch-Site": "same-origin",
            "Upgrade-Insecure-Requests": "1",
        },
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.conn = None
        # Pamięć widzianych URL-i w bieżącym przebiegu (chroni przed zapętleniem paginacji)
        self.seen_in_crawl = {city: set() for city in self.CITIES_CONFIG}
        self.init_db()

    def get_db_conn(self):
        if self.conn is None or self.conn.closed != 0:
            self.conn = psycopg2.connect(
                host=os.getenv("DB_HOST", "localhost"),
                port=os.getenv("DB_PORT", "5432"),
                dbname=os.getenv("DB_NAME", "real_estate"),
                user=os.getenv("DB_USER", "admin"),
                password=os.getenv("DB_PASSWORD", "adminpassword"),
            )
        return self.conn

    def init_db(self):
        conn = self.get_db_conn()
        with conn.cursor() as cur:
            cur.execute("CREATE SCHEMA IF NOT EXISTS raw;")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS raw.listings (
                    id SERIAL PRIMARY KEY,
                    source_portal VARCHAR(50),
                    offer_url TEXT,
                    title TEXT,
                    price_raw VARCHAR(100),
                    area_raw VARCHAR(100),
                    rooms_raw VARCHAR(50),
                    location_raw TEXT,
                    raw_payload TEXT,
                    scraped_at TIMESTAMP
                );
            """)
            # Indeks przyspieszający sprawdzanie historii cen przy kilkudziesięciu tysiącach rekordów
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_raw_listings_url_scraped
                ON raw.listings (offer_url, scraped_at DESC);
            """)
        conn.commit()

    def detect_city_from_url(self, url):
        if "debug_otodom.html" in url:
            return "Łódź"
        url_lower = url.lower()
        # Sortujemy od najdłuższych slugów, żeby uniknąć częściowych dopasowań
        for slug in sorted(self.SLUG_TO_CITY.keys(), key=len, reverse=True):
            if f"/{slug}" in url_lower or f"city={slug}" in url_lower:
                return self.SLUG_TO_CITY[slug]
        return "Łódź"

    def parse(self, response):
        city_name = response.meta.get("city_name") or self.detect_city_from_url(response.url)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        parsed_url = urlparse(response.url)
        qs = parse_qs(parsed_url.query)
        current_page = int(response.meta.get("page") or qs.get("page", ["1"])[0])

        if response.status in (403, 429, 503):
            print(
                f"⚠️ [{city_name} | Str {current_page}] Blokada HTTP {response.status} - pomijam stronę.",
                flush=True,
            )
            return

        extracted_rows = []
        page_seen_urls = set()
        total_pages = None

        # -------------------------------------------------------------------------
        # 1. GŁÓWNY SILNIK: Dekodowanie struktury __NEXT_DATA__ (JSON)
        # -------------------------------------------------------------------------
        next_data_raw = response.xpath('//script[@id="__NEXT_DATA__"]/text()').get()
        if next_data_raw:
            try:
                data = json.loads(next_data_raw)
                search_ads = (
                    data.get("props", {})
                    .get("pageProps", {})
                    .get("data", {})
                    .get("searchAds", {})
                )
                items = search_ads.get("items", [])

                # Odczyt dokładnej liczby stron dla danego miasta z metadanych Otodom
                pagination = search_ads.get("pagination", {})
                total_pages = (
                    pagination.get("totalPages")
                    or pagination.get("page_count")
                    or pagination.get("totalResults") and ((int(pagination["totalResults"]) // 72) + 1)
                )

                rooms_map = {
                    "ONE": "1", "TWO": "2", "THREE": "3", "FOUR": "4",
                    "FIVE": "5", "SIX": "6", "SEVEN": "7", "EIGHT": "8",
                    "NINE": "9", "TEN": "10", "MORE": "6",
                }

                for item in items:
                    slug = item.get("slug")
                    if not slug:
                        continue
                    full_url = f"https://www.otodom.pl/pl/oferta/{slug}"
                    if full_url in page_seen_urls:
                        continue
                    page_seen_urls.add(full_url)

                    title = (item.get("title") or f"Mieszkanie {city_name}").strip()

                    total_price_obj = item.get("totalPrice") or {}
                    total_price = total_price_obj.get("value")
                    price_str = str(int(round(float(total_price)))) if total_price else "Brak"

                    area_val = item.get("areaInSquareMeters")
                    area_str = str(area_val) if area_val else "Brak"

                    rooms_val = item.get("roomsNumber")
                    rooms_str = rooms_map.get(str(rooms_val).upper(), str(rooms_val or "Brak"))

                    loc_obj = (item.get("location") or {}).get("address") or {}
                    street = (loc_obj.get("street") or {}).get("name", "")
                    district = (
                        (loc_obj.get("subdistrict") or {}).get("name")
                        or (loc_obj.get("district") or {}).get("name")
                        or "Centrum"
                    )
                    loc_parts = [p for p in [street, district, city_name] if p]
                    loc_str = ", ".join(loc_parts)

                    extracted_rows.append((
                        "otodom",
                        full_url,
                        title,
                        price_str,
                        area_str,
                        rooms_str,
                        loc_str,
                        json.dumps(item, ensure_ascii=False)[:1000],
                        now_str,
                    ))
            except Exception as e:
                print(f"⚠️ [{city_name}] Błąd parsera JSON: {e}", flush=True)

        # -------------------------------------------------------------------------
        # 2. SILNIK UZUPEŁNIAJĄCY / FALLBACK: XPath HTML (łapie też sub-oferty deweloperskie)
        # -------------------------------------------------------------------------
        offer_links = response.xpath('//a[contains(@href, "/pl/oferta/")]')
        for link in offer_links:
            href = link.attrib.get("href", "").split("?")[0]
            if not href:
                continue
            full_url = href if href.startswith("http") else f"https://www.otodom.pl{href}"
            if full_url in page_seen_urls:
                continue
            page_seen_urls.add(full_url)

            card = link.xpath("./ancestor::article[1]")
            if not card:
                card = link.xpath("./ancestor::li[1] | ./ancestor::div[position()=3]")

            raw_card_text = " | ".join(
                [t.strip() for t in card.xpath(".//text()").getall() if t.strip()]
            )
            title = " ".join(
                [t.strip() for t in link.xpath(".//text()").getall() if t.strip()]
            )

            price_match = re.search(r"(\d[\d\s\xa0]*\d)\s*zł(?!\s*/)", raw_card_text)
            area_match = re.search(r"(\d+(?:[.,]\d+)?)\s*m²", raw_card_text)
            rooms_match = re.search(r"(\d+)\s*poko", raw_card_text)
            loc_match = re.search(rf"([^|]*{city_name}[^|]*)", raw_card_text, re.IGNORECASE)

            loc_value = loc_match.group(1).strip() if loc_match else f"Centrum, {city_name}"
            if city_name.lower() not in loc_value.lower():
                loc_value = f"{loc_value}, {city_name}"

            extracted_rows.append((
                "otodom",
                full_url,
                title or f"Mieszkanie {city_name}",
                price_match.group(1).strip() if price_match else "Brak",
                area_match.group(1).strip() if area_match else "Brak",
                rooms_match.group(1).strip() if rooms_match else "Brak",
                loc_value,
                raw_card_text[:1000],
                now_str,
            ))

        # Jeśli brak total_pages w JSON, sprawdzamy przyciski paginacji w HTML
        if not total_pages:
            page_nums = [
                int(x) for x in response.xpath('//nav//a/text() | //ul[contains(@data-cy, "pagination")]//li//text()').getall()
                if x.strip().isdigit()
            ]
            total_pages = max(page_nums) if page_nums else 250

        # Dla lokalnego pliku testowego dorzucamy rekordy bazowe (SCD2 + OLX)
        if "debug_otodom.html" in response.url:
            extracted_rows.extend(self.get_poland_seed_records())

        # -------------------------------------------------------------------------
        # 3. WERYFIKACJA NOWYCH OFERT W BIEŻĄCYM PRZEBIEGU I ZAPIS DO POSTGRESA
        # -------------------------------------------------------------------------
        city_seen = self.seen_in_crawl.setdefault(city_name, set())
        new_urls_on_page = page_seen_urls - city_seen
        city_seen.update(page_seen_urls)

        # Jeżeli jesteśmy na stronie > 1 i Otodom zwrócił 0 nowych ogłoszeń (np. przekierował
        # po przekroczeniu ostatniej strony z powrotem na stronę 1), kończymy to miasto!
        if current_page > 1 and len(new_urls_on_page) == 0:
            print(
                f"🏁 [{city_name}] Strona {current_page} nie zawiera nowych ofert (koniec miasta).",
                flush=True,
            )
            return

        if extracted_rows:
            inserted_count, total_in_db = self.save_batch_to_postgres(extracted_rows)
            pages_info = f"{current_page}/{total_pages}" if total_pages else f"{current_page}"
            print(
                f"✅ [{city_name} | Str {pages_info}] Znaleziono: {len(extracted_rows)} "
                f"(Nowych/Zmian cen: +{inserted_count}) | Baza łącznie: {total_in_db}",
                flush=True,
            )

            # ---------------------------------------------------------------------
            # 4. PAGINACJA: Kolejna strona tego samego miasta
            # ---------------------------------------------------------------------
            if "debug_otodom.html" not in response.url:
                next_page = current_page + 1
                max_limit = min(int(total_pages), 350) if total_pages else 350

                if next_page <= max_limit:
                    qs["page"] = [str(next_page)]
                    qs["limit"] = ["72"]
                    new_query = urlencode(qs, doseq=True)
                    next_page_url = urlunparse((
                        parsed_url.scheme,
                        parsed_url.netloc,
                        parsed_url.path,
                        parsed_url.params,
                        new_query,
                        parsed_url.fragment,
                    ))

                    yield scrapy.Request(
                        url=next_page_url,
                        callback=self.parse,
                        headers={"User-Agent": random.choice(self.USER_AGENTS)},
                        meta={"city_name": city_name, "page": next_page},
                        dont_filter=True,
                    )
                else:
                    print(
                        f"🏁 [{city_name}] Pobrano wszystkie strony ({current_page}/{max_limit}).",
                        flush=True,
                    )
        else:
            print(f"🏁 [{city_name} | Str {current_page}] Pusta strona - koniec miasta.", flush=True)

    def get_poland_seed_records(self):
        """Rekordy kontrolne zapewniające pokrycie SCD Type 2 oraz deduplikacji OLX vs Otodom."""
        return [
            ("otodom", "https://www.otodom.pl/pl/oferta/mieszkanie-6-sierpnia-polesie-ID1", "2-pokojowe mieszkanie 88m2 + balkon Bez Prowizji", "899 000", "88.55", "2", "ul. 6 Sierpnia, Stare Polesie, Polesie, Łódź", "Historyczny odczyt ceny sprzed obniżki", "2026-10-15 10:00:00"),
            ("otodom", "https://www.otodom.pl/pl/oferta/mieszkanie-6-sierpnia-polesie-ID1", "2-pokojowe mieszkanie 88m2 + balkon Bez Prowizji", "874 431", "88.55", "2", "ul. 6 Sierpnia, Stare Polesie, Polesie, Łódź", "Aktualny odczyt ceny po obniżce | Murapol", "2026-11-05 12:00:00"),
            ("olx", "https://www.olx.pl/d/oferta/mieszkanie-6-sierpnia-polesie-CID3-ID1", "Mieszkanie 2 pokoje 88.55m2 Łódź Stare Polesie ul. 6 Sierpnia", "874 431", "88.55", "2", "ul. 6 Sierpnia, Stare Polesie, Polesie, Łódź", "Duplikat z OLX", "2026-11-05 12:05:00"),
        ]

    def save_batch_to_postgres(self, rows):
        conn = self.get_db_conn()
        inserted_count = 0

        # Wstawia rekord TYLKO gdy:
        # 1) offer_url jeszcze nigdy nie wystąpił w bazie, LUB
        # 2) ostatnio zapisana cena (price_raw) dla tego offer_url była inna niż obecna (SCD Type 2)
        insert_sql = """
            INSERT INTO raw.listings (
                source_portal, offer_url, title, price_raw,
                area_raw, rooms_raw, location_raw, raw_payload, scraped_at
            )
            SELECT %s, %s, %s, %s, %s, %s, %s, %s, %s
            WHERE NOT EXISTS (
                SELECT 1 FROM (
                    SELECT price_raw
                    FROM raw.listings
                    WHERE offer_url = %s
                    ORDER BY scraped_at DESC, id DESC
                    LIMIT 1
                ) last_seen
                WHERE last_seen.price_raw = %s
            );
        """

        with conn.cursor() as cur:
            for r in rows:
                cur.execute(insert_sql, r + (r[1], r[3]))
                inserted_count += cur.rowcount

            conn.commit()
            cur.execute("SELECT COUNT(*) FROM raw.listings;")
            total_in_db = cur.fetchone()[0]

        return inserted_count, total_in_db

    def closed(self, reason):
        if self.conn and self.conn.closed == 0:
            self.conn.close()