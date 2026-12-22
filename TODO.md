# TODO

## Now

- [x] Verify the SHA-256 checkout fix makes PR #1's CI pass.
- [x] Merge PR #1.
- [x] Enable GitHub Pages with GitHub Actions as the source and verify the
      `deploy-pages` workflow succeeds on `main`.
- [x] Publish the `wiki-seed/` content pages to the GitHub Wiki (15 pages; the
      seed README is a publishing guide, not a wiki page).
- [ ] Install the commit guardrails locally: `python -m pip install -e ".[dev]"`
      and `python -m pre_commit install`.

## Next

- [ ] Add a sample-image walkthrough to the learning portal labs page.
- [ ] Record the first real experiment in `docs/experiments.md`.
- [ ] Add tests for CLI argument handling.
- [ ] Decide the PyTorch milestone and the first model project.

## Done

- [x] Bootstrap package, CLI, tests, docs and learning portal.
- [x] Add AGENTS guidelines, GitHub skills and instructions, SOUL, configs and
      commit guardrails.
