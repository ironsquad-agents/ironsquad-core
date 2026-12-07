"""Panel configuration, read from environment variables (set by the Helm chart)."""
from __future__ import annotations

import os
from dataclasses import dataclass, field


def _list(name: str) -> list[str]:
    return [v.strip().lower() for v in os.environ.get(name, "").split(",") if v.strip()]


@dataclass(frozen=True)
class Config:
    # Authorization. The identity comes from the auth proxy (oauth2-proxy) header.
    allowed_emails: list[str] = field(default_factory=lambda: _list("PANEL_ALLOWED_EMAILS"))
    allowed_domains: list[str] = field(default_factory=lambda: _list("PANEL_ALLOWED_DOMAINS"))
    identity_header: str = os.environ.get("PANEL_IDENTITY_HEADER", "X-Forwarded-Email")
    # Human actions file in the shared workspace (ADR 0002).
    workspace_backend: str = os.environ.get("WORKSPACE_BACKEND", "filesystem")
    workspace_s3_bucket: str = os.environ.get("WORKSPACE_S3_BUCKET", "")
    workspace_s3_prefix: str = os.environ.get("WORKSPACE_S3_PREFIX", "")
    workspace_path: str = os.environ.get("WORKSPACE_PATH", "/var/lib/ironsquad/workspace")
    actions_key: str = os.environ.get("PANEL_ACTIONS_KEY", "common/human-actions.json")
    # GitHub pull requests waiting for review: "owner/repo,owner/repo".
    github_repos: list[str] = field(default_factory=lambda: [
        r.strip() for r in os.environ.get("PANEL_GITHUB_REPOS", "").split(",") if r.strip()])
    github_token: str = os.environ.get("GITHUB_TOKEN", "")
    title: str = os.environ.get("PANEL_TITLE", "IronSquad — human actions")
    bind: str = os.environ.get("PANEL_BIND", "127.0.0.1")
    port: int = int(os.environ.get("PANEL_PORT", "8080"))
