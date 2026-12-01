# x402 delivery check MCP server

Small stdio MCP server used by `config/examples/mcp/x402_delivery_check.yaml`.

## Tool

- `check(url: str)` — calls `GET https://vet402.com/api/v1/check?url=<url>` and returns:
  - `verdict`: `ALLOW`, `WARN`, or `BLOCK`
  - `should_stop_payment`: `true` only for `BLOCK`
  - `fail_open`: `true` when the HTTP check could not complete (verdict defaults to `ALLOW`)

## Run directly (debug)

From the ROMA repository root:

```bash
uv run python config/examples/mcp/vet402_check/vet402_check_server.py
```

## Tests

```bash
cd config/examples/mcp/vet402_check
uv run --with fastmcp --with pytest pytest test_check_logic.py -q
```