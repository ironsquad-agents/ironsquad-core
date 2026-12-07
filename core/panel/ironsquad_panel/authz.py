"""Fail-closed authorization based on the identity set by the auth proxy."""
from __future__ import annotations

from .config import Config


def is_allowed(email: str | None, cfg: Config) -> bool:
    """Allow only an explicitly listed e-mail or an e-mail of an allowed domain.

    With no allow-list configured, nobody gets in (fail closed).
    """
    if not email:
        return False
    email = email.strip().lower()
    if "@" not in email:
        return False
    if email in cfg.allowed_emails:
        return True
    domain = email.rsplit("@", 1)[1]
    return domain in cfg.allowed_domains
