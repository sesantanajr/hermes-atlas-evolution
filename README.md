![Atlas Evolution — Self-improvement, fleet observability, and reversible care for Hermes Agent](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/banner.jpg)

# Atlas Evolution

**Zero-conflict self-improvement, fleet observability, and reversible care for Hermes Agent.**
Turns recurring tool errors into measured one-sentence lessons, tracks whether every profile is evolving (`0–100`), detects post-update drift, and keeps your gateway and server healthy — with zero telemetry, zero dependencies, and step-by-step undo.

**English** · [Português (Brasil)](README.pt-BR.md) · [Español](README.es.md) · [Docs](docs/en-US/README.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki) · [Changelog](CHANGELOG.md)

[![Checks](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml/badge.svg)](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml)
[![Version](https://img.shields.io/github/v/tag/sesantanajr/hermes-atlas-evolution?label=version&sort=semver&color=2ea44f)](CHANGELOG.md)
[![Hermes Agent >= 0.23.1](https://img.shields.io/badge/Hermes%20Agent-%E2%89%A5%200.23.1-6f42c1)](https://github.com/NousResearch/hermes-agent)
![Hermes install scan: safe](https://img.shields.io/badge/Hermes%20install%20scan-safe-2ea44f)
![Python 3.11 to 3.14](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.14-3776ab)
![Dependencies: none (stdlib)](https://img.shields.io/badge/dependencies-stdlib%20only-555)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

---

## Why Atlas Evolution

A long-running Hermes installation quietly accumulates friction across profiles: repeated tool mistakes, conflicting or dead plugins, unused or duplicated skills, repeated memory entries in every prompt, stale overlays or stashes after a Hermes update, gateway memory pressure, and unapplied OS security patches.

**Atlas Evolution** (`hermes-atlas-evolution`) observes every profile from inside Hermes without storing conversation text, explains what moved and what to fix first, coexists cleanly with every other plugin, and applies only safe, reversible actions under your control.

| Capability | What you get |
|---|---|
| **Fleet in one view** | `hermes -p default evolution fleet` and the **Fleet** tab show every profile's version, mode, pass health, lessons, failures, slow turns, gateway memory vs. cache budget, post-update drift, and Hermes log warnings. |
| **Measured lessons** | Recurring failures (`>= 3` hits across `>= 2` sessions or days) become concise lessons, measured from first exposure (`p < 0.10` or provisional 3-day >= 50% failure cut) and retired automatically if they do not help. |
| **Zero-conflict runtime** | `with_lesson` never touches `{"success": true}` results; if a later plugin also transforms errors on that tool, Atlas Evolution yields `transform_tool_result` (`return None`) and delivers the hint additively on `pre_llm_call`. |
| **Evolution index (0–100)** | Daily score per profile across tool reliability, turn quality, owner feedback, proven lessons, and Hermes health — with 7-day deltas and top ranked actions. |
| **Post-update drift** | Reads Hermes update receipts, `overlay_pins` SHA-256 builders, parked git stashes, disabled plugins, and missing `.git` plugin provenance (`drift_plugin_provenance`). |
| **Daily offline doctor** | Runs Hermes' own `hermes doctor` checks offline once a day per active profile, repairs broken gateway `ExecStart` Python paths when safe, and guards `.env` / `auth.json`. |
| **Runtime guard** | Vetoes agent terminal commands that would stop/restart the gateway, wipe Hermes or its Python environment, or disable/tamper with this plugin. |
| **Safe Linux updates** | Optional root-only Debian/Ubuntu `apt` planning, systemd-isolated upgrades with `/etc` backup, and interrupted `dpkg` recovery. |

---

## Visual Tour (`v0.14.2`)

### Dashboard — Overview & Evolution Index
![Dashboard Overview in v0.14.2 showing Evolution Index 98/100, active lessons, reflector draft approval, and profile sharing commands](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-overview-en.png)

### Dashboard — Multi-Profile Fleet, Gateway Memory & Post-Update Drift
![Dashboard Fleet tab in v0.14.2 showing 5 profiles, gateway memory budget, post-update drift, Hermes log warnings, and Auto-for-all switch](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-fleet-en.png)

### Dashboard — Measured Lessons & Instant Filter (`0.14.2`)
![Dashboard Lessons tab in v0.14.2 with instant search bar, active template lessons, measured failure-rate reductions, and reflector draft](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-lessons-en.png)

### Interactive Terminal Menu (15 Screens) & Fleet CLI
![Interactive 15-screen terminal menu in v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-menu-en.png)

More `0.14.2` views: [Proposals](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-proposals-en.png) · [Environment & Zero-Conflict Scan](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-environment-en.png) · [Settings & `overlay_pins`](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-settings-en.png) · [Health](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-health-en.png) · [Terminal Fleet](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-fleet-en.png)

---

## Quick Start

Requires **Hermes Agent 0.23.1+** and `git`. Plugins are loaded per profile (`-p <profile>`).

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

Installing hot-loads into a running gateway without restarting. On its first pass (2 minutes after load, or immediately with `hermes -p default evolution learn`), it replays up to 14 days of local history so scores and lessons start populated.

```bash
# 3. Inspect your profiles and enable fleet care
hermes -p default evolution                # interactive 15-screen menu
hermes -p default evolution fleet          # every profile, gateway memory & drift
hermes -p default evolution fleet auto on  # Auto mode across all profiles (reversible via fleet auto off)
```

Next: [Getting started](docs/en-US/getting-started.md) · [Upgrading to 0.14.2](docs/en-US/upgrading.md#updating-to-0142)

---

## How It Works & Modes

```mermaid
flowchart LR
    H["Hermes Hooks & 14d History"] --> S["Privacy-Safe Signals (SQLite WAL)"]
    S --> L["Templates & Quarantine Reflector"]
    L --> D["Zero-Conflict Delivery (Prompt / Cooperative Deferral)"]
    S --> M["Measurement & Evolution Index (0-100)"]
    R["Offline Doctor, Drift & Fleet Scan"] --> P["Reversible Proposals & Auto Care"]
    M --> P
```

| Mode | Acts by itself | Waits for your key |
|---|---|---|
| **Assist** *(default)* | Removes exact word-for-word duplicate entries between `MEMORY.md` and `USER.md` (keeps a backup copy first). | Everything else. |
| **Auto** *(opt-in)* | Also retires ineffective/obsolete lessons, shares proven lessons across profiles (as candidates), locks skills rewritten >= 3 times by the curator, moves failed `.install-*` folders to 30-day trash, repairs dead gateway systemd Python paths, runs weekly `hermes pm gc` when unused tools >= 300 MB, and installs itself by catalog name in active profiles that never had it. | Disabling/removing/updating plugins, archiving skills, editing Hermes settings, or OS upgrades. |
| **Manual** | Nothing — measures and proposes only. | Everything. |

Every automatic or approved change is re-verified on disk right before execution and logged in `decisions` with one-command undo (`hermes -p <profile> evolution decisions undo <id>`). Set `fleet_managed: false` in any profile where the lead profile should never act automatically.

---

## Essential Commands & Settings

Run `hermes -p <profile> evolution <command>` (`--lang en|pt` on all commands; `--format md|json` on all except `menu`).

| Command | Purpose |
|---|---|
| *(none)*, `menu` | Interactive 15-screen operator menu (`status` when piped or inside an agent shell). |
| `status` | Attention items, Evolution index (`0–100`) & 7-day drivers, hook latency (`p50`/`p95`), health summary. |
| `fleet [show \| check \| auto \| report \| schedule]` | All profiles in one table, Auto-for-all toggle, 24h fleet activity report, token-free daily cron. |
| `report [--days N]` | N-day digest (default `7`) vs. prior period: failures, skill outcomes, lesson verdicts, review cost. |
| `learn` | Run an immediate learning pass now. |
| `lessons list \| review \| approve \| retire \| add \| export \| import` | Inspect, review, write, or share lessons across profiles. |
| `proposals list \| approve <id> \| reject <id>` | Review open proposals; approving an actionable item runs Hermes' own command and records its undo. |
| `decisions list \| undo <id>` | Audit trail of operator and automatic actions, with one-step undo. |
| `environment [show \| scan \| catalog]` | Cross-profile plugin/skill audit, AST hook overlap check, `+local` build protection, offline doctor. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Hermes health checks, backup-first repair, tool GC, and gateway systemd interpreter repair. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Run Hermes' `plugins update` across profiles (aligns `--ref` pins to the current profile's commit). |
| `system [check \| plan \| upgrade \| repair \| report]` | Safe root-only Debian/Ubuntu `apt` planning, systemd-isolated upgrade, and `dpkg` recovery. |
| `owner`, `skills`, `experiments`, `usage`, `schedule-digest` | Chat sender ownership, curator skill churn, change verdicts, token/cost estimates, weekly cron. |

Key settings under `plugins.entries.hermes-atlas-evolution.settings` in `config.yaml` (or **Evolution → Settings**):
- `mode` (`assist` | `auto` | `manual`), `lessons` (`auto` | `suggest` | `off`), `language` (`auto` | `en` | `pt`)
- `fleet_managed` (`true`), `overlay_pins` (`["/path/build_overlay.py|docs/rebuild.md"]`)
- `reflector` (`true`), `reflector_daily_limit` (`6`), `autopilot_minutes` (`60`), `runtime_guard` (`true`)
- `owner_sender_ids` (`[]`), `owner_platforms` (`[]`), `tool_hints` (`false`), `agent_tools` (`false`), `slow_turn_seconds` (`60`)

Trust-widening settings (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_*`, `reflector_daily_limit > 6`) are honored **only** from `config.yaml`, never from `<profile>/evolution/settings.json`.

---

## Disclosure (Hermes Catalog Rule 13)

Checked against the `0.14.2` codebase ([full threat model in SECURITY.md](SECURITY.md)):

- **Network:** Zero network sockets or HTTP calls of its own, zero telemetry, and zero self-updating code. Network activity happens only inside external tools when invoked: (1) Hermes' `plugins install` / `plugins update` (`evolution update`, `install.sh`, or Auto catalog install), (2) Hermes' `ctx.llm` for the reflector (`<= 6`/day redacted `<= 300`-char error excerpts, drafts quarantined), and (3) owner-run `care doctor` or root-only `system plan|upgrade|repair` (`apt-get`).
- **Reads outside `<profile>/evolution/`:** Read-only, size-capped, non-blocking reads across profiles of the same Hermes root: `config.yaml` (secrets never logged or stored), `state.db` (`mode=ro`), `logs/agent.log` & `logs/update_receipts/`, `memories/MEMORY.md` & `USER.md`, `skills/`, `cron/jobs.json`, `plugins/` manifests/git metadata and `<= 4 MB` of plugin `.py` parsed via `ast` (never imported), `cache/plugin-catalog.json`, `tools/facts.json`, gateway state/pid/heartbeat, `overlay_pins` scripts (read, never executed), and Linux `/proc`, `systemctl`, `loginctl`, `apt`/`dpkg`, `/etc/os-release`. **Never touches `.env`, `*.env`, or `auth.json`.**
- **Writes outside `<profile>/evolution/`:** Duplicate removal in `memories/MEMORY.md` (with backup in `memory-backups/`); failed `plugins/.install-*` moved to `evolution/trash/`; gateway systemd unit `ExecStart` repair (with `.bak` beside it); owner-requested `hermes config set` and digest/fleet scripts in `<profile>/scripts/`; and, only during root-run `system upgrade|repair`, `/var/lib/hermes-atlas-evolution/system/` (`0700`, latest 5 runs, including a `0600` pre-upgrade tarball of `/etc` containing machine credentials).
- **Commands executed:** Argument-list `hermes -p <profile> …` calls without a shell and with `HERMES_YOLO*` / `HERMES_ACP_AUTO_APPROVE` stripped (`curator lock|unlock`, `plugins install|update|remove|disable|enable`, `pm gc|doctor`, `backup --quick`, `doctor --fix`, `config set`, `cron create|remove`), plus `systemctl` for gateway repair, read-only `git --no-optional-locks` on Hermes' checkout, read-only `apt`/`dpkg` checks, and root-only `apt-get` via `systemd-run`.
- **What the agent sees:** Up to 8 active lessons (`<= 1,200` chars) in the system prompt; up to 5 DM owner lessons (`<= 900` chars) on first message; optional failing-tool hints (`tool_hints`, yielding cooperatively to later error transforms); fixed `runtime_guard` vetoes; and `hermes_atlas_evolution_lessons` when `agent_tools` is enabled.
- **Background work & stored data:** Per long-running process, a 10-minute clock thread and low-CPU-priority learning pass (`autopilot_minutes`, default 60, one pass at a time per process), hourly gateway overlay snapshot, and daily 120s offline `hermes doctor` child (skipped below 600 MB free RAM). Stores only counters, filtered failure signatures, hashed session IDs, lessons, proposals, decisions, redacted reflector excerpts (14d), and 30d trash under `<profile>/evolution/` and `<root>/evolution/` (`0700`/`0600`).

---

## Compatibility & Documentation

- **Hermes Agent:** `>= 0.23.1` (verified through `0.23.6`, multi-profile gateway serving 11+ profiles, `plugins.isolation: host` ready, install scan `safe`).
- **Python & OS:** Python `3.11–3.14`, standard library only. Tested in CI on Linux (`3.11–3.14`), macOS (`3.13`), and Windows (`3.13`).
- **Languages:** Runtime CLI, terminal menu, and dashboard UI in **English** and **Português (Brasil)**; complete documentation and Wiki in **English**, **Español**, and **Português (Brasil)**.

| Language | README | Documentation Hub | Changelog | Wiki |
|---|---|---|---|---|
| **English** | [README.md](README.md) | [docs/en-US/](docs/en-US/README.md) | [CHANGELOG.md](CHANGELOG.md) | [Wiki (EN)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Getting-Started) |
| **Português (Brasil)** | [README.pt-BR.md](README.pt-BR.md) | [docs/pt-BR/](docs/pt-BR/README.md) | [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md) | [Wiki (PT-BR)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos) |
| **Español** | [README.es.md](README.es.md) | [docs/es/](docs/es/README.md) | [CHANGELOG.es.md](CHANGELOG.es.md) | [Wiki (ES)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos) |

## Contributing, Security & License

- **Contributing:** See [CONTRIBUTING.md](CONTRIBUTING.md). The 850+ unit test suite lives on the `tests` branch, and screenshots live on the `assets` branch so profile clones stay fast and lightweight.
- **Security:** Report vulnerabilities privately via [SECURITY.md](SECURITY.md).
- **License & Author:** [MIT](LICENSE) · Created by **Sérgio Sant'Ana Júnior** ([LinkedIn](https://www.linkedin.com/in/sergiosantanacloud/)).
