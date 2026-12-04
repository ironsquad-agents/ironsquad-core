# IronSquad Agents — Core

An open-core platform that runs a technology operations team made of AI agents,
organized in **squads**. Agents take requests from chat and email, act on cloud
infrastructure only through policies and human approval, and keep a full audit
trail of everything they do.

## Squads

| Squad | Purpose |
|---|---|
| Core (nucleo) | Receives requests, coordinates squads, replies to requesters |
| Access (acessos) | VPN, database users and IAM access |
| AWS-Ops (aws-ops) | Restarts, deploys, DNS, parameters |
| Observability (observabilidade) | Health monitoring and alerts (read-only) |
| FinOps (finops) | Cost tracking, reports and savings opportunities |
| DevSecOps (devsecops) | Vulnerabilities, exposed secrets, configuration compliance |
| Executor | The only component with cloud permissions; runs approved tasks |

## Principles

- **No customer repository needed.** The product ships as versioned container
  images and a Helm chart. Installation settings live in one config file;
  business rules (approvers, policies, accounts, protected resources, autonomy
  levels) are data in the product database, managed through the admin API.
- **Every request needs a policy and an approval.** Unknown request types are denied (fail closed).
- **Monitors never decide on their own.** They analyze and ask for a decision.
- **No static credentials.** Workloads use their own identity; only the executor assumes roles in target accounts.

## Layout

```
core/        nucleo, executor, approval engine, audit, connectors, admin API
squads/      one package per squad (extension interface)
config/      example installation config
migrations/  database schema (applied automatically on startup)
deploy/helm/ Helm chart
docs/        documentation and ADRs
```

## License

Apache License 2.0 — see [LICENSE](LICENSE). Contributions require signing the
[Contributor License Agreement](CLA.md).
