---
name: repo-hygiene
description: Keep CVE1 commits clean and safe. Use before committing, when a diff contains data, outputs, credentials or machine paths, or when asked to review what would be pushed.
---

# Keep the repository clean

1. Run `git status` and `git diff --staged`; know every file you are about to commit.
2. Never stage: datasets, model weights, `outputs/`, virtual environments, `.env`
   files, keys, tokens, personal data or absolute machine paths.
3. Install the hooks once: `python -m pip install -e ".[dev]"` then
   `python -m pre_commit install`.
4. Run `python -m pre_commit run --all-files` (the hooks also run on every commit).
5. Scan the whole tracked tree: `python scripts/check_sensitive.py --all`.
6. If something sensitive was committed: rotate or revoke it first, then clean
   history. A later delete commit does not remove it from Git.
