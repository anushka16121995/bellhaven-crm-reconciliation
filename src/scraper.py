import html
import json
import re
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen


BASE_URL = "https://analyst-assessment-production.up.railway.app"
COMMUNITIES_URL = f"{BASE_URL}/communities"


class TextParser(HTMLParser):
    """
    Collects visible text from an HTML page.
    """

    def __init__(self):
        super().__init__()
        self.text_parts = []

    def handle_data(self, data):
        cleaned = data.strip()

        if cleaned:
            self.text_parts.append(cleaned)

    def get_text(self):
        return " ".join(self.text_parts)


def fetch_page(url):
    """
    Downloads one webpage and returns its HTML.
    """

    request = Request(
        url,
        headers={
            "User-Agent": "BellhavenCRMReconciliation/1.0"
        }
    )

    with urlopen(request, timeout=15) as response:
        return response.read().decode("utf-8")


def get_directory_links(page_html):
    """
    Extracts community detail-page links from one directory page.
    """

    pattern = (
        r'<h3>\s*<a href="([^"]+)">(.*?)</a>\s*</h3>\s*'
        r'<div class="city">([^,]+),\s*([A-Z]{2})</div>'
    )

    matches = re.findall(pattern, page_html, re.DOTALL)

    communities = []

    for path, name, city, state in matches:
        clean_name = html.unescape(name).strip()

        communities.append(
            {
                "path": path,
                "name": clean_name,
                "city": city.strip(),
                "state": state.strip(),
            }
        )

    return communities


def parse_detail_page(detail_html, community):
    """
    Extracts address, ZIP code, and care offerings
    from one community detail page.
    """

    text_parser = TextParser()
    text_parser.feed(detail_html)
    page_text = text_parser.get_text()

    city = community["city"]
    state = community["state"]

    address_pattern = (
        rf"Address\s+(.+?)\s+{re.escape(city)},\s*"
        rf"{re.escape(state)}\s+(\d{{5}})"
    )

    address_match = re.search(address_pattern, page_text)

    if not address_match:
        raise ValueError(
            f"Could not find address for {community['name']}"
        )

    street_address = address_match.group(1).strip()
    zip_code = address_match.group(2).strip()

    care_match = re.search(
        r"Care Offerings\s+(.+?)\s+Administrator",
        page_text
    )

    care_offerings = care_match.group(1).strip() if care_match else ""

    return {
        "source_url": urljoin(BASE_URL, community["path"]),
        "name": community["name"],
        "address": street_address,
        "city": city,
        "state": state,
        "zip": zip_code,
        "care_offerings": care_offerings,
    }


def scrape_all_communities():
    """
    Scrapes every Bellhaven community from all directory pages.
    """

    all_communities = []
    processed_urls = set()

    for page_number in range(1, 10):
        directory_url = f"{COMMUNITIES_URL}?page={page_number}"
        print(f"Reading directory page {page_number}...")

        page_html = fetch_page(directory_url)
        directory_links = get_directory_links(page_html)

        if not directory_links:
            break

        for community in directory_links:
            detail_url = urljoin(BASE_URL, community["path"])

            if detail_url in processed_urls:
                continue

            print(f"  Scraping {community['name']}...")

            detail_html = fetch_page(detail_url)
            location = parse_detail_page(detail_html, community)

            all_communities.append(location)
            processed_urls.add(detail_url)

    return all_communities


def save_locations(locations):
    """
    Saves scraped communities to data/locations.json.
    """

    project_root = Path(__file__).resolve().parents[1]
    data_directory = project_root / "data"
    output_file = data_directory / "locations.json"

    data_directory.mkdir(exist_ok=True)

    output_file.write_text(
        json.dumps(locations, indent=2),
        encoding="utf-8"
    )

    print(f"\nSaved {len(locations)} communities to {output_file}")


if __name__ == "__main__":
    locations = scrape_all_communities()
    save_locations(locations)