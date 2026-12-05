# The `warden` command

Every command at a glance. `uv run warden <command> --help` shows all options. Settings
come from the flag, then the environment variable, then the default ([api.md](api.md#settings)).

## Server

| Command | What it does |
|---|---|
| `warden serve` (or just `warden`) | Start the server on `127.0.0.1`. Options: `--policy FILE` (`WARDEN_POLICY`), `--port N` (`WARDEN_PORT`, default 8000), `--audit-db FILE` (`WARDEN_AUDIT_DB`), `--retention-days N` (`WARDEN_RETENTION_DAYS`, 0 = forever), `--agents FILE` (`WARDEN_AGENTS`), or `--no-auth` on purpose. Admin endpoints need `WARDEN_ADMIN_KEY` (32+ characters). |

## Policies

| Command | What it does |
|---|---|
| `warden init [FILE]` | Write a starter policy (default `policies/default.json`). |
| `warden check [FILE]` | Validate a policy; exit 1 on errors. `--strict` also fails on warnings, `--format json\|github` for machines and GitHub Actions, `--agents FILE` checks the agent names it uses. |
| `warden test TESTS [--policy FILE]` | Run policy tests: example requests and the decision each must get ([policies.md](policies.md)). |
| `warden schema` | Print the JSON Schema for policy files (`schemas/policy-v1.json`). |
| `warden limits [--policy FILE]` | Show rate limits and pending-approval quotas. |
| `warden limits set [--agent ID] [--requests-per-minute N] [--pending N]` | Change them in the policy file (every agent, or one). |
| `warden limits reset [--agent ID]` | Remove them again. |

## Agents

| Command | What it does |
|---|---|
| `warden agent add ID` | Create an agent token. It is printed once; only its SHA-256 hash is stored. |
| `warden agent list` | List the agents in the agents file (`--agents FILE`, default `WARDEN_AGENTS` or `warden-agents.json`). |
| `warden agent remove ID` | Remove an agent. |

## Approvals

These talk to the running server (`--warden-url`, default `WARDEN_URL` or
`http://127.0.0.1:8000`) and need `WARDEN_ADMIN_KEY`.

| Command | What it does |
|---|---|
| `warden approvals list` | Pending approvals, in full. `--group` groups by agent and tool; `--agent`, `--tool`, `--max-age MINUTES` filter. |
| `warden approvals approve ID [ID ...]` | Approve exactly these, all or nothing. Shows them and asks first unless `--yes`; `--across-runs` allows ids from separate agent runs. |
| `warden approvals reject ID [ID ...]` | Reject exactly these, all or nothing. A rejection sticks ([api.md](api.md#sticky-rejections)). |
| `warden approvals list --rejected` | Rejections that still stand. |
| `warden approvals lift ID` | Lift a rejection, so the agent may ask again. |

## Audit log

| Command | What it does |
|---|---|
| `warden audit verify [--audit-db FILE] [--expect FILE]` | Check the hash chain; with `--expect`, also check it still contains a saved checkpoint. |
| `warden audit head [--audit-db FILE]` | Print a checkpoint to keep somewhere else. |

## MCP proxy

| Command | What it does |
|---|---|
| `warden proxy --config FILE` | Run an MCP server behind Warden: every `tools/call` is checked first ([mcp-proxy.md](mcp-proxy.md)). |
| `warden proxy [options] -- COMMAND [ARGS...]` | The same with flags: `--warden-url`, `--agent-id` (default `mcp-proxy`), `--tool-prefix`, `--approval wait\|error`, `--no-auth`. |
