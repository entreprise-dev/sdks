# Entreprise.dev for coding agents

French company data in your agent: a remote MCP server with 32 tools, and a skill that shows the agent how to call the API.

Create a key in the [dashboard](https://entreprise.dev/dashboard/cles), then export it before starting your agent:

```bash
export ENTREPRISE_API_KEY="your_key"
```

## Install

### Claude Code

Plugin, with the MCP server and the skill:

```bash
claude plugin marketplace add entreprise-dev/sdks && claude plugin install entreprise-dev@entreprise-dev
```

Or the MCP server alone, shared with your team through `.mcp.json`. Keep the single quotes: the file then holds the variable name, never your key.

```bash
claude mcp add --transport http entreprise https://api.entreprise.dev/mcp \
  --scope project --header 'Authorization: Bearer ${ENTREPRISE_API_KEY}'
```

Run `/mcp` in Claude Code to check the connection.

### Claude.ai and ChatGPT

Add `https://api.entreprise.dev/mcp` as a connector and sign in. There is no key to copy:

1. The client finds the authorization server and registers itself (dynamic client registration, no secret).
2. You sign in to Entreprise.dev and approve the scopes.
3. The client exchanges the code with PKCE `S256`, mandatory under OAuth 2.1, for a 1 hour access token and a rotating 30 day refresh token.

OAuth callbacks must use `https://`. The one exception (RFC 8252) is for native clients: `http://` on `localhost`, `127.0.0.1` or `[::1]`, on any port. Terminal clients can also connect with a key, as shown above.

### Codex

```bash
codex mcp add entreprise --url https://api.entreprise.dev/mcp --bearer-token-env-var ENTREPRISE_API_KEY
```

### Cursor

Add to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "entreprise": {
      "url": "https://api.entreprise.dev/mcp",
      "headers": { "Authorization": "Bearer ${env:ENTREPRISE_API_KEY}" }
    }
  }
}
```

### Antigravity

Add to `~/.gemini/config/mcp_config.json`, with your own key:

```json
{
  "mcpServers": {
    "entreprise": {
      "serverUrl": "https://api.entreprise.dev/mcp",
      "headers": { "Authorization": "Bearer YOUR_KEY" }
    }
  }
}
```

### The skill, for Codex, Cursor and Antigravity

```bash
npx skills add entreprise-dev/sdks --skill entreprise-dev
```

## Try it

- "Is RENAULT SAS (780129987) in good financial health?"
- "List software companies in Paris with 10 to 49 employees that I may contact."
- "Migrate this project from the Pappers API to Entreprise.dev."

## Tools

| Tool | Purpose |
| --- | --- |
| `search_companies` | Search by name, SIREN or filters |
| `get_company` | Full profile, enriched from the official registers |
| `get_company_signals` | Health, public ratios, governance, workforce, compliance |
| `prospect_companies` | Active legal entities without a known opt-out, with evidence |
| `get_company_documents` | Public filings, with download tokens |
| `get_company_annual_accounts` | Filed annual accounts, line by line, without confidential figures |
| `get_association`, `search_associations` | Associations from the RNA register, by number, name or purpose |
| `get_establishment`, `batch_companies` | One establishment by SIRET, up to 100 companies at once |
| `get_company_directors`, `get_company_financials`, `get_company_annual_accounts`, `get_company_court_decisions`, `get_company_properties`, `get_company_contracts`, `get_company_history`, `get_company_group`, `get_company_compliance`, `get_company_ip` | One section of a company |
| `get_company_bodacc` | Full BODACC history, page by page, filtered by `famille`, `date_min` and `date_max` |
| `get_association`, `search_associations` | Associations of the RNA register |
| `list_watches`, `watch_company`, `watch_companies_bulk`, `unwatch_company` | Watched companies, by webhook or email |
| `list_alerts`, `create_alert`, `delete_alert`, `list_alert_deliveries` | Saved alerts on market events |
| `list_webhooks`, `create_webhook`, `delete_webhook` | Webhooks |
| `get_account_usage` | Plan and monthly usage |

`get_company_bodacc` returns 25 notices by default and 100 at most (`limit`). While `notices_truncated` is `true`, pass `next_cursor` back as `cursor`; `notices_total` counts every match. `depot.date_cloture` is an ISO date, `depot.confidentiel` flags confidential accounts, and `annule_par` names the notice that cancels this one.

A tool call costs the same as its `/v1` route: 1 credit for a successful company lookup or search page, 1 per company found for `batch_companies`. Watches, alerts, webhooks and usage are free, and each webhook or email delivery costs 0 credits. See [pricing](https://entreprise.dev/pricing.md) and the [MCP documentation](https://entreprise.dev/mcp.md).

## License

MIT
