def decide_parent_change(account, target_parent_id):
    """
    Applies the billing safety rule before changing a parent company.
    """

    current_parent_id = account.get("parent_id")

    lifetime_revenue = account.get("lifetime_revenue") or 0
    outstanding_ar = account.get("outstanding_ar") or 0

    if current_parent_id == target_parent_id:
        return {
            "action": "no_change",
            "preserve_old_account": False,
            "old_account_id": account.get("account_id"),
        }

    has_revenue_history = lifetime_revenue > 0
    has_outstanding_ar = outstanding_ar > 0

    if has_revenue_history and has_outstanding_ar:
        return {
            "action": "chow_new_account",
            "preserve_old_account": True,
            "old_account_id": account.get("account_id"),
            "new_account_fields": {
                "parent_id": target_parent_id,
                "name": account.get("name"),
                "billing_street": account.get("billing_street"),
                "billing_city": account.get("billing_city"),
                "billing_state": account.get("billing_state"),
                "billing_zip": account.get("billing_zip"),
                "care_type": account.get("care_type"),
                "status": "Active",
            },
        }

    return {
        "action": "reparent",
        "preserve_old_account": False,
        "old_account_id": account.get("account_id"),
        "update_fields": {
            "parent_id": target_parent_id,
        },
    }