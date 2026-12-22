# TODO

## Now

- [x] Verify the SHA-256 checkout fix makes PR #1's CI pass.
- [ ] Merge PR #1 after review.
- [ ] Enable GitHub Pages: repository Settings → Pages → Source: GitHub Actions,
      then confirm the `deploy-pages` workflow runs on `main`.
- [ ] Publish the `wiki-seed/` pages to the GitHub Wiki and check every link.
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
