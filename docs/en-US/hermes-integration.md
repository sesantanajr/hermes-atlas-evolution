# Hermes Integration & Zero-Conflict Design

**English** · [Português (Brasil)](../pt-BR/hermes-integration.md) · [Español](../es/hermes-integration.md) · [Docs Home](README.md)

Technical reference for how Atlas Evolution integrates with Hermes Agent `>= 0.23.1`, guarantees sub-millisecond non-blocking hooks, and eliminates plugin conflicts.

## 1. Zero-Conflict Plugin Coexistence (`0.14.2`)

Hermes executes `transform_tool_result` hooks in load order (`requires_plugins`, then alphabetical) and **keeps only the first non-`None` mutation**. Atlas Evolution `0.14.2` guarantees zero conflict both at runtime and during static analysis:

```mermaid
sequenceDiagram
    participant T as Failing Tool Call
    participant AE as Atlas Evolution (with_lesson)
    participant LP as Later Plugin (transform_tool_result)
    participant LLM as Next pre_llm_call

    T->>AE: status in ("error", "blocked") & not {"success": true}
    alt Later enabled plugin also transforms errors on this tool
        AE-->>LP: return None (yields transform slot!)
        LP-->>LLM: Later plugin's mutation preserved intact
        AE->>LLM: Delivers lesson hint additively in pre_llm_call
    else No later error-transform plugin on this tool
        AE-->>LLM: Appends concise 1-line lesson hint once per session
    end
```

### Static AST Compatibility Scanner (`environment.py`, `radar.py`)
`environment.code_hooks()` parses up to `4 MB` of each sibling plugin's `.py` files via Python's `ast` (never importing or executing plugin code):
- **Wrapper unwrapping:** Follows helper wrappers such as `measured("transform_tool_result", plugin.with_lesson)` and `self.<helper>(tool_name)` / module helper delegations.
- **Outcome disjointness (`ok` vs `error`):** Recognizes callbacks that guard on `status not in OK_SET`, `payload.get("success") is not True`, or `"error" in parsed` (`outcomes = "ok"`) vs. error-only handlers (`outcomes = "error"`). An `ok`-only plugin (e.g., citation enrichers, token caches, file-write security scanners) and an `error`-only handler have **zero overlap**.
- **Composed regex & set predicates:** Evaluates module-level `frozenset`/`set`/`tuple` constants and `re.compile(...)` allow/veto predicates (`VERBOS_LEITURA`, `VETO_EFEITO`) across delegated helpers, eliminating false high-risk conflict alerts between read-only caches and write-only security plugins.
- **Local patched build protection (`+local`):** Plugins carrying SemVer / PEP 440 `+local` build identifiers (e.g., `0.8.0+atlas.1`) or symlinked checkouts are excluded from catalog overwrite proposals.

![Environment tab in v0.14.2 showing offline doctor checks, user vs bundled plugins, and genuine overlap detection](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-environment-en.png)

## 2. Hook Budgets, Read-Only SQLite & Pooled Scope Safety

Every hook callback is wrapped in `selfcost.py` (wall-clock + thread CPU time) and fails open:

| Path | SQLite Mode & Timeout | Latency Optimization (`0.14.2`) |
|---|---|---|
| Observer hooks (`post_tool_call`, `post_llm_call`, etc.) | Shared WAL connection, **`35 ms`** `busy_timeout`, queued background flush | Never blocks a turn; `WAL` initialized once per `(db_path, pid)`. |
| System prompt (`playbook_section`) & `HintIndex` | Read-only URI (`?mode=ro`), **`250 ms`** `busy_timeout` | `60 s` TTL cache + `(COUNT(*), MAX(updated))` revision check skips correlated subqueries when unchanged. |
| CLI & Dashboard commands | Read/write WAL, **`5,000 ms`** `busy_timeout` | Warm gateway `p50`/`p95` isolated from 1-call cold CLI invocations. |
| Pooled multi-profile gateway (`secret_scope`) | `ScopeSwitchRefused` guard | `_read_hermes_config` verifies `get_config_path()` belongs to `self.home` before calling `load_config_readonly()`. |

## 3. Registered Hooks & Surfaces

- **Hooks (`plugin.yaml`):** `pre_tool_call` (runtime guard, skipped automatically under `plugins.isolation: host` so a crashed host never blocks tools), `post_tool_call`, `transform_tool_result` (only when `tool_hints: true` and `lessons != "off"`), `pre_llm_call`, `post_llm_call`, `post_api_request`, `api_request_error`, `post_auxiliary_call`, `on_session_end`, `on_session_finalize`, `on_session_reset`, `on_session_delete`, `on_skill_lifecycle`, `subagent_start`, `post_compaction`, `on_kanban_dispatch_tick`.
- **Dashboard Panel (`dashboard/`):** Zero-build vanilla JS over `window.__HERMES_PLUGIN_SDK__` React elements (never `innerHTML` or `eval`). Decisions require a verified Hermes login or Desktop grant plus `X-Atlas-Evolution: 1` (never open-dashboard session tokens).
- **Runtime Guard (`guard.py`):** Inspects up to `20,000` chars and `8` nested shell/interpreter levels (`bash -c`, `$()`, `eval`, `watch`, `find -exec`, `python -c`, `busybox`) in `< 0.7 s`, blocking commands that stop/kill the gateway, overwrite Hermes/Python/profile paths, or tamper with `hermes-atlas-evolution`.
