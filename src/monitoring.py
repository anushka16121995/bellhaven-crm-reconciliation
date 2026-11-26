import json
from datetime import datetime, timezone
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]

METRICS_FILE = (
    PROJECT_ROOT / "data" / "run_metrics.json"
)

LOCATIONS_FILE = (
    PROJECT_ROOT / "data" / "locations.json"
)

PROPOSALS_FILE = (
    PROJECT_ROOT / "data" / "proposals.json"
)


def write_metrics(metrics):
    metrics_record = {
        "recorded_at": datetime.now(
            timezone.utc
        ).isoformat(),
        **metrics,
    }

    METRICS_FILE.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    METRICS_FILE.write_text(
        json.dumps(
            metrics_record,
            indent=2,
        ),
        encoding="utf-8",
    )


def health_check():
    checks = {
        "locations_file_exists": (
            LOCATIONS_FILE.exists()
        ),
        "proposals_file_exists": (
            PROPOSALS_FILE.exists()
        ),
    }

    checks["healthy"] = all(checks.values())

    return checks


if __name__ == "__main__":
    print(
        json.dumps(
            health_check(),
            indent=2,
        )
    )