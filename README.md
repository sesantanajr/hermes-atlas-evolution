![Atlas Evolution — Causal self-improvement, sub-millisecond fleet observability, and zero-conflict reversible care for Hermes Agent](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/banner.jpg)

# Atlas Evolution

**Causal self-improvement, sub-millisecond fleet observability, and zero-conflict reversible care for Hermes Agent (`0.23.1` – `1.0.0+`).**
Turns recurring tool mistakes and same-turn recoveries into statistically proven lessons, scores whether every profile is genuinely improving (`0–100`), protects prompt caches and multiplex profile routes, detects post-update drift, and keeps your gateway and server healthy — with **zero telemetry, zero external dependencies, and one-command undo**.

**English** · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md) · [Documentation](docs/en-US/README.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki) · [Changelog](CHANGELOG.md)

[![Checks](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml/badge.svg)](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml)
[![Version](https://img.shields.io/github/v/tag/sesantanajr/hermes-atlas-evolution?label=version&sort=semver&color=2ea44f)](CHANGELOG.md)
[![Hermes Agent 0.23.1 - 1.0.0+](https://img.shields.io/badge/Hermes%20Agent-0.23.1%20%E2%80%93%201.0.0%2B-6f42c1)](https://github.com/NousResearch/hermes-agent)
![Hermes install scan: safe](https://img.shields.io/badge/Hermes%20install%20scan-safe-2ea44f)
![Python 3.11 to 3.14](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.14-3776ab)
![Dependencies: stdlib only](https://img.shields.io/badge/dependencies-stdlib%20only-555)
![Telemetry: zero](https://img.shields.io/badge/telemetry-zero-2ea44f)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

---

## Why Atlas Evolution

A long-running Hermes installation quietly accumulates friction across profiles: repeated tool errors, conflicting or idle plugins, unused or duplicated skills, repeated or contradictory memory entries injected into every prompt, stale overlays or parked stashes after a Hermes update, gateway memory pressure, and unapplied OS security patches.

Even in **Hermes Agent 1.0 ("The Olympus Release")**, native background review and skill curation remain unstructured per-session heuristics without cross-turn statistical measurement, causal error-to-recovery attribution, cross-profile fleet drift visibility, or cooperative hook arbitration.

**Atlas Evolution (`0.14.3`)** closes those gaps from inside Hermes without storing conversation text:

| Pillar | What `0.14.3` Delivers |
|---|---|
| **Sub-millisecond hot path** | `8 ms` SQLite WAL hook budget, optimistic savepoint-free batching with leader-follower drain, async background AST prewarming (zero cold turn stalls), and single-connection `mode=ro` prompt/status reads. |
| **Causal & cache-safe learning** | Tracks intra-turn error→recovery pairs (`recovery_daily`), filters benign `grep`/`rg`/`diff`/`cmp` exit-1 checks, orders active lessons deterministically by `lesson.id` to protect `prompt_caching.cache_ttl: auto`, and measures every lesson from first real exposure (`%/call` or `/day`). |
| **Hermes 1.0 multiplex & lineage** | Propagates owner/stranger session lineage across Hermes 1.0's single-process multiplex gateway, `advanced-delegation` `profile_routes`, `delegation.auto_resume` (`state.db` read-only fallback), continued Inbox routines, multimodal content blocks, and `hermes update` polite drain. |
| **Zero-conflict plugin ecosystem** | `with_lesson` never touches `{"success": true}` results and yields `transform_tool_result` (`return None`) to later error-transform plugins, delivering hints additively on `pre_llm_call`. Deep AST + catalog rules verify all 51 Hermes 1.0 hooks with zero false alarms against `atlas-token-cache`, `atlas-rtk`, `security-guidance`, or `+local` builds. |
| **Evolution Index (`0–100`)** | Daily per-profile score across **Tool reliability**, **Smooth turns**, **Low corrections**, **Lesson impact** (including live provisional 3-day `>= 50%` cuts), and **Runtime health** — rendered with a 5-part visual breakdown and ranked next actions. |
| **Memory, skill & experiment rigor** | Cleans exact `MEMORY.md`/`USER.md` duplicates (with backup), flags single-value numeric contradictions (`conflict`) without auto-dropping, runs Hermes' memory threat scanner on restore, stratifies skill outcomes on tool-using turns, and marks simultaneous config bursts (`>= 5`) as `confounded`. |
| **Fleet, offline doctor & drift** | One table for every profile, `fleet auto on|off`, gateway RSS vs. `agent_cache` budget, `overlay_pins` SHA-256 verification, `.git` plugin provenance (`drift_plugin_provenance`), daily isolated offline `hermes doctor`, OverlayFS-safe lock detection, and optional root-only Debian/Ubuntu `apt` care. |

---

## Visual Tour (`v0.14.3`)

### Web Panel — Overview & 5-Part Evolution Index Breakdown
![Dashboard Overview in v0.14.3 showing Evolution Index 99/100, 5-part breakdown progress bars, active insights, and quarantined reflector draft](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-overview-en.png)

### Web Panel — Multi-Profile Fleet, Hermes 1.0 Update & Auto-for-All
![Dashboard Fleet tab in v0.14.3 showing 5 profiles on 0.14.3, post-update 0.23.6 to 1.0.0 verification, and Auto-for-all switch](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-fleet-en.png)

### Web Panel — Basis-Aware Measured Lessons & Instant Filter
![Dashboard Lessons tab in v0.14.3 showing crisp tool badges, proven per-call reductions, live provisional measuring rates, and reflector draft](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-lessons-en.png)

### Interactive 15-Screen Terminal Menu
![Interactive 15-screen terminal menu in v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-menu-en.png)

More `0.14.3` Retina views: [Proposals](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-proposals-en.png) · [Environment & Zero-Conflict Scan](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-environment-en.png) · [Settings & `overlay_pins`](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-settings-en.png) · [Health](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-health-en.png) · [Terminal Fleet](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-fleet-en.png) · [Terminal Environment](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-environment-en.png)

---

## Quick Start

Requires **Hermes Agent `>= 0.23.1`** (fully optimized through **`1.0.0+`**) and `git`. Plugins are loaded per profile (`-p <profile>`).

```bash
# 1. Single profile — from the Hermes plugin catalog (reviewed pin)
hermes plugins install hermes-atlas-evolution
hermes plugins enable hermes-atlas-evolution

# Or directly from GitHub
hermes plugins install sesantanajr/hermes-atlas-evolution --enable
```

```bash
# 2. Every profile at once — using Hermes' own commands via install.sh
git clone https://github.com/sesantanajr/hermes-atlas-evolution.git
sh hermes-atlas-evolution/install.sh --all --install-missing             # from GitHub
sh hermes-atlas-evolution/install.sh --all --install-missing --catalog   # from the Hermes catalog
```

Installing hot-loads into a running gateway without restarting. Two minutes after load (or immediately via `hermes -p default evolution learn`), the first learning pass replays up to **14 days** of local `state.db` history read-only so scores and lessons start populated.

```bash
# 3. Inspect your fleet and enable reversible fleet care
hermes -p default evolution                # interactive 15-screen operator menu
hermes -p default evolution fleet          # every profile, gateway memory & post-update drift
hermes -p default evolution fleet auto on  # Auto mode across all profiles (undo: fleet auto off)
```

Next: [Getting Started](docs/en-US/getting-started.md) · [Upgrading to 0.14.3](docs/en-US/upgrading.md#updating-to-0143)

---

## Causal Architecture, Zero-Conflict Coexistence & Modes

```mermaid
flowchart LR
    H["Hermes 0.23-1.0 Hooks & 14d History"] --> S["Optimistic WAL Signals & Causal Recoveries"]
    S --> L["14 Templates & Quarantine Reflector"]
    L --> D["Cache-Safe Prompt & Cooperative Deferral"]
    S --> M["Poisson / Provisional Eval & 5-Part Index (0-100)"]
    R["Offline Doctor 1.0, Drift & 51-Hook AST Scan"] --> P["Reversible Proposals & Auto Care"]
    M --> P
```

### Zero-Conflict Ecosystem Coexistence

| Sibling Subsystem / Plugin | How `0.14.3` Coexists Without Conflict |
|---|---|
| **`atlas-token-cache` / `security-guidance` / `atlas-jev-research`** | Outcome-aware (`ok` vs `error`) & `BoolOp` AST analysis proves disjointness; `+local` builds are never flagged for catalog overwrite. |
| **`atlas-rtk` / `rtk-rewrite`** | `pre_tool_call` command hashes detect rewritten commands (`rewritten_command`) and suppress false `missing_dependency` lessons on rewriter binaries. |
| **`advanced-delegation` (`profile_routes` & `auto_resume`)** | Process-wide multiplex lineage + read-only `state.db` parent fallback preserves owner trust across worker profiles without leaking to strangers. |
| **`prompt_caching` (`cache_ttl: auto`)** | Top-K playbook & DM owner lessons sort deterministically by `lesson.id`, keeping system prompt prefixes byte-identical across counter updates. |
| **Later `transform_tool_result` error plugins** | Off-thread AST prewarm detects later non-`ok` transforms and yields `transform_tool_result` (`return None`), queuing hints for `pre_llm_call`. |
| **`hermes update` & polite drain** | Autopilot detects `gateway_state: "draining"` and `.updating` markers, deferring background work cleanly until the update finishes. |

### Autonomy Modes

| Mode | Acts by itself | Waits for your key |
|---|---|---|
| **Assist** *(default)* | Removes exact word-for-word duplicate entries between `MEMORY.md` and `USER.md` (saves a backup copy first). | Everything else. |
| **Auto** *(opt-in)* | Also retires ineffective/obsolete lessons, offers proven lessons across profiles (as candidates), locks skills rewritten `>= 3` times by the curator, moves failed `.install-*` folders to 30-day trash, repairs dead user gateway systemd Python paths, runs weekly `hermes pm gc` when unused tools `>= 300 MB`, and installs itself by catalog name in active profiles that never had it. | Disabling/removing/updating plugins, archiving skills, resolving numeric memory conflicts, editing Hermes settings, or OS upgrades. |
| **Manual** | Nothing — measures and proposes only. | Everything. |

Every automatic or approved action re-verifies the target profile on disk right before running and records a one-command undo (`hermes -p <profile> evolution decisions undo <id>`). Set `fleet_managed: false` in any profile where the lead profile must never act automatically.

---

## Essential Commands & Settings

Run `hermes -p <profile> evolution <command>` (`--lang en|pt` on all commands; `--format md|json` on all except `menu`).

| Command | Purpose |
|---|---|
| *(none)*, `menu` | Interactive 15-screen operator menu (`status` when piped or inside an agent shell). |
| `status` | Attention items, 5-part Evolution Index (`0–100`) & 7-day drivers, hook `p50`/`p95` cost, health summary. |
| `fleet [show \| check \| auto \| report \| schedule]` | All profiles in one table, Auto-for-all toggle, 24h fleet activity report, token-free daily cron. |
| `report [--days N]` | N-day digest (default `7`) vs. prior period: failures, stratified skill outcomes, lesson verdicts, review cost. |
| `learn` | Run an immediate learning pass now. |
| `lessons list \| review \| approve \| retire \| add \| export \| import` | Inspect (`%/call` or `/day` basis), review, write, or share lessons across profiles. |
| `proposals list \| approve <id> \| reject <id>` | Review open proposals (with confounding downgrade awareness); apply via Hermes' own command with undo. |
| `decisions list \| undo <id>` | Audit trail of operator and automatic actions, with one-step undo. |
| `environment [show \| scan \| catalog]` | Cross-profile plugin/skill audit, 51-hook AST overlap check, `+local` build protection, offline doctor. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Hermes health checks, backup-first repair, tool GC, and gateway systemd interpreter repair. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Run Hermes' `plugins update` across profiles (aligns `--ref` pins to the current profile's commit). |
| `system [check \| plan \| upgrade \| repair \| report]` | Safe root-only Debian/Ubuntu `apt` planning, systemd-isolated upgrade, and `dpkg` recovery. |
| `owner`, `skills`, `experiments`, `usage`, `schedule-digest` | Chat sender ownership, curator skill churn, change verdicts, token/cost estimates, staggered weekly cron. |

Key settings under `plugins.entries.hermes-atlas-evolution.settings` in `config.yaml` (or **Evolution → Settings**):
- `mode` (`assist` | `auto` | `manual`), `lessons` (`auto` | `suggest` | `off`), `language` (`auto` | `en` | `pt`)
- `fleet_managed` (`true`), `overlay_pins` (`["/path/build_overlay.py|docs/rebuild.md"]`)
- `reflector` (`true`), `reflector_daily_limit` (`6`), `autopilot_minutes` (`60`), `runtime_guard` (`true`)
- `owner_sender_ids` (`[]`), `owner_platforms` (`[]`), `tool_hints` (`false`), `agent_tools` (`false`), `slow_turn_seconds` (`60`)

Trust-widening settings (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_*`, `reflector_daily_limit > 6`, `overlay_pins`) are honored **only** from `config.yaml`, never from `<profile>/evolution/settings.json`.

---

## Disclosure (Hermes Catalog Rule 13)

Checked against the `0.14.3` codebase ([full threat model in SECURITY.md](SECURITY.md)):

- **Network:** Zero network sockets or HTTP calls of its own, zero telemetry, and zero self-updating code. Network activity happens only inside external tools when invoked: (1) Hermes' `plugins install` / `plugins update` (`evolution update`, `install.sh`, or Auto catalog install), (2) Hermes' `ctx.llm` for the reflector (`<= 6`/day redacted `<= 300`-char error excerpts, drafts always quarantined), and (3) owner-run `care doctor` or root-only `system plan|upgrade|repair` (`apt-get`).
- **Reads outside `<profile>/evolution/`:** Read-only, size-capped, non-blocking reads across profiles of the same Hermes root: `config.yaml` (with pure-stdlib `yaml_lite` fallback; secrets never logged or stored), `state.db` (`?mode=ro` URI, Hermes Rule HX015), `logs/agent.log` & `logs/update_receipts/`, `memories/MEMORY.md` & `USER.md`, `skills/` & `.hub/lock.json`, `cron/jobs.json`, `plugins/` manifests/git metadata and `<= 4 MB` of plugin `.py` parsed via `ast` (never imported), `cache/plugin-catalog.json`, `tools/facts.json`, gateway state/pid/heartbeat, `overlay_pins` scripts (read, never executed), and Linux `/proc` (including `/proc/<pid>/fd` lock checks), `systemctl`, `loginctl`, `apt`/`dpkg`, `/etc/os-release`. **Never touches `.env`, `*.env`, or `auth.json`.**
- **Writes outside `<profile>/evolution/`:** Exact duplicate removal in `memories/MEMORY.md` (with backup in `memory-backups/` and Hermes threat-scan verification on restore); failed `plugins/.install-*` moved to `evolution/trash/`; gateway systemd unit `ExecStart` repair (with `.bak` beside it); owner-requested `hermes config set` and digest/fleet scripts in `<profile>/scripts/`; and, only during root-run `system upgrade|repair`, `/var/lib/hermes-atlas-evolution/system/` (`0700`, latest 5 runs, including a `0600` pre-upgrade tarball of `/etc` containing machine credentials).
- **Commands executed:** Argument-list `hermes -p <profile> …` calls without a shell and with `HERMES_YOLO*` / `HERMES_ACP_AUTO_APPROVE` stripped (`curator lock|unlock`, `plugins install|update|remove|disable|enable`, `pm gc|doctor`, `backup --quick`, `doctor --fix`, `config set`, `cron create|remove`), plus `systemctl` for gateway repair, read-only `git --no-optional-locks` on Hermes' checkout, read-only `apt`/`dpkg` checks, and root-only `apt-get` via `systemd-run`.
- **What the agent sees:** Up to 8 active lessons (`<= 1,200` chars, deterministically ordered by `lesson.id`) in the system prompt; up to 5 DM owner lessons (`<= 900` chars) on first owner message; optional failing-tool hints (`tool_hints`, yielding cooperatively to later error transforms); fixed `runtime_guard` vetoes (including nested command substitutions, inline interpreter kills/deletes, and mutating `hermes evolution` subcommands); and `hermes_atlas_evolution_lessons` when `agent_tools` is enabled.
- **Background work & stored data:** Per long-running process, a 10-minute clock thread, off-thread transform prewarm, and low-CPU-priority learning pass (`autopilot_minutes`, default 60, deferred during `hermes update` polite drain), hourly gateway overlay snapshot, and daily 120s offline `hermes doctor` child (host-only checks run once on lead, skipped below 600 MB free RAM). Stores only counters, filtered failure signatures, intra-turn recovery program counters (`recovery_daily`), hashed session IDs, lessons, proposals, decisions, redacted reflector excerpts (14d), and 30d trash under `<profile>/evolution/` and `<root>/evolution/` (`0700`/`0600`).

---

## Compatibility & Documentation

- **Hermes Agent:** `>= 0.23.1` through **`1.0.0+`** ("The Olympus Release" — single-process multiplex gateway serving 11+ profiles, `advanced-delegation` `profile_routes` & `auto_resume`, `plugins.isolation: host` ready, `plugin-guard-v16` install scan `safe`).
- **Python & OS:** Python `3.11–3.14`, 100% standard library only (including standalone `yaml_lite` fallback). Tested in CI on Linux (`3.11–3.14`), macOS (`3.13`), and Windows (`3.13`).
- **Languages:** Runtime CLI, terminal menu, and dashboard UI in **English** and **Português (Brasil)** (`install.sh` and `evolution-review` skill also support **Español**); complete documentation and Wiki in **English**, **Español**, and **Português (Brasil)**.

| Language | README | Documentation Hub | Changelog | Wiki |
|---|---|---|---|---|
| **English** | [README.md](README.md) | [docs/en-US/](docs/en-US/README.md) | [CHANGELOG.md](CHANGELOG.md) | [Wiki (EN)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Getting-Started) |
| **Português (Brasil)** | [README.pt-BR.md](README.pt-BR.md) | [docs/pt-BR/](docs/pt-BR/README.md) | [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md) | [Wiki (PT-BR)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos) |
| **Español** | [README.es.md](README.es.md) | [docs/es/](docs/es/README.md) | [CHANGELOG.es.md](CHANGELOG.es.md) | [Wiki (ES)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos) |

## Contributing, Security & License

- **Contributing:** See [CONTRIBUTING.md](CONTRIBUTING.md). The 880+ unit test suite lives on the `tests` branch, and Retina screenshots live on the `assets` branch so profile clones stay fast and lightweight.
- **Security:** Report vulnerabilities privately via [SECURITY.md](SECURITY.md).
- **License & Author:** [MIT](LICENSE) · Created by **Sérgio Sant'Ana Júnior** ([LinkedIn](https://www.linkedin.com/in/sergiosantanacloud/)).
