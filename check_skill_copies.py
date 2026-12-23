#!/usr/bin/env python3
"""Check that a skill shipped for several AI tools says the same thing everywhere.

Claude Code reads .claude/skills/<name>/SKILL.md and Codex / OpenCode read
.agents/skills/<name>/SKILL.md. When a repo ships both, they must be identical,
or one copy must be a short pointer that links to the other. Otherwise the tools
follow different instructions.

Usage: python -I check_skill_copies.py <repo>      exit 0 = ok, 1 = copies differ
Standard library only.
"""
import sys
from pathlib import Path

LOCATIONS = (".claude/skills", ".agents/skills")


def read(path):
    return path.read_text(encoding="utf-8").replace("\r\n", "\n")


def check(repo):
    repo = Path(repo)
    names = set()
    for loc in LOCATIONS:
        base = repo / loc
        if base.is_dir():
            names.update(p.parent.name for p in base.glob("*/SKILL.md"))
    problems = []
    for name in sorted(names):
        copies = [repo / loc / name / "SKILL.md" for loc in LOCATIONS]
        present = [c for c in copies if c.is_file()]
        if len(present) < 2:
            continue
        a, b = (read(c) for c in present)
        if a == b:
            continue
        # a pointer copy links to the other copy's folder
        if f"{LOCATIONS[0]}/{name}/SKILL.md" in b or f"{LOCATIONS[1]}/{name}/SKILL.md" in a:
            continue
        problems.append(f"{name}: {present[0].relative_to(repo)} and {present[1].relative_to(repo)} differ")
    return problems


def main():
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[-2])
        return 2
    problems = check(sys.argv[1])
    for p in problems:
        print("skill copies differ:", p)
    if problems:
        print("Make the copies identical (or make one a pointer to the other).")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
