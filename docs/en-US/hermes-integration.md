# Hermes Integration & Zero-Conflict Design

**English** · [Português (Brasil)](../pt-BR/hermes-integration.md) · [Español](../es/hermes-integration.md) · [Docs Home](README.md)

Technical reference for how Atlas Evolution `0.14.3` integrates with **Hermes Agent `0.23.1` – `1.0.0+` ("The Olympus Release")**, guarantees sub-millisecond non-blocking hooks, preserves multiplex session lineage, and eliminates plugin conflicts.

## 1. Zero-Conflict Plugin Coexistence (`0.14.3`)

Hermes executes `transform_tool_result` hooks in load order (`requires_plugins`, then alphabetical) and **keeps only the first non-`None` mutation** (alongside `FIRST_WINS` hooks `transform_api_error_classification` and `pre_verify` in Hermes 1.0). Atlas Evolution `0.14.3` guarantees zero conflict both at runtime and during static analysis:

```mermaid
sequenceDiagram
    participant T as Failing Tool Call
    participant AE as Atlas Evolution (with_lesson)
    participant LP as Later Plugin (transform_tool_result)
    participant LLM as Next pre_llm_call

    T->>AE: status in ("error", "blocked") & not {"success": true}
    alt Later enabled plugin also transforms errors on this tool (prewarmed off-thread)
        AE-->>LP: return None (yields transform slot in ~0 ms!)
        LP-->>LLM: Later plugin's mutation preserved intact
        AE->>LLM: Delivers lesson hint additively in pre_llm_call
    else No later error-transform plugin on this tool
        AE-->>LLM: Appends concise 1-line lesson hint once per session
    end
```

### Static 51-Hook AST Compatibility Scanner (`environment.py`, `radar.py`, `knowledge/`)
`environment.code_hooks()` parses up to `4 MB` of each sibling plugin's `.py` files via Python's `ast` (never importing or executing plugin code):
- **All 51 Hermes 1.0 hooks & keyword registrations:** Recognizes positional and keyword `ctx.register_hook(hook_name=..., handler=...)`, wrapper unwrapping (`measured("transform_tool_result", plugin.with_lesson)`), and parameter-seeded tool variable tracking (`_tool_vars_of`).
- **Outcome & `BoolOp` disjointness (`ok` vs `error`):** Recognizes `BoolOp(Or/And)` tool guards (`tool_name == "a" or tool_name == "b"`), flattened `elif` chains, preprocessing normalizations (`if tool == "tool_call": ...` without falsely narrowing scope), and `ok`-only vs `error`-only handlers — producing **zero false-positive overlaps** with `atlas-token-cache`, `atlas-rtk`, `atlas-jev-research`, `security-guidance`, `skill-retrieval`, or `agentmemory`.
- **Skill Hub, SemVer 2.0 & `+local` build accuracy:** Reads frontmatter `name:` from `SKILL.md` for `.usage.json` matching, fails closed if `.usage.json` is corrupt, skips Hub-locked skills (`.hub/lock.json`) and built-in `plan`, compares SemVer 2.0 prereleases properly (`1.0.0-rc.1 < 1.0.0`), and preserves `+local` patched plugin builds (`5.0.0+atlas.1`).

![Environment tab in v0.14.3 showing offline doctor 1.0 checks, zero-conflict plugin scan, and +local build protection](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-environment-en.png)

## 2. Sub-Millisecond Hook Budgets, Optimistic Batching & Multiplex Lineage

Every hook callback is wrapped in `selfcost.py` (wall-clock + thread CPU time) and fails open:

| Path | SQLite Mode & Budget | Latency & Architecture Optimization (`0.14.3`) |
|---|---|---|
| Observer hooks (`post_tool_call`, `post_llm_call`, etc.) | Shared WAL, **`8 ms`** `busy_timeout` (`3 ms` lock wait), `PRAGMA synchronous=NORMAL` on Linux/Windows (`FULL` on macOS) | Optimistic savepoint-free batching (savepoint replay only on error), leader-follower queue drain, and async `_drain_soon` deferred flush. |
| `transform_tool_result` (`with_lesson`) | Cached `HintIndex` (`250 ms` `?mode=ro` refresh) | Off-thread `compute_later_transforms()` prewarm on `_preload`; conservative yield if config is unread — **zero synchronous AST scans on turns**. |
| System prompt (`playbook_section`) & DM `_owner_lessons` | Read-only URI (`?mode=ro`), **`250 ms`** `busy_timeout` | `60 s` TTL cache + `(COUNT(*), MAX(updated))` revision check + deterministic `lesson.id` ordering for `prompt_caching.cache_ttl: auto`. |
| `status.build` & Dashboard `/snapshot` | Single read-only URI (`?mode=ro`) connection | Consolidated read queries + fresher lead-profile `system_check` adoption + `selfcost.summary` safe on `readonly=True`. |
| Multiplex gateway, `profile_routes` & `auto_resume` | Process-wide `_process_lineage` + read-only `state.db` fallback | Propagates parent owner/stranger trust across worker profiles and gateway restarts; automated `cron`/`subagent` turns never taint `strangers` for continued Inbox routines. |

## 3. Registered Hooks, Dashboard Panel & Hardened Runtime Guard

### The Dashboard Panel
`dashboard/` is zero-build vanilla JS over `window.__HERMES_PLUGIN_SDK__` React elements (never `innerHTML` or `eval`), featuring sequence-numbered tab/profile fetches against stale responses. Decisions require a verified Hermes login or Desktop grant plus `X-Atlas-Evolution: 1` (never open-dashboard session tokens).

### The Runtime Guard
`guard.py` inspects up to `20,000` chars and `8` nested shell/interpreter levels (`bash -c`, quote-aware balanced nested command substitutions, `eval`, `watch`, `find -exec`, `busybox`) in `< 0.7 s`:
- Allows benign `kill -0` / `kill -s 0` liveness probes while blocking lethal signals to gateway/Hermes PIDs.
- Inspects inline interpreter invocations (`python -c`, `node -e`, `ruby -e`, `perl -e`) for lethal `os.kill` / `os.killpg` / `process.kill` calls and protected-path removals (`shutil.rmtree`, `os.remove`, `os.unlink`, `Path.unlink`, `fs.rmSync`).
- Blocks agent-invoked mutating `hermes evolution` / `python -m hermes_atlas_evolution` subcommands (`approve`, `retire`, `apply`, `undo`, `auto`, `fix`, `upgrade`, `update`, etc.) while keeping read-only inspection (`status`, `report`, `lessons list`) open.
- Skipped automatically under `plugins.isolation: host` (surfaced via the `Runtime guard off (plugin host)` pill) so a crashed plugin host never blocks tools.

### What the Plugin Reads
All external Hermes files (`config.yaml` with `yaml_lite` fallback, `state.db` via `?mode=ro`, `logs/agent.log`, `logs/update_receipts/`, `memories/`, `skills/`, `plugins/`, `cron/jobs.json`, `tools/facts.json`, `overlay_pins`) are opened read-only with non-blocking flags and size caps. **`.env`, `*.env`, and `auth.json` are never touched.**

### Where the Next Validation Has the Most Value
Field validation on multi-profile Hermes `1.0.0+` gateways comparing causal `recovery_daily` reflector drafts, provisional 3-day lesson rates, and stratified `skill_outcomes` against manual turn audits.
