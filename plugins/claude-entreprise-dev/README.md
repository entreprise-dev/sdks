# Entreprise.dev for coding agents

French company data in your agent: a remote MCP server with 23 tools, and a skill that teaches the agent to integrate the API properly.

Create a key in the [dashboard](https://entreprise.dev/dashboard/cles), then export it before starting your agent:

```bash
export ENTREPRISE_API_KEY="your_key"
```

## Install

### Claude Code

MCP server and skill:

```bash
claude plugin marketplace add entreprise-dev/sdks && claude plugin install entreprise-dev@entreprise-dev
```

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
| `get_establishment`, `batch_companies` | One establishment by SIRET, up to 100 companies at once |
| `get_company_directors`, `get_company_financials`, `get_company_bodacc`, `get_company_court_decisions` | One section of a company |
| `list_watches`, `watch_company`, `watch_companies_bulk`, `unwatch_company` | Watched companies, by webhook or email |
| `list_alerts`, `create_alert`, `delete_alert`, `list_alert_deliveries` | Saved alerts on market events |
| `list_webhooks`, `create_webhook`, `delete_webhook` | Webhooks |
| `get_account_usage` | Plan and monthly usage |

A successful company tool call costs 1 credit, `batch_companies` 1 credit per company found; watches, alerts, webhooks and usage are free. Claude.ai and ChatGPT connect to `https://api.entreprise.dev/mcp` through OAuth, without a key. See [pricing](https://entreprise.dev/pricing.md) and the [MCP documentation](https://entreprise.dev/mcp.md).

## License

MIT
