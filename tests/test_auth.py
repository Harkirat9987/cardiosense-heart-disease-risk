from __future__ import annotations

from cardiosense.auth import DEFAULT_ADMIN_PASSWORD, DEFAULT_ADMIN_USERNAME, verify_admin_login


def test_verify_admin_login_accepts_default_credentials() -> None:
    assert verify_admin_login(DEFAULT_ADMIN_USERNAME, DEFAULT_ADMIN_PASSWORD)


def test_verify_admin_login_rejects_wrong_password() -> None:
    assert not verify_admin_login(DEFAULT_ADMIN_USERNAME, "wrong-password")
