"""Manage application configuration and environment variables."""

import os

from dotenv import load_dotenv

load_dotenv()


def get_required_env(env_variable_name: str) -> str:
    """Retrieve and validate a required environment variable.

    Args:
        env_variable_name: Name of the environment variable.

    Raises:
        ValueError: If the variable is missing or empty.
    """

    value = os.getenv(env_variable_name)

    if value is None or not value.strip():
        raise ValueError(f"Missing required environment variable: {env_variable_name}")

    return value


DB_USER = get_required_env("DB_USER").strip()
DB_PASSWORD = get_required_env("DB_PASSWORD")
DB_HOST = get_required_env("DB_HOST").strip()
DB_NAME = get_required_env("DB_NAME").strip()

db_port_value = os.getenv("DB_PORT", "3306").strip()

try:
    DB_PORT = int(db_port_value)
except ValueError as exc:
    raise ValueError("DB_PORT must be a valid integer") from exc

if not 1 <= DB_PORT <= 65535:
    raise ValueError("DB_PORT must be between 1 and 65535")

# Stripe credentials are optional to allow the API to run without payment integration.
STRIPE_SECRET_KEY = os.getenv("STRIPE_SECRET_KEY", "").strip()
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET", "").strip()

# Payment configuration
PAYMENT_CURRENCY = get_required_env("PAYMENT_CURRENCY").strip().lower()
APP_BASE_URL = get_required_env("APP_BASE_URL").strip().rstrip("/")

PAYMENT_RETURN_URL = (
    f"{APP_BASE_URL}/payments/return?checkout_session_id={{CHECKOUT_SESSION_ID}}"
)
