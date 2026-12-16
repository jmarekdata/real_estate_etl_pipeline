import logging
import os

import psycopg2
from itemadapter import ItemAdapter
from psycopg2.extras import execute_values

logger = logging.getLogger(__name__)


class PostgresPipeline:
    def __init__(self, batch_size=50):
        self.batch_size = batch_size
        self.conn = None
        self.buffer = []

    def open_spider(self):
        self.conn = psycopg2.connect(
            host=os.getenv("DB_HOST", "localhost"),
            port=os.getenv("DB_PORT", "5432"),
            dbname=os.getenv("DB_NAME", "real_estate"),
            user=os.getenv("DB_USER", "admin"),
            password=os.getenv("DB_PASSWORD", "adminpassword"),
        )
        with self.conn.cursor() as cur:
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
                    image_url TEXT,
                    raw_payload TEXT,
                    scraped_at TIMESTAMP
                );
            """)
            cur.execute("ALTER TABLE raw.listings ADD COLUMN IF NOT EXISTS image_url TEXT;")
            cur.execute("""
                CREATE INDEX IF NOT EXISTS idx_raw_listings_url_scraped
                ON raw.listings (offer_url, scraped_at DESC);
            """)
        self.conn.commit()

    def process_item(self, item):
        adapter = ItemAdapter(item)
        self.buffer.append((
            adapter.get("source_portal"),
            adapter.get("offer_url"),
            adapter.get("title"),
            adapter.get("price_raw"),
            adapter.get("area_raw"),
            adapter.get("rooms_raw"),
            adapter.get("location_raw"),
            adapter.get("image_url"),
            adapter.get("raw_payload"),
            adapter.get("scraped_at"),
        ))
        if len(self.buffer) >= self.batch_size:
            self._flush_buffer()
        return item

    def _flush_buffer(self):
        if not self.buffer or self.conn is None:
            return

        # Zabezpieczenie przed duplikatem tego samego URL w jednej paczce
        unique_by_url = {}
        for row in self.buffer:
            unique_by_url[row[1]] = row
        rows_to_insert = list(unique_by_url.values())

        insert_sql = """
            INSERT INTO raw.listings (
                source_portal, offer_url, title, price_raw,
                area_raw, rooms_raw, location_raw, image_url, raw_payload, scraped_at
            )
            SELECT
                v.source_portal, v.offer_url, v.title, v.price_raw,
                v.area_raw, v.rooms_raw, v.location_raw, v.image_url, v.raw_payload,
                v.scraped_at::TIMESTAMP
            FROM (VALUES %s) AS v(
                source_portal, offer_url, title, price_raw,
                area_raw, rooms_raw, location_raw, image_url, raw_payload, scraped_at
            )
            WHERE NOT EXISTS (
                SELECT 1 FROM (
                    SELECT price_raw
                    FROM raw.listings r
                    WHERE r.offer_url = v.offer_url
                    ORDER BY r.scraped_at DESC, r.id DESC
                    LIMIT 1
                ) last_seen
                WHERE last_seen.price_raw = v.price_raw
            );
        """

        try:
            with self.conn.cursor() as cur:
                execute_values(cur, insert_sql, rows_to_insert)
                inserted_count = cur.rowcount
            self.conn.commit()
            logger.info(
                f"Zapisano paczkę do Postgresa: {inserted_count} nowych/zmienionych z {len(rows_to_insert)} ofert."
            )
            self.buffer.clear()
        except Exception as e:
            self.conn.rollback()
            logger.error(f"Błąd zapisu paczki do Postgresa: {e}")
            raise

    def close_spider(self):
        self._flush_buffer()
        if self.conn and self.conn.closed == 0:
            self.conn.close()