from dataclasses import dataclass


@dataclass
class ListingItem:
    source_portal: str
    offer_url: str
    title: str
    price_raw: str
    area_raw: str
    rooms_raw: str
    location_raw: str
    image_url: str
    raw_payload: str
    scraped_at: str