import unittest

from src.matcher import (
    calculate_match_score,
    find_best_match,
    normalize_text,
)


class TestMatcher(unittest.TestCase):

    def setUp(self):
        self.website_location = {
            "name": "Bellhaven of Tiffin",
            "address": "45 St Lawrence Dr",
            "city": "Tiffin",
            "state": "OH",
            "zip": "44883",
        }

        self.crm_account = {
            "account_id": "account-1",
            "name": "Bellhaven of Tiffin",
            "billing_street": "45 St Lawrence Dr",
            "billing_city": "Tiffin",
            "billing_state": "OH",
            "billing_zip": "44883",
        }

    def test_normalize_text(self):
        result = normalize_text("45 St. Lawrence Dr.")

        self.assertEqual(result, "45stlawrencedr")

    def test_exact_location_is_strong_match(self):
        evidence = calculate_match_score(
            self.website_location,
            self.crm_account,
        )

        self.assertTrue(evidence["city_match"])
        self.assertTrue(evidence["state_match"])
        self.assertTrue(evidence["zip_match"])
        self.assertTrue(evidence["address_match"])
        self.assertGreaterEqual(evidence["score"], 8.5)

    def test_find_best_match(self):
        result = find_best_match(
            self.website_location,
            [self.crm_account],
        )

        self.assertEqual(
            result["classification"],
            "matched",
        )

        self.assertEqual(
            result["account"]["account_id"],
            "account-1",
        )

    def test_unrelated_location_becomes_create(self):
        unrelated_location = {
            "name": "Bellhaven of Batavia",
            "address": "2000 Hospital Dr",
            "city": "Batavia",
            "state": "OH",
            "zip": "45103",
        }

        result = find_best_match(
            unrelated_location,
            [self.crm_account],
        )

        self.assertEqual(
            result["classification"],
            "create",
        )
        self.assertIsNone(result["account"])


if __name__ == "__main__":
    unittest.main()