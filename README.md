# Publish-Safe Kit

Tools for turning work-derived code into public repos **without leaking** secrets, internal hostnames, personal data, or the name of the place you work.

| File | What |
|---|---|
| `publish_scan.py` | Scanner (stdlib only). It checks secrets (keys, tokens, JWTs, connection-string passwords), private IPs, Windows user paths, emails, phone numbers and SIDs, plus **your own denylist** of company, project and person names in file contents *and* file names |
| `hooks/pre-commit` | Runs the scanner on staged files and blocks the commit if anything is found |
| `~/.publish-owner.txt` | Optional: your own name and account. Allowed in LICENSE files, and the account in repo paths (`owner/repo`); everywhere else they are still findings |
| `check_skill_copies.py` | Run by the hook too: fails when a skill's `.claude/skills` and `.agents/skills` copies differ, so Claude Code and Codex follow the same instructions |
| `.gitleaks.toml` | gitleaks config: the default rules plus Grafana tokens, connection-string passwords and Windows SIDs |
| [CHECKLIST.md](CHECKLIST.md) | What to check before the first push: permission, secrets, identity, data, project hygiene |
| `.claude/skills/publish-safe/` | Claude Code skill: sanitize an internal project into a public one, step by step |

## Use

```bash
# 1. your denylist lives OUTSIDE any repo: it is confidential itself
printf "acme\nacme-corp\nproject-falcon\nbi-prod-01\njohn.smith\n" > ~/.publish-denylist.txt

# 2. scan a folder (or what git would commit)
python publish_scan.py ./my-public-repo

# 3. block bad commits from now on
git -C ./my-public-repo config core.hooksPath "$(pwd)/hooks"
```

Sample output:
```
src/config.py:12: [password in connection string] Pas…3x
docs/setup.md:40: [denylist] acm…rp
README.md:3: [private IPv4] 10.…22

scanned 41 files (git), denylist terms: 5, findings: 3
binary files to review by eye (2): docs/demo.png, assets/logo.svg
```

The scanner is a safety net, not a guarantee. Read [CHECKLIST.md](CHECKLIST.md). The biggest leaks are usually *meaningful names* (tables, measures, segments) and *real data in examples*, not secrets.

## Use with AI agents

Use the repository skill [$publish-safe](.agents/skills/publish-safe/SKILL.md) from this checkout with ChatGPT/Codex tools. For a chat without filesystem access, attach the selected instructions and task files instead.

See [AI usage and an example request](docs/using-with-ai.md) for setup, scope and validation limits.

## Install the agent skill

```bash
npx skills add MostafaTabiefar/publish-safe-kit
```

This adds the skill to Claude Code, Codex, Cursor, Gemini CLI or another agent through the open [skills CLI](https://skills.sh). The skill uses this repository's tools and docs, so also clone the repository (`git clone https://github.com/MostafaTabiefar/publish-safe-kit`) and open your agent in that folder.
