# Entreprise.dev SDKs, Agent Skill & Claude Code Plugin

Official developer packages for **[entreprise.dev](https://entreprise.dev)**, the unified French company data API (INSEE SIRENE, INPI RNE, BODACC, BCE ratios, annual accounts, RNA WALDEC, Judilibre, enrichment pack) with a drop-in Pappers v2 compatibility bridge and a remote MCP server.

## Packages

| Package | Path | Registry / Install |
| --- | --- | --- |
| **TypeScript / Node 20+ SDK** | [`sdks/typescript`](sdks/typescript) | `pnpm add @entreprise-dev/sdk` (`npm` / `bun`, zero runtime dependencies) |
| **Python 3.10+ SDK (sync & async)** | [`sdks/python`](sdks/python) | `uv add entreprise-dev` (`import entreprise_dev`) |
| **Agent Skill (`SKILL.md`)** | [`skills/entreprise-dev`](skills/entreprise-dev) | Compatible with Claude Code, Codex, Cursor, Antigravity |
| **Claude Code Plugin** | [`plugins/claude-entreprise-dev`](plugins/claude-entreprise-dev) | `claude plugin marketplace add entreprise-dev/sdks && claude plugin install entreprise-dev@entreprise-dev` |

## Endpoints

- **Native `/v1` API**: `https://api.entreprise.dev/v1` ([OpenAPI](https://api.entreprise.dev/openapi.json))
- **Pappers v2 Compatible Bridge**: `https://compat.entreprise.dev/v2` *(independent service, not affiliated with Pappers)*
- **Remote MCP Server (26 tools, OAuth 2.1 + PKCE, ChatGPT & Claude Apps)**: `https://api.entreprise.dev/mcp`
- **LLM Documentation Index**: `https://entreprise.dev/llms.txt`

## Quick Start

### TypeScript

```ts
import { EntrepriseClient, PappersClient } from "@entreprise-dev/sdk";

const client = new EntrepriseClient({ apiKey: process.env.ENTREPRISE_API_KEY! });
const { data } = await client.getCompanySignals("780129987");

// Drop-in Pappers v2 migration
const pappers = new PappersClient({ apiKey: process.env.ENTREPRISE_API_KEY! });
const company = await pappers.entreprise({ siren: "780129987" });
```

### Python

```python
import os
from entreprise_dev import EntrepriseClient, PappersClient

with EntrepriseClient(os.environ["ENTREPRISE_API_KEY"]) as client:
    signals = client.get_company_signals("780129987")["data"]

with PappersClient(os.environ["ENTREPRISE_API_KEY"]) as pappers:
    company = pappers.entreprise(siren="780129987")
```

### Claude Code / MCP

```bash
claude plugin marketplace add entreprise-dev/sdks
claude plugin install entreprise-dev@entreprise-dev
```

## License

MIT
