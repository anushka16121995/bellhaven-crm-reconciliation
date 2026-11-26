from src.logging_config import (
    configure_logging,
    create_run_id,
    log_event,
)
from src.monitoring import write_metrics
import json
from pathlib import Path

from src.crm_client import CRMClient
from src.proposals import build_proposals


PROJECT_ROOT = Path(__file__).resolve().parents[1]

LOCATIONS_FILE = PROJECT_ROOT / "data" / "locations.json"
PROPOSALS_FILE = PROJECT_ROOT / "data" / "proposals.json"

BELLHAVEN_PARENT_NAME = (
    "Bellhaven Senior Living (Parent Account)"
)


def load_json(file_path, default_value):
    if not file_path.exists():
        return default_value

    content = file_path.read_text(
        encoding="utf-8"
    ).strip()

    if not content:
        return default_value

    return json.loads(content)


def save_json(file_path, value):
    file_path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    file_path.write_text(
        json.dumps(value, indent=2),
        encoding="utf-8",
    )


def generate_and_save_proposals(client):
    locations = load_json(
        LOCATIONS_FILE,
        [],
    )

    if not locations:
        raise ValueError(
            "No website locations found. Run the scraper first."
        )

    crm_accounts = client.list_accounts()

    parent_account = next(
        (
            account
            for account in crm_accounts
            if account.get("name")
            == BELLHAVEN_PARENT_NAME
        ),
        None,
    )

    if parent_account is None:
        raise ValueError(
            "Bellhaven parent account was not found."
        )

    existing_proposals = load_json(
        PROPOSALS_FILE,
        [],
    )

    existing_keys = {
        proposal.get("proposal_key")
        for proposal in existing_proposals
        if proposal.get("proposal_key")
    }

    new_proposals = build_proposals(
        locations=locations,
        crm_accounts=crm_accounts,
        bellhaven_parent_id=parent_account[
            "account_id"
        ],
        decided_keys=existing_keys,
    )

    all_proposals = (
        existing_proposals + new_proposals
    )

    save_json(
        PROPOSALS_FILE,
        all_proposals,
    )

    print(f"Website locations: {len(locations)}")
    print(f"CRM accounts read: {len(crm_accounts)}")
    print(f"New proposals added: {len(new_proposals)}")
    print(f"Total proposals: {len(all_proposals)}")
    return {
        "website_locations": len(locations),
        "crm_accounts_read": len(crm_accounts),
        "new_proposals": len(new_proposals),
        "total_proposals": len(all_proposals),
    }


if __name__ == "__main__":
    logger = configure_logging()
    run_id = create_run_id()

    log_event(
        logger,
        "pipeline_started",
        run_id=run_id,
    )

    try:
        crm_client = CRMClient()

        metrics = generate_and_save_proposals(
            crm_client
        )

        write_metrics(metrics)

        log_event(
            logger,
            "pipeline_metrics_recorded",
            run_id=run_id,
            **metrics,
        )

        log_event(
            logger,
            "pipeline_completed",
            run_id=run_id,
        )

    except Exception as error:
        logger.exception(
            "pipeline_failed",
            extra={
                "context": {
                    "event": "pipeline_failed",
                    "run_id": run_id,
                    "error": str(error),
                }
            },
        )

        raise