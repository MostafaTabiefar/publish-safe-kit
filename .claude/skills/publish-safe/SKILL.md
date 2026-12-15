---
name: publish-safe
description: Turn an internal/work project into a publishable public repo without leaking secrets, internal hosts, personal data, business-revealing schema or real data — survey, classify, rebuild generically on synthetic data, scan with a denylist, and hand over a push-ready folder. Use when asked to open-source, publish to GitHub, sanitize, anonymize or "make public" any code or docs from work.
---

# Publish safely

## Process
1. **Survey read-only.** For each source folder, list the purpose, the reusable generic parts, and the confidential content (with file paths). For secrets, record only the **file and type, never the value**.
2. **Build a denylist** outside the repo: company, brands, products, teams, people, hosts, server and database names, and business-specific table and measure names. Save it to `~/.publish-denylist.txt`.
3. **Rebuild, don't copy.** Create a fresh folder:
   - Copy only files that are already generic.
   - Rewrite the rest against a demo schema with synthetic data.
   - Replace real examples with fictional ones (`example.com`, "Sales Demo", `0912000000x`).
   - Never copy built bundles, `.env`, MCP or IDE configs, backups, exports, logs, screenshots or commercial fonts and logos.
4. **Make it real.** Add a README, a quick start on synthetic data, `.gitignore`, `.env.example` (key names only), a Claude skill if useful, and tests. Run the tests.
5. **Scan:** run `python publish_scan.py <folder> --denylist ~/.publish-denylist.txt` until it reports zero findings. Then review every binary file by eye.
6. **Hand over:** a fresh `git init` (never reuse history), the hook enabled, and a list of anything the owner must decide (license, ownership, secrets to rotate).

## Rules
- When unsure whether something is confidential, treat it as confidential.
- Remove volumes and sizes from examples (row counts, revenue, model size).
- Tell the user about any secret you saw in the source so they can rotate it, but name only its location.
