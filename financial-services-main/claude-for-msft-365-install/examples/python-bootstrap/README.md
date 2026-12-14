# Bootstrap endpoint — Python reference

A minimal FastAPI implementation of the Claude in Office `/bootstrap` endpoint.
It validates the caller's Entra ID token and returns per-employee `skills` and
`mcp_servers` based on a simple first-match RBAC table.

## Run against your real Entra tenant

```bash
pip install -r requirements.txt
# Find your tenant ID:
python get_tenant_id.py you@yourcompany.com
export TENANT_ID=<your-tenant-guid>
python app.py
```

## Run locally with a fake token

```bash
pip install -r requirements.txt
export TENANT_ID=dev-tenant
TOKEN=$(python mint_dev_token.py --oid alice --group investment-banking)
DEV_JWKS_PATH=dev_jwks.json python app.py &
curl -H "Authorization: Bearer $TOKEN" \
     http://127.0.0.1:8080/bootstrap
```

## Customize

Everything you need to change lives in **`config.py`** — `app.py` should not need edits.

- Edit `SKILLS` and `MCP_SERVERS` — the full catalog you can hand out.
- Edit `RULES` — first matching rule wins; the empty `when: {}` at the bottom is the default.
- Replace the placeholder group/user names in `RULES` with your real Entra Object IDs (GUIDs).
- Group membership is read from the token's `groups` claim. If your tenant
  doesn't emit it, swap the `groups = ...` line in `app.py` for a lookup against
  your internal directory.
- Rules can be scoped per Office host with `"app": "word" | "excel" | "powerpoint"`.
  The server reads this value from the signed `office_app` token claim by default
  (`OFFICE_APP_CLAIM` can select a different claim). The caller-controlled
  `X-Claude-User-Agent` header is not an authorization source.
- For delegated access tokens that contain an `scp` claim, configure
  `REQUIRED_SCOPES` with the exact space- or comma-separated scope names your
  endpoint requires. The server rejects access tokens if no required scopes are
  configured, and rejects tokens missing any configured scope. ID-token mode
  (no `scp` claim) remains available when no scopes are configured.
- The `groups` claim is **not** in Entra tokens by default. Enable it under
  *App registration → Token configuration → Add groups claim* for your app.
- Swap the in-memory `RULES` for your real source of truth (DB, config service, etc.).

## Security

`DEV_JWKS_PATH` lets the server trust a self-issued signing key instead of
Microsoft's. It refuses to start unless bound to `127.0.0.1`. **Never** set it
in a deployed environment.
