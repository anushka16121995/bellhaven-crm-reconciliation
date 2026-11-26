import copy
import json
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

AUDIT_FILE = (
    PROJECT_ROOT / "data" / "proposal_audit_snapshot.json"
)

LIVE_QUEUE_FILE = (
    PROJECT_ROOT / "data" / "proposals.json"
)


def load_json(file_path):
    return json.loads(
        file_path.read_text(
            encoding="utf-8"
        )
    )


def save_json(file_path, value):
    file_path.write_text(
        json.dumps(value, indent=2),
        encoding="utf-8",
    )


def create_demo_queue():
    audit_proposals = load_json(AUDIT_FILE)

    update_proposal = next(
        proposal
        for proposal in audit_proposals
        if proposal.get("action") == "update"
    )

    stale_proposal = next(
        proposal
        for proposal in audit_proposals
        if proposal.get("action") == "stale_crm"
    )

    approved_demo = copy.deepcopy(
        update_proposal
    )

    approved_demo["decision"] = "pending"
    approved_demo["demo_mode"] = True
    approved_demo["target"]["note"] = (
        "Demo approval: reviewed against "
        "Bellhaven website evidence."
    )

    rejected_demo = copy.deepcopy(
        stale_proposal
    )

    rejected_demo["decision"] = "pending"
    rejected_demo["demo_mode"] = True

    demo_queue = [
        approved_demo,
        rejected_demo,
    ]

    save_json(
        LIVE_QUEUE_FILE,
        demo_queue,
    )

    print(
        "Created demo queue with "
        f"{len(demo_queue)} pending proposals."
    )


if __name__ == "__main__":
    create_demo_queue()