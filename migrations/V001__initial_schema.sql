-- IronSquad Agents — initial schema.
-- Applied automatically at startup by the executor (migration role).
-- Design rules:
--   * Approval lives in the database. Queue messages carry only the task id; the
--     executor re-checks approval here, so a duplicated or forged message runs nothing.
--   * No secrets in any column. Secrets are referenced (secret://...) and resolved at runtime.
--   * Audit is append-only.
--   * Customer business rules are DATA in this schema (accounts, people, policies,
--     guardrails, schedules), managed through the admin API — never code.

CREATE SCHEMA IF NOT EXISTS ironsquad;

-- Catalog -------------------------------------------------------------------
CREATE TABLE ironsquad.squad (
    code        text PRIMARY KEY,
    namespace   text NOT NULL UNIQUE,        -- Kubernetes namespace
    description text NOT NULL,
    enabled     boolean NOT NULL DEFAULT true
);

CREATE TABLE ironsquad.task_type (
    code        text PRIMARY KEY,
    squad       text NOT NULL REFERENCES ironsquad.squad(code),
    nature      text NOT NULL CHECK (nature IN ('read', 'write')),
    method      text NOT NULL CHECK (method IN ('api', 'remote_command', 'database')),
    description text NOT NULL
);

-- Customer configuration (data, managed by the admin API) -------------------
CREATE TABLE ironsquad.account (
    code            text PRIMARY KEY,            -- customer-chosen short name
    provider        text NOT NULL CHECK (provider IN ('aws', 'gcp', 'azure')),
    environment     text NOT NULL CHECK (environment IN ('production', 'non_production')),
    role_ref        text NOT NULL,               -- role/identity the executor assumes
    external_id_ref text,                        -- secret://... reference
    region          text,
    enabled         boolean NOT NULL DEFAULT true
);

CREATE TABLE ironsquad.person (
    identity    text PRIMARY KEY,                -- e-mail or IdP subject
    display     text NOT NULL,
    role        text NOT NULL CHECK (role IN ('owner', 'admin', 'requester')),
    squads      text[] NOT NULL DEFAULT '{}',    -- domains an admin may approve
    protected   boolean NOT NULL DEFAULT false,  -- agents never change this identity's access
    enabled     boolean NOT NULL DEFAULT true
);

-- Who may request/approve what, and how autonomous the agent may be.
-- Most specific match wins: (task_type, account) > (task_type, environment) > (task_type).
CREATE TABLE ironsquad.policy (
    id                  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    task_type           text NOT NULL REFERENCES ironsquad.task_type(code),
    account             text REFERENCES ironsquad.account(code),
    environment         text CHECK (environment IN ('production', 'non_production')),
    autonomy            text NOT NULL DEFAULT 'N2' CHECK (autonomy IN ('N0','N1','N2','N3')),
    approvers           text[] NOT NULL DEFAULT '{}',   -- identities or 'role:admin'
    second_factor       boolean NOT NULL DEFAULT false, -- approval + one-time code
    pre_approvers       text[] NOT NULL DEFAULT '{}',   -- must agree before approval (e.g. a partner's manager)
    approval_ttl        interval NOT NULL DEFAULT '30 minutes',
    enabled             boolean NOT NULL DEFAULT true,
    CHECK (account IS NULL OR environment IS NULL),
    CHECK (autonomy <> 'N3' OR account IS NOT NULL)  -- automatic only for an explicit action x account
);
CREATE UNIQUE INDEX policy_scope_uq ON ironsquad.policy
    (task_type, coalesce(account, ''), coalesce(environment, ''));

-- Things agents must never touch or do, whatever a policy says.
CREATE TABLE ironsquad.guardrail (
    id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    kind        text NOT NULL CHECK (kind IN ('protected_resource', 'paused_resource', 'forbidden_action')),
    account     text REFERENCES ironsquad.account(code),  -- null = every account
    task_type   text REFERENCES ironsquad.task_type(code),
    pattern     text NOT NULL,                             -- resource name/ARN glob
    reason      text NOT NULL,
    created_by  text NOT NULL,
    created_at  timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE ironsquad.schedule (
    code        text PRIMARY KEY,
    squad       text NOT NULL REFERENCES ironsquad.squad(code),
    task_type   text NOT NULL REFERENCES ironsquad.task_type(code),
    cron        text NOT NULL,
    timezone    text NOT NULL DEFAULT 'UTC',
    parameters  jsonb NOT NULL DEFAULT '{}'::jsonb,
    output      jsonb NOT NULL DEFAULT '{}'::jsonb,       -- e.g. {"channel":"slack","target":"#ops"}
    enabled     boolean NOT NULL DEFAULT true
);

CREATE TABLE ironsquad.setting (
    key         text PRIMARY KEY,
    value       jsonb NOT NULL,
    changed_at  timestamptz NOT NULL DEFAULT now(),
    changed_by  text NOT NULL
);

-- Task board ------------------------------------------------------------------
CREATE TABLE ironsquad.task (
    id            uuid PRIMARY KEY DEFAULT gen_random_uuid(),
    parent_id     uuid REFERENCES ironsquad.task(id),       -- agents talk to agents only through subtasks
    task_type     text NOT NULL REFERENCES ironsquad.task_type(code),
    account       text NOT NULL REFERENCES ironsquad.account(code),
    parameters    jsonb NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(parameters) = 'object'),
    justification text NOT NULL,
    requester     text NOT NULL,                            -- real identity of the requester
    origin        jsonb NOT NULL,                           -- {"channel":"slack","thread":...}
    status        text NOT NULL DEFAULT 'new' CHECK (status IN
                  ('new','triage','awaiting_approval','approved','running',
                   'done','failed','refused','expired','cancelled')),
    created_at    timestamptz NOT NULL DEFAULT now(),
    updated_at    timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX task_status_idx ON ironsquad.task (status, created_at);

CREATE TABLE ironsquad.approval (
    task_id        uuid PRIMARY KEY REFERENCES ironsquad.task(id),
    approver       text NOT NULL,
    channel        text NOT NULL,
    second_factor  boolean NOT NULL DEFAULT false,
    approved_at    timestamptz NOT NULL DEFAULT now(),
    expires_at     timestamptz NOT NULL
);

-- Audit (append-only) ---------------------------------------------------------
CREATE TABLE ironsquad.event (
    id        bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    task_id   uuid REFERENCES ironsquad.task(id),
    at        timestamptz NOT NULL DEFAULT now(),
    actor     text NOT NULL,              -- person or workload
    action    text NOT NULL,              -- created | approved | running | done | failed | config_changed ...
    detail    jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE OR REPLACE FUNCTION ironsquad.event_immutable() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'ironsquad.event is append-only'; END $$;
CREATE TRIGGER event_no_update BEFORE UPDATE OR DELETE ON ironsquad.event
    FOR EACH ROW EXECUTE FUNCTION ironsquad.event_immutable();

-- Conversation sessions (session files live in a volume; only the link is here)
CREATE TABLE ironsquad.session (
    origin_key  text PRIMARY KEY,         -- slack:<channel>:<thread> | email:<thread>
    squad       text NOT NULL REFERENCES ironsquad.squad(code),
    session_id  text NOT NULL,
    updated_at  timestamptz NOT NULL DEFAULT now()
);

-- Seed: product catalog only (no customer data) ------------------------------
INSERT INTO ironsquad.setting VALUES ('executor_enabled', 'false', now(), 'migration-V001');

INSERT INTO ironsquad.squad (code, namespace, description) VALUES
 ('orchestrator',  'ironsquad-orchestrator',  'Chat/e-mail intake, coordination, task board'),
 ('access',        'ironsquad-access',        'VPN, database users, identity and access'),
 ('aws-ops',       'ironsquad-aws-ops',       'Restarts, deploys, DNS, parameters'),
 ('observability', 'ironsquad-observability', 'Health monitoring and alerts (read-only)'),
 ('finops',        'ironsquad-finops',        'Costs, reports and savings opportunities'),
 ('devsecops',     'ironsquad-devsecops',     'Vulnerabilities, exposed secrets, configuration compliance');

INSERT INTO ironsquad.task_type (code, squad, nature, method, description) VALUES
 ('vpn_profile_create',  'access',        'write', 'remote_command', 'Create a VPN profile for a person'),
 ('vpn_profile_revoke',  'access',        'write', 'remote_command', 'Revoke a VPN profile'),
 ('db_list',             'access',        'read',  'api',            'List database instances'),
 ('db_user_manage',      'access',        'write', 'database',       'Create, change or remove a database user'),
 ('resource_restart',    'aws-ops',       'write', 'api',            'Restart an application, database or cache by exact name'),
 ('batch_restart',       'aws-ops',       'write', 'api',            'Restart stuck instances one at a time'),
 ('deploy',              'aws-ops',       'write', 'api',            'Deploy an application version'),
 ('dns_record',          'aws-ops',       'write', 'api',            'Create a DNS record (never overwrites)'),
 ('parameter_update',    'aws-ops',       'write', 'api',            'Update an application parameter'),
 ('logs_diagnose',       'observability', 'read',  'api',            'Read and summarize application logs'),
 ('db_diagnose',         'observability', 'read',  'database',       'Database diagnostics (never changes data)'),
 ('health_report',       'observability', 'read',  'api',            'Environment health report'),
 ('cost_report',         'finops',        'read',  'api',            'Cost by account/service, trends and anomalies'),
 ('waste_scan',          'finops',        'read',  'api',            'Find idle or oversized resources with estimated savings'),
 ('security_scan',       'devsecops',     'read',  'api',            'Open ports, old keys, audit trail and certificates'),
 ('secret_scan',         'devsecops',     'read',  'api',            'Find exposed secrets in repositories and configs');

-- Application roles (passwordless login is configured by the installer, e.g. cloud IAM auth)
DO $$ BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ironsquad_conversation') THEN CREATE ROLE ironsquad_conversation LOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ironsquad_executor')     THEN CREATE ROLE ironsquad_executor LOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'ironsquad_admin_api')    THEN CREATE ROLE ironsquad_admin_api LOGIN; END IF;
END $$;
GRANT USAGE ON SCHEMA ironsquad TO ironsquad_conversation, ironsquad_executor, ironsquad_admin_api;
GRANT SELECT ON ALL TABLES IN SCHEMA ironsquad TO ironsquad_conversation, ironsquad_executor, ironsquad_admin_api;
-- conversation: creates/updates tasks and sessions, records approvals; never changes configuration.
GRANT INSERT, UPDATE ON ironsquad.task, ironsquad.session TO ironsquad_conversation;
GRANT INSERT ON ironsquad.approval, ironsquad.event TO ironsquad_conversation;
-- executor: only moves task status and writes events.
GRANT UPDATE (status, updated_at) ON ironsquad.task TO ironsquad_executor;
GRANT INSERT ON ironsquad.event TO ironsquad_executor;
-- admin API: manages customer configuration; every change also writes an event.
GRANT INSERT, UPDATE, DELETE ON ironsquad.account, ironsquad.person, ironsquad.policy,
      ironsquad.guardrail, ironsquad.schedule, ironsquad.setting TO ironsquad_admin_api;
GRANT UPDATE (enabled) ON ironsquad.squad TO ironsquad_admin_api;
GRANT INSERT ON ironsquad.event TO ironsquad_admin_api;
