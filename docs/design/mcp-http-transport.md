# Design: remote MCP servers in `warden proxy` (Streamable HTTP, proposal, not built)

## Problem

`warden proxy` only starts **local stdio** MCP servers. More and more MCP servers are
remote and only speak MCP's **Streamable HTTP** transport (one HTTPS endpoint, JSON-RPC
over `POST`, answers as JSON or as a stream of server-sent events). Calls to them can't
go through Warden today: the user has to connect the client to the server directly, and
nothing is checked.

## Approach

**Stdio on the client side, HTTP on the server side.** The client still launches
`warden proxy` as a stdio server, exactly as today. The only new part is how the proxy
talks to the real server: instead of starting a command, it sends each message to a
remote URL.

```json
{
  "agent_id": "claude-code",
  "tool_prefix": "issues.",
  "server": {
    "url": "https://mcp.example.com/mcp",
    "token_env": "ISSUES_MCP_TOKEN"
  },
  "approval": { "mode": "wait", "timeout_seconds": 120 }
}
```

- `server` has either `command` (today) or `url` (new), never both.
- Everything on the client side stays the same code: `tools/call` checking, `_meta`
  allow-list, `allow_server_requests`, approvals, limits. Only the transport under it is
  new, behind the same small interface the stdio server uses (send a message, receive
  messages).
- Why not a listening HTTP proxy (client → `http://127.0.0.1:port` → server)? It needs
  a listening socket, its own caller authentication, `Origin` checks against DNS
  rebinding and session handling on both sides. Every client that can use a remote
  server can also start a stdio one, so the bridge covers the same users with much less
  to get wrong. A listening mode can come later if someone needs it.

### The HTTP side

Following the MCP spec's Streamable HTTP transport:

- Every message to the server is one `POST` to the configured URL, with
  `Accept: application/json, text/event-stream`, the `Mcp-Session-Id` the server gave at
  `initialize` and the negotiated `MCP-Protocol-Version`.
- The answer is either one JSON body or an SSE stream. A stream may carry the server's
  own requests and notifications before the response; each goes through the same
  server-to-client checks as on stdio (refused unless in `allow_server_requests`).
- Messages the server sends on its own (a `GET` stream): not opened in the first
  version. Servers must work without it (the spec makes it optional).
- Session ended by the server (`404` with a session id): the pending call fails with a
  tool error. The proxy never re-sends a checked call on its own: the client decides.
- Built on the standard library (`http.client`, `ssl`), like `client.py`. No new runtime
  dependency.

### Fail closed

- **Only `https://`**, except `http://` to `127.0.0.1`, `localhost` or `::1` (for local
  test servers). No user name or password in the URL. Certificates always verified
  (optionally against a CA file from the config; never "don't verify").
- **No redirects.** Arguments go to the URL in the config and nowhere else; a `3xx` is an
  error.
- **No proxies from the environment** (`HTTPS_PROXY` is ignored), like `client.py`: the
  arguments of a checked call must go to the configured host only.
- **Limits**: maximum size of one JSON body and of one SSE event (same as the stdio line
  limit), a connect and read timeout, and a cap on how long one stream may stay open.
- **Anything unexpected** (wrong content type, a stream that ends without the response,
  a response with another id, invalid JSON): the call gets a tool error. A call Warden
  allowed is sent once; if the answer is lost, it's not sent again.
- **The upstream token** comes from the environment variable named in `token_env`,
  goes only in the `Authorization: Bearer` header to the configured URL, is never sent
  to Warden, never logged and never written in the config file (`warden proxy` already
  warns about secrets in the config).

## Threat model

- **A network attacker** between the proxy and the remote server: stopped by TLS with
  certificate checks and no plain `http://` to other hosts.
- **A remote server that misbehaves**: it can send oversized or endless streams (limits
  and timeouts), requests to the client (same refusal list as stdio), answers for ids it
  wasn't asked (dropped), redirects to collect the arguments elsewhere (refused).
- **An agent that wants an unchecked call to reach the server**: same as stdio. Only
  `tools/call` messages that Warden allowed are sent, exactly as checked.
- **Leaking the upstream token**: only in the header, only to that URL, never redirected.

## What it doesn't cover

- **The MCP authorization flow** (OAuth discovery, dynamic client registration, browser
  login, token refresh). The first version takes a ready token from the environment.
  Servers that only accept OAuth logins need a token obtained elsewhere until then.
- **A listening HTTP proxy** for clients that can't start stdio servers.
- **The old HTTP+SSE transport** (MCP 2024-11-05, two endpoints) and resuming a broken
  stream (`Last-Event-ID`).
- **What the remote server does with an allowed call.** It runs somewhere else, with its
  own permissions; Warden only decides whether the call is sent.
- **Data in the answers.** As with stdio, results are passed back unchecked.

## Tests planned

A fake Streamable HTTP server in the tests (stdlib `http.server` on `127.0.0.1`) that
answers with JSON, with SSE, with a server request before the response, with a redirect,
with an oversized event, too slowly, with a lost session and with a wrong id. Plus: config
refusals (`http://` to a remote host, user info in the URL, both `command` and `url`),
the token never appearing in logs or in what Warden receives, and the existing end-to-end
proxy tests run once over HTTP.
