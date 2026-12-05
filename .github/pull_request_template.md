## What and why

<!-- One or two sentences. Link the issue or design note (docs/design/) if there is one. -->

## Checklist

- [ ] `uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest --cov` passes
- [ ] Every new security behaviour has a test; no existing test was weakened or deleted
- [ ] Still fails closed: nothing that used to deny now allows
- [ ] No tool arguments or secrets are logged, stored or echoed in errors
- [ ] `CHANGELOG.md` (Unreleased) updated if users will notice the change
- [ ] `SECURITY.md` / the latest `docs/security-audit-*.md` still honest about what's left
