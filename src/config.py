import os
from pathlib import Path

from dotenv import load_dotenv


PROJECT_ROOT = Path(__file__).resolve().parents[1]

CURRENT_ENVIRONMENT = os.getenv(
    "APP_ENV",
    "dev",
)

ENVIRONMENT_FILE = (
    PROJECT_ROOT / f".env.{CURRENT_ENVIRONMENT}"
)

if not ENVIRONMENT_FILE.exists():
    raise FileNotFoundError(
        f"Configuration file not found: {ENVIRONMENT_FILE}"
    )

load_dotenv(
    ENVIRONMENT_FILE,
    override=True,
)


def get_required_setting(setting_name):
    value = os.getenv(setting_name)

    if not value:
        raise ValueError(
            f"Missing required setting: {setting_name}"
        )

    return value


def get_api_base_url():
    return get_required_setting(
        "BELLHAVEN_API_BASE_URL"
    )


def get_api_token():
    return get_required_setting(
        "BELLHAVEN_API_TOKEN"
    )