---
name: session-handoff
description: Keep continuity across agent sessions in CVE1. Use at the end of a work session or when picking up an old one.
---

# Session handoff

Before stopping:

1. Update `TODO.md`: what is done, in progress or blocked.
2. Record real results in `docs/experiments.md`; never invent numbers.
3. Commit and push the branch, or state clearly what is left uncommitted.
4. Write the one thing the next session should do first.

When resuming:

1. Read `AGENTS.md`, `SOUL.md`, `TODO.md` and the Wiki Session Handoff page.
2. Run `git status`, `git log --oneline -5` and the tests before changing anything.
3. Trust the repository over memory of the previous session.
