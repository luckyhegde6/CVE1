# Engineering Standards

## Code quality
- Python 3, PEP 8, type hints and useful docstrings.
- Small cohesive functions; separate preprocessing, models, training, inference and evaluation.
- Structured logging and explicit exceptions; no silent failure.
- Config-driven experiments; deterministic seeds where applicable.
- No secrets, credentials or personal data in Git.

## Data and experiments
- Preserve raw data; store transformations separately.
- Record source, license, version, splits, class balance and leakage checks.
- Track dataset/model versions and experiment configurations.
- Report metrics appropriate to the task; include confidence intervals or repeated runs when justified.
- Keep visual examples alongside quantitative metrics.

## Testing
- Unit tests for pure functions and edge cases.
- Integration tests for IO and pipeline boundaries.
- Regression tests for discovered bugs.
- Performance tests with stated hardware and dataset.
- Never report tests as passing unless they were run.

## Git workflow
1. Inspect branch, status, tree, dependencies and tests.
2. Understand existing patterns and unrelated changes.
3. Plan non-trivial work before editing.
4. Implement incremental changes.
5. Run tests, lint and type checks as applicable.
6. Review the diff and update docs.
7. Commit with clear scope.
8. Push, open PRs, merge or delete branches only when authorized.

## Project lifecycle
Problem definition → research/feasibility → system design → implementation → testing → evaluation → optimization → documentation → deployment.