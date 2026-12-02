# Design notes

Every major feature starts with a short note here: the problem, the approach, the threat
model and what it doesn't cover. Notes marked *proposal* are not built yet.

## Policies and the engine

- [nested-arguments.md](nested-arguments.md): conditions on nested arguments (`["headers", "to"]`)
- [negated-conditions.md](negated-conditions.md): "otherwise" rules (negation) and `contains`
- [no-shell-syntax.md](no-shell-syntax.md): `no_shell_syntax`, commands without shell tricks
- [path-part-in.md](path-part-in.md): `path_part_in`, deny a file or folder name anywhere in a path
- [url-schemes.md](url-schemes.md): URL schemes and ports in `host_in`
- [per-agent-rules.md](per-agent-rules.md): rules that apply to some agents only
- [presets.md](presets.md): policy presets, `warden init --preset` (*proposal*)
- [init-from-mcp.md](init-from-mcp.md): `warden init --from-mcp` (*proposal*)

## Identity and limits

- [agent-tokens.md](agent-tokens.md): per-agent tokens
- [secure-by-default.md](secure-by-default.md): agent tokens on by default
- [server-identity.md](server-identity.md): proving that Warden is Warden
- [rate-limits.md](rate-limits.md): per-agent rate limits and quotas

## Approvals

- [persistent-approvals.md](persistent-approvals.md): approvals that survive a restart
- [keyed-action-hash.md](keyed-action-hash.md): a keyed (HMAC) `action_hash`
- [approval-hygiene.md](approval-hygiene.md): stale approvals, required `action_hash`
- [group-approvals.md](group-approvals.md): deciding several approvals at once
- [sticky-rejections.md](sticky-rejections.md): a rejected action stays rejected

## Audit log

- [audit-chain.md](audit-chain.md): the tamper-evident (hash-chained) audit log

## Clients and the MCP proxy

- [sdk.md](sdk.md): the Python SDK (`warden.sdk`, `@guard`)
- [mcp-proxy.md](mcp-proxy.md): the MCP proxy (`warden proxy`)
- [proxy-hardening.md](proxy-hardening.md): `_meta` and server-to-client requests
- [proxy-stuck-server.md](proxy-stuck-server.md): a server that stops reading, a client that leaves
- [mcp-http-transport.md](mcp-http-transport.md): remote MCP servers over Streamable HTTP (*proposal*)
- [claude-code-hook.md](claude-code-hook.md): `warden hook` for Claude Code (*proposal*)
