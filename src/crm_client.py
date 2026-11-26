import json
import os
from urllib.parse import urlencode
from urllib.request import Request, urlopen


DEFAULT_API_BASE_URL = (
    "https://analyst-assessment-production.up.railway.app/api/v1"
)


class CRMClient:
    def __init__(self, api_base_url=None, token=None):
        self.api_base_url = (
            api_base_url
            or os.getenv("BELLHAVEN_API_BASE_URL")
            or DEFAULT_API_BASE_URL
        )

        self.token = token or os.getenv("BELLHAVEN_API_TOKEN")

        if not self.token:
            raise ValueError(
                "BELLHAVEN_API_TOKEN environment variable is required"
            )

    def _request(self, method, path, payload=None):
        url = f"{self.api_base_url}{path}"

        body = None

        if payload is not None:
            body = json.dumps(payload).encode("utf-8")

        headers = {
            "Authorization": f"Bearer {self.token}",
            "Accept": "application/json",
        }

        if body is not None:
            headers["Content-Type"] = "application/json"

        request = Request(
            url=url,
            data=body,
            headers=headers,
            method=method,
        )

        with urlopen(request, timeout=30) as response:
            response_body = response.read().decode("utf-8")

            if not response_body:
                return {}

            return json.loads(response_body)

    def list_accounts(self):
        """
        Reads all CRM accounts across all pages.
        """

        accounts = []
        page = 1
        page_size = 200

        while True:
            query = urlencode(
                {
                    "page": page,
                    "page_size": page_size,
                }
            )

            response = self._request(
                "GET",
                f"/accounts?{query}",
            )

            page_accounts = response.get("data", [])
            accounts.extend(page_accounts)

            total_accounts = response.get("total", len(accounts))

            if len(accounts) >= total_accounts or not page_accounts:
                break

            page += 1

        return accounts

    def get_account(self, account_id):
        return self._request(
            "GET",
            f"/accounts/{account_id}",
        )

    def update_account(self, account_id, fields):
        return self._request(
            "PATCH",
            f"/accounts/{account_id}",
            payload=fields,
        )

    def create_account(self, account):
        return self._request(
            "POST",
            "/accounts",
            payload=account,
        )