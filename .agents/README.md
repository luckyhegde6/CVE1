# .agents

Tool-neutral home for agentic development assets. `.github/` holds the
GitHub-specific configuration; this directory holds skills that any agent
(OpenCode, Copilot, Claude Code, Codex, Cursor, ...) can load.

## Layout

| Path | Purpose |
|---|---|
| `skills/` | Reusable agent workflows, one `SKILL.md` per skill |

## Skills

- `plan-change` — turn a request into a small, verifiable plan.
- `verify-work` — run the checks and report evidence honestly.
- `session-handoff` — keep TODO, docs and the next session's context current.

Keep skills short and imperative. A skill states when to use it, the steps, and
how to know it worked.
