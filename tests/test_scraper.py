import unittest

from src.scraper import get_directory_links, parse_detail_page


class TestScraper(unittest.TestCase):

    def test_get_directory_links(self):
        html = """
        <div class="card">
            <h3>
                <a href="/communities/bellhaven-of-tiffin">
                    Bellhaven of Tiffin
                </a>
            </h3>
            <div class="city">Tiffin, OH</div>
        </div>
        """

        result = get_directory_links(html)

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["name"], "Bellhaven of Tiffin")
        self.assertEqual(result[0]["city"], "Tiffin")
        self.assertEqual(result[0]["state"], "OH")

    def test_parse_detail_page(self):
        detail_html = """
        <div class="wrap">
            <h1>Bellhaven of Tiffin</h1>

            <dl class="detail">
                <dt>Address</dt>
                <dd>
                    45 St Lawrence Dr<br>
                    Tiffin, OH 44883
                </dd>

                <dt>Care Offerings</dt>
                <dd>
                    <span>Short-Term Rehabilitation &amp; Nursing</span>
                </dd>

                <dt>Administrator</dt>
                <dd>Example Administrator</dd>
            </dl>
        </div>
        """

        community = {
            "path": "/communities/bellhaven-of-tiffin",
            "name": "Bellhaven of Tiffin",
            "city": "Tiffin",
            "state": "OH",
        }

        result = parse_detail_page(detail_html, community)

        self.assertEqual(result["name"], "Bellhaven of Tiffin")
        self.assertEqual(result["address"], "45 St Lawrence Dr")
        self.assertEqual(result["city"], "Tiffin")
        self.assertEqual(result["state"], "OH")
        self.assertEqual(result["zip"], "44883")
        self.assertIn("Short-Term Rehabilitation", result["care_offerings"])

    def test_invalid_detail_page_raises_error(self):
        community = {
            "path": "/communities/test",
            "name": "Test Community",
            "city": "Test City",
            "state": "OH",
        }

        with self.assertRaises(ValueError):
            parse_detail_page("<html></html>", community)


if __name__ == "__main__":
    unittest.main()