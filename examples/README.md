# Examples

Every example here is exercised by the test suite, so it keeps working.

| Example | What it shows | Run it |
|---|---|---|
| [`demo.py`](demo.py) + [`demo-policy.json`](demo-policy.json) | Warden in 30 seconds: a pretend agent tries things, Warden decides (no server to start) | `uv run python examples/demo.py` |
| [`agent.py`](agent.py) | A minimal agent loop guarded by Warden with `WardenClient`, including waiting for approval | see the docstring (two terminals) |
| [`policy-tests.json`](policy-tests.json) | Example calls with the answer `policies/default.json` must give | `uv run warden test examples/policy-tests.json` |
| [`proxy-config.json`](proxy-config.json) | A `warden proxy` config for the filesystem MCP server | `uv run warden proxy --config examples/proxy-config.json` |
| [`claude-code/`](claude-code/README.md) | Warden in front of Claude Code's file access: policy, policy tests, pinned proxy config | see its README |
| [`e2e/`](e2e/README.md) | End-to-end scenario: real server, agents, proxy, approvals CLI, restart, audit checks | `bash examples/e2e/run_all.sh` |
| [`typescript/`](typescript/warden-client.ts) | A minimal TypeScript client that checks Warden's identity proof | see the comment at the top |

Policies and the rules they use: [docs/policies.md](../docs/policies.md). The proxy:
[docs/mcp-proxy.md](../docs/mcp-proxy.md).
