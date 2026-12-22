---
name: verify-work
description: Verify work in CVE1 before reporting it done. Use after any code or docs change, before committing, or when asked whether something works.
---

# Verify before claiming success

1. Run `python -m pytest` and `python -m ruff check .`.
2. Run the sensitive-data guard: `python scripts/check_sensitive.py --all`.
3. For scripts, also run their self-check, e.g.
   `python scripts/check_sensitive.py --self-test`.
4. For deployment or web claims, check the real artifact: open the live URL,
   read the workflow run, look at the output.
5. Report exactly what ran, what passed, and what could not be checked here.

Never say a test, run or deployment passed because it should have.
