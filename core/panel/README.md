# Human-action panel

Shows everything that is waiting for a person: approvals, decisions, ready
infrastructure applies, pull requests to review and blockers — and what each one holds back.

- **Login:** done by an auth proxy in front of the panel (oauth2-proxy with any OIDC
  provider: Google Workspace, Keycloak/AD, Entra ID…). The panel trusts only the
  identity header set by that proxy and binds to localhost, so it is reachable only
  through the proxy in the same pod.
- **Authorization:** fail closed. `PANEL_ALLOWED_EMAILS` and/or `PANEL_ALLOWED_DOMAINS`.
- **Sources:** `common/human-actions.json` in the shared workspace (ADR 0002; see
  `human-actions.example.json`) and open pull requests of `PANEL_GITHUB_REPOS`.
- **No dependencies** beyond the Python standard library (boto3 only for the s3 backend).

Run the tests: `cd core/panel && python3 -m unittest discover -s tests`.
