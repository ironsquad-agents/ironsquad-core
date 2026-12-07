"""Sources of human actions: the shared-workspace file and GitHub pull requests."""
from __future__ import annotations

import json
import os
import urllib.request
from dataclasses import dataclass

from .config import Config

KINDS = ("approval", "decision", "apply", "review", "blocker", "info")
PRIORITIES = ("high", "medium", "low")


@dataclass
class Action:
    id: str
    title: str
    kind: str
    scope: str = ""
    blocks: str = ""          # what this action is holding back
    since: str = ""           # ISO date
    link: str = ""
    owner: str = ""
    priority: str = "medium"
    detail: str = ""
    source: str = "workspace"


def parse_actions(raw: str) -> list[Action]:
    """Parse the human-actions JSON document: {"actions": [...]}. Invalid items are skipped."""
    data = json.loads(raw or "{}")
    out: list[Action] = []
    for item in data.get("actions", []):
        if not isinstance(item, dict) or not item.get("id") or not item.get("title"):
            continue
        kind = item.get("kind", "info")
        prio = item.get("priority", "medium")
        out.append(Action(
            id=str(item["id"]), title=str(item["title"]),
            kind=kind if kind in KINDS else "info",
            scope=str(item.get("scope", "")), blocks=str(item.get("blocks", "")),
            since=str(item.get("since", "")), link=str(item.get("link", "")),
            owner=str(item.get("owner", "")),
            priority=prio if prio in PRIORITIES else "medium",
            detail=str(item.get("detail", "")),
        ))
    return out


def read_workspace(cfg: Config) -> str:
    if cfg.workspace_backend == "filesystem":
        path = os.path.join(cfg.workspace_path, cfg.actions_key)
        if not os.path.exists(path):
            return "{}"
        with open(path, encoding="utf-8") as fh:
            return fh.read()
    if cfg.workspace_backend == "s3":
        import boto3  # only needed for the s3 backend
        key = f"{cfg.workspace_s3_prefix.strip('/')}/{cfg.actions_key}".lstrip("/")
        try:
            body = boto3.client("s3").get_object(Bucket=cfg.workspace_s3_bucket, Key=key)["Body"]
        except Exception as exc:  # noqa: BLE001 - surface as a panel error, never crash
            raise RuntimeError(f"cannot read s3://{cfg.workspace_s3_bucket}/{key}: {exc}") from exc
        return body.read().decode("utf-8")
    raise RuntimeError(f"workspace backend not supported by the panel yet: {cfg.workspace_backend}")


def github_reviews(cfg: Config) -> list[Action]:
    """Open, non-draft pull requests of the configured repositories."""
    out: list[Action] = []
    for repo in cfg.github_repos:
        req = urllib.request.Request(
            f"https://api.github.com/repos/{repo}/pulls?state=open&per_page=50",
            headers={"Accept": "application/vnd.github+json", "User-Agent": "ironsquad-panel",
                     **({"Authorization": f"Bearer {cfg.github_token}"} if cfg.github_token else {})})
        with urllib.request.urlopen(req, timeout=10) as resp:  # noqa: S310 - fixed https host
            for pr in json.loads(resp.read()):
                if pr.get("draft"):
                    continue
                out.append(Action(
                    id=f"{repo}#{pr['number']}", title=pr["title"], kind="review",
                    scope=repo, blocks="merge to " + pr.get("base", {}).get("ref", "main"),
                    since=pr.get("created_at", "")[:10], link=pr["html_url"],
                    owner=pr.get("user", {}).get("login", ""), source="github"))
    return out
