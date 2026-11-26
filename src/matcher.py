import difflib
import re


def normalize_text(value):
    """
    Converts text to a comparable format.

    Example:
        "45 St. Lawrence Dr." -> "45stlawrencedr"
    """

    if not value:
        return ""

    return re.sub(r"[^a-z0-9]", "", value.lower())


def calculate_match_score(website_location, crm_account):
    """
    Calculates evidence showing how closely a website location
    matches a CRM account.
    """

    website_name = normalize_text(website_location.get("name"))
    crm_name = normalize_text(crm_account.get("name"))

    website_address = normalize_text(
        website_location.get("address")
    )
    crm_address = normalize_text(
        crm_account.get("billing_street")
    )

    city_match = (
        normalize_text(website_location.get("city"))
        == normalize_text(crm_account.get("billing_city"))
    )

    state_match = (
        normalize_text(website_location.get("state"))
        == normalize_text(crm_account.get("billing_state"))
    )

    zip_match = (
        normalize_text(website_location.get("zip"))
        == normalize_text(crm_account.get("billing_zip"))
    )

    address_match = (
        website_address == crm_address
        or website_address in crm_address
        or crm_address in website_address
    )

    name_similarity = difflib.SequenceMatcher(
        None,
        website_name,
        crm_name,
    ).ratio()

    score = 0

    if zip_match:
        score += 4

    if city_match:
        score += 3

    if state_match:
        score += 1

    if address_match:
        score += 2

    score += name_similarity * 3

    return {
        "score": round(score, 2),
        "city_match": city_match,
        "state_match": state_match,
        "zip_match": zip_match,
        "address_match": address_match,
        "name_similarity": round(name_similarity, 2),
    }


def is_confident_match(evidence):
    """
    Determines whether the evidence is strong enough
    to treat two records as the same facility.
    """

    if evidence["zip_match"] and evidence["city_match"]:
        return True

    if (
        evidence["city_match"]
        and evidence["name_similarity"] >= 0.90
    ):
        return True

    if (
        evidence["zip_match"]
        and evidence["name_similarity"] >= 0.65
    ):
        return True

    return evidence["score"] >= 8.5


def find_best_match(website_location, crm_accounts):
    """
    Returns the strongest CRM candidate for one website location.
    """

    candidates = []

    for account in crm_accounts:
        evidence = calculate_match_score(
            website_location,
            account,
        )

        candidates.append(
            {
                "account": account,
                "evidence": evidence,
            }
        )

    if not candidates:
        return {
            "account": None,
            "evidence": {
                "score": 0,
                "city_match": False,
                "state_match": False,
                "zip_match": False,
                "address_match": False,
                "name_similarity": 0,
            },
            "classification": "create",
        }

    candidates.sort(
        key=lambda candidate: candidate["evidence"]["score"],
        reverse=True,
    )

    best_candidate = candidates[0]

    if not is_confident_match(best_candidate["evidence"]):
        return {
            "account": None,
            "evidence": best_candidate["evidence"],
            "classification": "create",
        }

    return {
        "account": best_candidate["account"],
        "evidence": best_candidate["evidence"],
        "classification": "matched",
    }