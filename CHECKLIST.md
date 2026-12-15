# Before you publish work-derived code

Code you wrote at work can leak more than secrets. Go through this list before the first push.

## 1. Permission
- [ ] Your employment contract or IP policy allows publishing it, or you have written permission.
- [ ] It is your own work. Credit co-authors; don't publish others' code as yours.
- [ ] Third-party assets have redistributable licenses: fonts, logos, icons, vendored libraries.

## 2. Secrets
- [ ] No tokens, API keys, passwords or connection strings with credentials. Run `publish_scan.py` and `gitleaks detect`.
- [ ] No files that embed keys: built bundles (`.pbiviz`, `dist/`), `.env`, MCP or IDE config (`.mcp.json`, `.vscode/settings.json`).
- [ ] **Rotate** any secret that ever sat in a shared folder, even if you never commit it.
- [ ] Start a **fresh git history**. Copying a repo carries every old commit with it.

## 3. Identity of the organization
- [ ] No company, brand, product, team, project or customer names. Build a denylist and scan with it.
- [ ] No hostnames, URLs, IPs, server, cluster or database names, registry URLs or internal tool names.
- [ ] No people: names, user names, emails, AD accounts and SIDs (RLS role members!), `createdBy` fields.
- [ ] No brand colours, logos or screenshots of internal tools.

## 4. Data
- [ ] No real data: CSV exports, query results, samples, logs, screenshots of dashboards, test fixtures copied from production.
- [ ] No **schema that reveals the business**: real table, column and measure names, segment definitions, status codes. Rewrite against a demo schema.
- [ ] No volumes: row counts, model sizes, order counts, revenue, even "as an example".
- [ ] Phone numbers and IDs in test data are obviously fake (`0912000000x`, `example.com`).

## 5. Make it a real project
- [ ] README: what it is, why it exists, quick start on **synthetic** data.
- [ ] `.gitignore` covers local config, logs, state, exports and build outputs.
- [ ] A LICENSE (MIT or Apache-2.0 for most tools; your choice).
- [ ] The tests pass on a clean checkout.
