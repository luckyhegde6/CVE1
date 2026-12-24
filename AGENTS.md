# AGENTS.md

Guidance for AI coding agents (and humans) working in CVE1.

## What this repository is

A Computer Vision engineering lab: small, tested Python modules in `src/cve1/`, a
static learning portal in `site/`, and living documentation in `docs/` and `wiki-seed/`.

## Golden rules

- Never commit secrets, tokens, credentials, private keys, personal data or
  machine-specific paths.
- Keep raw inputs untouched; write derived artifacts to `outputs/`.
- Do not commit datasets, model weights, virtual environments or generated outputs.
- Never claim a test, training run or deployment succeeded unless you ran it and
  saw the result.
- Make the smallest change that fully solves the task; no speculative abstractions.
- Match the existing style: Python 3, type hints, docstrings, ruff line length 88.

## Workflow

1. Read `SOUL.md`, `TODO.md` and the docs for the area you touch.
2. Inspect the branch, working tree and tests before editing.
3. For non-trivial work, state a plan: each step and how it is verified.
4. Implement, then run `python -m pytest` and `python -m ruff check .`.
5. Record behavior or result changes in `docs/experiments.md`.
6. Review the diff, commit with a clear scope, and open a PR instead of pushing to `main`.

## Planning and decision records

- Every implementation plan must include a task-specific visual explainer under
  `docs/assets/diagrams/` (SVG preferred) and embed/link it from the plan/spec.
- Record consequential design decisions using **Decision → Trade-off → Impact**
  in `docs/design_decisions.md` or the plan/spec; list alternatives when they
  materially change behavior or operations.
- Plans use verifiable steps and name assumptions, acceptance criteria, and
  deliberate exclusions. A visual is explanatory evidence, not a substitute for
  the written plan or tests.

## Repository layout

| Path | Purpose |
|---|---|
| `src/cve1/` | Reusable package: image IO, processing, CLI |
| `tests/` | Automated CPU-only tests |
| `scripts/` | Environment checks and repository guard scripts |
| `configs/` | Experiment configuration templates |
| `data/input/`, `data/processed/` | Local datasets (never committed) |
| `outputs/` | Generated artifacts (never committed) |
| `assets/` | Repository-level images and diagrams |
| `docs/` | Requirements, architecture, roadmap and experiment records |
| `site/` | Static GitHub Pages learning portal |
| `wiki-seed/` | Source Markdown for the GitHub Wiki |
| `.github/` | Workflows, agent skills and path-scoped instructions |
| `.agents/` | Tool-neutral agent skills for any assistant |

## Guardrails

- `pre-commit` blocks secrets, private keys, oversized files and PII.
- `python scripts/check_sensitive.py --all` scans the tracked tree.
- If something sensitive is ever committed: rotate or revoke it **first**, then clean
  history. Deleting the file in a later commit is not enough.

## Skills and rules

- `.github/skills/` holds reusable agent workflows for GitHub Copilot.
- `.agents/skills/` holds tool-neutral agentic workflows (plan, verify, hand off).
- `.github/instructions/` holds path-scoped rules for Python and security.
