# ADR 0002 — Pluggable shared workspace for agents

## Context
Agents need a common place for agent memories (Markdown), shared documents,
squad configuration files and hand-off notes. The pilot used an object storage
bucket, but a Git repository (or another store) would work as well. The product
must not impose one.

## Decision
The shared workspace is a **pluggable backend** chosen in the installation config:

| Backend | Versioning comes from | Typical use |
|---|---|---|
| `s3` (also S3-compatible: MinIO, R2) | bucket versioning (required) | cloud installs on AWS |
| `gcs` / `azure_blob` | object versioning (required) | GCP / Azure installs |
| `git` | commit history; every write is a commit by the squad's identity | teams that want review and diffs |
| `filesystem` | none (dev/test only) | local development |

All squads use the same interface: `read`, `write`, `list`, `history`. Backends
must provide history (who wrote what and when) and must never allow an agent to
permanently delete content.

### Standard layout (same in every backend)
```
common/              written by the orchestrator only; read by all
  docs/  config/
squads/<squad>/      written only by that squad; read by all
  memory/            agent memories (.md)
  notes/             working notes and reports
handoffs/<task-id>/  artifacts attached to a task (written by the task's squads)
```
The executor only reads.

### Communication between agents
- **Source of truth for communication is the task board** (database + queue):
  agents talk to each other only by creating subtasks, so every interaction is
  ordered, approved where needed and audited.
- The workspace holds **content**, not messages: memories, documents, reports and
  artifacts referenced by a task (`handoffs/<task-id>/`).
- Object stores and Git are not used as message queues (no ordering or atomic
  delivery guarantees).

### Rules
- No secrets in the workspace (CI and the write path scan for them).
- Write permissions per folder are enforced by the backend's own access control
  (bucket policy / repository permissions), not only by the application.

## Consequences
- Customers pick the backend in `config.yaml`; switching backends is a copy of the
  layout plus a config change.
- The `git` backend can require pull requests for `common/`, giving human review of
  shared configuration.
