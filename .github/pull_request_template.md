## Summary

<!-- 1–2 sentences describing what changed and why. Link the issue if there is one. -->

## Verification

- [ ] `python -m unittest discover -s tests -v` passes with a throwaway `HOME` / `HERMES_HOME` (`tests` branch or `tests-<branch>`)
- [ ] `hermes plugins validate . --json` reports `"ok": true` and `"security scan": "safe"` (or noted if Hermes CLI was unavailable)
- [ ] Every bug fix includes a regression test on `tests-<your-branch>` that fails without the fix

## Privacy, safety & zero-conflict guarantees

- [ ] Zero conversation text, prompts, tool arguments, raw tool output, memory text, or raw log lines stored
- [ ] Hooks fail open, respect per-caller SQLite timeouts (`35 ms` observers, `250 ms` `mode=ro` prompt/hints), and yield `transform_tool_result` cooperatively when a later plugin transforms errors
- [ ] Zero network access of its own, zero telemetry, zero self-updating code (catalog rule 3), and zero new runtime dependencies (Python 3.11+ stdlib only)
- [ ] Child processes strip approval-bypass variables (`HERMES_YOLO*`, `HERMES_ACP_AUTO_APPROVE`), and `.env` / `auth.json` are never touched (catalog rules 11 & 12)
- [ ] Every Hermes change is reversible, re-verified on disk right before execution, and recorded with its undo

## Documentation & localization (`EN` · `ES` · `PT-BR`)

- [ ] `README.md`, `README.pt-BR.md`, and `README.es.md` stay pure Markdown (no raw HTML, no commands piped into a shell) and keep the Rule-13 Disclosure accurate
- [ ] `docs/en-US/`, `docs/pt-BR/`, and `docs/es/` are updated in sync, with commands written as `hermes -p <profile> evolution …`
- [ ] Any new user-facing runtime/error string in Python has its `(English, Portuguese)` entry in `hermes_atlas_evolution/catalog.py`
- [ ] `CHANGELOG.md`, `CHANGELOG.pt-BR.md`, and `CHANGELOG.es.md` are updated
