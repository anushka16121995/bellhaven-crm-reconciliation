import unittest
from unittest.mock import Mock

from src.crm_client import CRMClient


class TestCRMClient(unittest.TestCase):

    def setUp(self):
        self.client = CRMClient(
            api_base_url="https://example.com/api/v1",
            token="test-token",
        )

    def test_list_accounts_reads_all_pages(self):
        self.client._request = Mock(
            side_effect=[
                {
                    "data": [
                        {"account_id": "account-1"},
                        {"account_id": "account-2"},
                    ],
                    "total": 3,
                },
                {
                    "data": [
                        {"account_id": "account-3"},
                    ],
                    "total": 3,
                },
            ]
        )

        accounts = self.client.list_accounts()

        self.assertEqual(len(accounts), 3)
        self.assertEqual(accounts[0]["account_id"], "account-1")
        self.assertEqual(accounts[2]["account_id"], "account-3")
        self.assertEqual(self.client._request.call_count, 2)

    def test_get_account(self):
        self.client._request = Mock(
            return_value={
                "account_id": "account-1",
                "name": "Bellhaven of Tiffin",
            }
        )

        result = self.client.get_account("account-1")

        self.assertEqual(result["name"], "Bellhaven of Tiffin")
        self.client._request.assert_called_once_with(
            "GET",
            "/accounts/account-1",
        )

    def test_update_account(self):
        self.client._request = Mock(
            return_value={"account_id": "account-1"}
        )

        self.client.update_account(
            "account-1",
            {"parent_id": "bellhaven-parent"},
        )

        self.client._request.assert_called_once_with(
            "PATCH",
            "/accounts/account-1",
            payload={"parent_id": "bellhaven-parent"},
        )

    def test_create_account(self):
        account = {
            "name": "Bellhaven of Batavia",
            "billing_city": "Batavia",
        }

        self.client._request = Mock(
            return_value={"account_id": "account-2"}
        )

        self.client.create_account(account)

        self.client._request.assert_called_once_with(
            "POST",
            "/accounts",
            payload=account,
        )


if __name__ == "__main__":
    unittest.main()