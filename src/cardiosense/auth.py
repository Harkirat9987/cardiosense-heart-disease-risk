from __future__ import annotations

import hmac
import os
from collections.abc import Mapping

DEFAULT_ADMIN_USERNAME = "admin"
DEFAULT_ADMIN_PASSWORD = "CardioSense@2026"


def admin_credentials(secrets: Mapping[str, str] | None = None) -> tuple[str, str]:
    """Return admin credentials from secrets/env with safe demo defaults."""
    secrets = secrets or {}
    username = os.getenv("CARDIOSENSE_ADMIN_USERNAME") or secrets.get(
        "ADMIN_USERNAME", DEFAULT_ADMIN_USERNAME
    )
    password = os.getenv("CARDIOSENSE_ADMIN_PASSWORD") or secrets.get(
        "ADMIN_PASSWORD", DEFAULT_ADMIN_PASSWORD
    )
    return str(username), str(password)


def verify_admin_login(
    username: str,
    password: str,
    secrets: Mapping[str, str] | None = None,
) -> bool:
    expected_username, expected_password = admin_credentials(secrets)
    return hmac.compare_digest(username, expected_username) and hmac.compare_digest(
        password,
        expected_password,
    )
