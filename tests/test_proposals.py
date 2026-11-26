import unittest

from src.proposals import (
    build_proposals,
    proposal_key,
)


class TestProposals(unittest.TestCase):

    def setUp(self):
        self.parent_id = "bellhaven-parent"

        self.location = {
            "source_url": "https://example.com/tiffin",
            "name": "Bellhaven of Tiffin",
            "address": "45 St Lawrence Dr",
            "city": "Tiffin",
            "state": "OH",
            "zip": "44883",
            "care_offerings": (
                "Short-Term Rehabilitation & Nursing"
            ),
        }

    def test_missing_account_creates_proposal(self):
        proposals = build_proposals(
            locations=[self.location],
            crm_accounts=[],
            bellhaven_parent_id=self.parent_id,
        )

        self.assertEqual(len(proposals), 1)
        self.assertEqual(
            proposals[0]["action"],
            "create",
        )
        self.assertEqual(
            proposals[0]["decision"],
            "pending",
        )

    def test_existing_account_with_field_difference_updates(self):
        account = {
            "account_id": "account-1",
            "name": "Bellhaven of Tiffin",
            "billing_street": "45 St Lawrence Drive",
            "billing_city": "Tiffin",
            "billing_state": "OH",
            "billing_zip": "44883",
            "care_type": "Skilled Nursing",
            "parent_id": self.parent_id,
        }

        proposals = build_proposals(
            locations=[self.location],
            crm_accounts=[account],
            bellhaven_parent_id=self.parent_id,
        )

        self.assertEqual(len(proposals), 1)
        self.assertEqual(
            proposals[0]["action"],
            "update",
        )
        self.assertEqual(
            proposals[0]["target"]["billing_street"],
            "45 St Lawrence Dr",
        )

    def test_decided_proposal_is_not_recreated(self):
        key = proposal_key(
            self.location,
            "new-account",
            "create",
            {
                "name": "Bellhaven of Tiffin",
                "parent_id": self.parent_id,
                "billing_street": "45 St Lawrence Dr",
                "billing_city": "Tiffin",
                "billing_state": "OH",
                "billing_zip": "44883",
                "care_type": "Skilled Nursing",
            },
        )

        proposals = build_proposals(
            locations=[self.location],
            crm_accounts=[],
            bellhaven_parent_id=self.parent_id,
            decided_keys={key},
        )

        self.assertEqual(len(proposals), 0)


if __name__ == "__main__":
    unittest.main()