import unittest

from src.chow import decide_parent_change


class TestChowRule(unittest.TestCase):

    def setUp(self):
        self.target_parent_id = "bellhaven-parent"

    def test_reparent_when_no_revenue_and_no_ar(self):
        account = {
            "account_id": "account-1",
            "parent_id": "old-parent",
            "name": "Bellhaven of Kettering",
            "lifetime_revenue": 0,
            "outstanding_ar": 0,
        }

        result = decide_parent_change(
            account,
            self.target_parent_id,
        )

        self.assertEqual(result["action"], "reparent")
        self.assertFalse(result["preserve_old_account"])
        self.assertEqual(
            result["update_fields"]["parent_id"],
            self.target_parent_id,
        )

    def test_chow_when_revenue_and_ar_exist(self):
        account = {
            "account_id": "account-2",
            "parent_id": "old-parent",
            "name": "Bellhaven of Tiffin",
            "billing_street": "45 St Lawrence Dr",
            "billing_city": "Tiffin",
            "billing_state": "OH",
            "billing_zip": "44883",
            "care_type": "Skilled Nursing",
            "lifetime_revenue": 84000,
            "outstanding_ar": 12400,
        }

        result = decide_parent_change(
            account,
            self.target_parent_id,
        )

        self.assertEqual(
            result["action"],
            "chow_new_account",
        )
        self.assertTrue(result["preserve_old_account"])
        self.assertEqual(
            result["old_account_id"],
            "account-2",
        )
        self.assertEqual(
            result["new_account_fields"]["parent_id"],
            self.target_parent_id,
        )

    def test_no_change_when_parent_is_already_correct(self):
        account = {
            "account_id": "account-3",
            "parent_id": self.target_parent_id,
            "lifetime_revenue": 50000,
            "outstanding_ar": 3000,
        }

        result = decide_parent_change(
            account,
            self.target_parent_id,
        )

        self.assertEqual(result["action"], "no_change")


if __name__ == "__main__":
    unittest.main()