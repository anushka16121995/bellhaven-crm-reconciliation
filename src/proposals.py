import hashlib
import json
from datetime import datetime, timezone

from src.chow import decide_parent_change
from src.matcher import find_best_match


def current_timestamp():
    return datetime.now(timezone.utc).isoformat()


def determine_care_type(care_offerings):
    care_offerings = care_offerings.lower()

    if "memory" in care_offerings:
        return "Memory Care"

    if "rehabilitation" in care_offerings:
        return "Skilled Nursing"

    return "Assisted Living"


def proposal_key(location, account_id, action, target):
    """
    Creates a stable ID for one proposed change.
    """

    raw_value = json.dumps(
        {
            "source_url": location.get("source_url"),
            "account_id": account_id,
            "action": action,
            "target": target,
        },
        sort_keys=True,
    )

    return hashlib.sha256(
        raw_value.encode("utf-8")
    ).hexdigest()


def build_target_fields(location, parent_id):
    return {
        "name": location["name"],
        "billing_street": location["address"],
        "billing_city": location["city"],
        "billing_state": location["state"],
        "billing_zip": location["zip"],
        "care_type": determine_care_type(
            location["care_offerings"]
        ),
        "parent_id": parent_id,
    }


def build_proposals(
    locations,
    crm_accounts,
    bellhaven_parent_id,
    decided_keys=None,
):
    """
    Creates proposals without writing to the CRM.
    """

    decided_keys = decided_keys or set()
    proposals = []

    for location in locations:
        match_result = find_best_match(
            location,
            crm_accounts,
        )

        account = match_result["account"]
        evidence = match_result["evidence"]

        if account is None:
            action = "create"
            target = build_target_fields(
                location,
                bellhaven_parent_id,
            )
            account_id = "new-account"

        else:
            account_id = account["account_id"]
            target = {}
            website_fields = build_target_fields(
                location,
                bellhaven_parent_id,
            )

            if account.get("parent_id") != bellhaven_parent_id:
                chow_result = decide_parent_change(
                    account,
                    bellhaven_parent_id,
                )

                action = chow_result["action"]

                if action == "chow_new_account":
                    target = website_fields
                    target["note"] = (
                        "New account created under Bellhaven "
                        "because the old account has revenue "
                        "and outstanding AR."
                    )

                elif action == "reparent":
                    target = {
                        "parent_id": bellhaven_parent_id
                    }

            else:
                for field in [
                    "name",
                    "billing_street",
                    "billing_city",
                    "billing_state",
                    "billing_zip",
                    "care_type",
                ]:
                    if account.get(field) != website_fields.get(field):
                        target[field] = website_fields[field]

                if not target:
                    continue

                action = "update"

        key = proposal_key(
            location,
            account_id,
            action,
            target,
        )

        if key in decided_keys:
            continue

        proposals.append(
            {
                "proposal_key": key,
                "created_at": current_timestamp(),
                "decision": "pending",
                "action": action,
                "location": location,
                "account": account,
                "evidence": evidence,
                "target": target,
            }
        )

    return proposals