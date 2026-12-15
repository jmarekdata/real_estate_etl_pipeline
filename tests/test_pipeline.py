import json
from scrapy.http import HtmlResponse, Request
from property_scraper.items import ListingItem
from property_scraper.spiders.otodom import OtodomSpider


def test_detect_city_from_url():
    spider = OtodomSpider()
    assert spider.detect_city_from_url("https://www.otodom.pl/pl/wyniki/sprzedaz/mieszkanie/mazowieckie/warszawa?page=1") == "Warszawa"
    assert spider.detect_city_from_url("https://www.otodom.pl/pl/wyniki/sprzedaz/mieszkanie/slaskie/bielsko-biala") == "Bielsko-Biała"
    assert spider.detect_city_from_url("https://www.otodom.pl/nieznane-miasto") is None


def test_parse_next_data_json():
    spider = OtodomSpider()
    mock_next_data = {
        "props": {
            "pageProps": {
                "data": {
                    "searchAds": {
                        "pagination": {"totalPages": 1},
                        "items": [
                            {
                                "slug": "test-mieszkanie-123",
                                "title": "Mieszkanie 2-pokoje Centrum",
                                "totalPrice": {"value": 550000},
                                "areaInSquareMeters": 48.5,
                                "roomsNumber": "TWO",
                                "images": [{"large": "https://ireland.apollo.olxcdn.com/v1/files/test.jpg"}],
                                "location": {
                                    "address": {
                                        "street": {"name": "ul. Piotrkowska"},
                                        "district": {"name": "Śródmieście"},
                                    }
                                },
                            }
                        ],
                    }
                }
            }
        }
    }
    html_body = f'<html><body><script id="__NEXT_DATA__" type="application/json">{json.dumps(mock_next_data)}</script></body></html>'
    url = "https://www.otodom.pl/pl/wyniki/sprzedaz/mieszkanie/lodzkie/lodz?page=1"
    response = HtmlResponse(url=url, body=html_body, encoding="utf-8", request=Request(url=url))

    results = list(spider.parse(response))
    assert len(results) == 1
    item = results[0]
    assert isinstance(item, ListingItem)
    assert item.source_portal == "otodom"
    assert item.offer_url == "https://www.otodom.pl/pl/oferta/test-mieszkanie-123"
    assert item.price_raw == "550000"
    assert item.area_raw == "48.5"
    assert item.rooms_raw == "2"
    assert "Śródmieście" in item.location_raw
    assert "Łódź" in item.location_raw
    assert item.image_url == "https://ireland.apollo.olxcdn.com/v1/files/test.jpg"