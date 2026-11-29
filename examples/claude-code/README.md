# Warden in front of Claude Code's file access

A starter setup for trying Warden on your own machine: Claude Code talks to the
[filesystem MCP server](https://www.npmjs.com/package/@modelcontextprotocol/server-filesystem)
through `warden proxy`, and every file call is checked first.

| File | What it is |
|---|---|
| `policy.json` | What Claude may do with files in one workspace folder |
| `policy-tests.json` | 24 example calls with the answer the policy must give (`warden test`) |
| `proxy-config.json` | How the proxy starts the filesystem server (version pinned) |

What the policy does, for `/Users/me/workspace/` only:

- **Allowed:** reading, listing, searching, file info, creating folders.
- **Needs your approval:** writing, appending, editing, moving and copying files.
- **Denied:** anything outside the workspace; anything whose path contains `.env`, `.ssh/`,
  `.aws/`, `.gnupg/`, `.git/`, `.netrc`, `.pem`, `id_rsa` or `id_ed25519` (any case);
  `read_multiple_files`, because it takes a list of paths, which rules can't check one by
  one; any tool or argument the policy doesn't list.

## 1. Pick your workspace folder

Replace `/Users/me/workspace` with your folder in `policy.json` (all the `startswith`
values), `policy-tests.json` and `proxy-config.json`. Keep the final `/` in the policy:
`/Users/me/workspace` without it would also match `/Users/me/workspace-evil`. Then check
that everything still holds:

```sh
uv run warden check examples/claude-code/policy.json --strict
uv run warden test examples/claude-code/policy-tests.json
```

Better: copy the folder somewhere outside the repository first, so your changes and your
paths don't end up in git.

## 2. Start Warden

In a terminal you keep open:

```sh
export WARDEN_ADMIN_KEY="$(openssl rand -hex 32)"   # save it: you need it to approve
uv run warden agent add claude-code                  # prints the agent token (wdn_...)
uv run warden serve --policy examples/claude-code/policy.json --agents warden-agents.json
```

## 3. Add the proxy to Claude Code

Use absolute paths and give the token through the environment, never the config file:

```sh
claude mcp add -e WARDEN_AGENT_TOKEN=wdn_... warden-fs -- \
  uv run --directory /path/to/AGENTWARDEN \
  warden proxy --config /path/to/AGENTWARDEN/examples/claude-code/proxy-config.json
```

`claude mcp list` should show `warden-fs` as connected. Remove any direct entry for the
filesystem server: the proxy only protects calls that go through it.

## 4. Approve or refuse

When Claude writes a file, the call waits (up to 120 seconds) and the proxy prints an
approval id. In a second terminal with the same `WARDEN_ADMIN_KEY`:

```sh
uv run warden approvals list --group
uv run warden approvals approve <approval id>
```

If Claude Code gives up waiting before you approve, set `"mode": "error"` in
`proxy-config.json`: Claude is told the approval is pending, and the same call goes
through once after you approve it.

## What this does NOT protect

- **Claude Code's own tools.** `Read`, `Write`, `Edit` and `Bash` don't go through MCP, so
  Warden never sees them. To make Claude use only the guarded tools while you try this,
  turn them off in a test project's `.claude/settings.json`:

  ```json
  { "permissions": { "deny": ["Read", "Write", "Edit", "MultiEdit", "Bash", "Glob", "Grep"] } }
  ```

- **Paths are checked as text.** Symlinks inside the workspace that point outside it
  aren't seen by Warden (the filesystem server has its own checks for this).
- **Search results show file names.** `search_files` and `directory_tree` can list a
  `.env` file's name; reading it is still denied.

See [docs/mcp-proxy.md](../../docs/mcp-proxy.md) for every proxy setting and
[SECURITY.md](../../SECURITY.md) for the full list of limits.

## Tell us how it went

What did Warden block that it shouldn't have? Which rule was hard to write? Please open an
issue: this setup exists to find out.
