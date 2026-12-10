# The Evolution Loop & Reference

**English** · [Português (Brasil)](../pt-BR/evolution-loop.md) · [Español](../es/evolution-loop.md) · [Docs Home](README.md)

How Atlas Evolution observes Hermes (`0.23.1` – `1.0.0+`), tracks causal recoveries, turns recurring failures into prompt-cache-safe measured lessons, computes the 5-part `0–100` **Evolution Index**, and exposes every CLI command and setting.

## 1. End-to-End Causal Architecture

```mermaid
flowchart LR
    A["Hermes Hooks + 14d Backfill"] --> B["Clean Signatures & Intra-Turn Recoveries"]
    B --> C["14 Concise Templates"]
    B -.-> D["Reflector (<= 6/day, Causal Priority)"]
    C --> E["Deterministic Playbook (Sorted by ID)"]
    D -.->|"Quarantine"| E
    E --> F["Cache-Safe Prompt & Cooperative Hints"]
    B --> G["Poisson / Provisional Eval & 5-Part Index"]
    H["Offline Doctor 1.0, Drift & 51-Hook AST Scan"] --> I["Proposals & Reversible Auto Actions"]
    G --> I
```

1. **Clean, causal signals (`signals.py`, `experience.py`):**
   - Failed tool calls reduce in memory to `(tool, failure_class, short_filtered_hint)` across 22 failure classes. Conversation text, prompts, and raw arguments are never stored.
   - Benign `grep`/`egrep`/`fgrep`/`rg`/`diff`/`cmp` exit code `1` ("no matches" / "files differ") is filtered out (exit `>= 2` still counts), `command_failed` hints carry the peeled CLI program (`git_exit_128`, `rg_exit_2`), and `manage_connections` is excluded from tool latency bottlenecks.
   - **Intra-turn causal recovery (`recovery_daily`):** When a failing tool call is followed in the same turn by a succeeding call to that tool, `TurnTracker` records `(signature, tool, succeeding_program)` so the reflector prioritizes failures the agent already discovered how to fix.
2. **Lesson derivation & prompt-cache stability (`lessons.py`):**
   - When a signature repeats `>= 3` times across `>= 2` sessions or days (`MIN_OCCURRENCES = 3`), a built-in template renders a concise (`<= 240` char) 1-sentence lesson (`active` in `lessons: auto` once the owner's turns hit the failure twice; `candidate` in `suggest`). Installed command rewriters (`atlas-rtk`, `rtk-rewrite`) suppress false `missing_dependency` lessons on their binaries, and `approval_refused` never becomes a lesson.
   - **Prompt-cache-safe ordering:** After selecting top-K lessons by evidence, both the system prompt playbook and DM owner lessons sort deterministically by `lesson.id` so `prompt_caching.cache_ttl: auto` prefixes never thrash when failure counts tie.
3. **Reflector (`reflector.py`):** For untemplated owner failures (prioritizing causally recovered ones), Hermes' `evolution_reflector` auxiliary task drafts a JSON-validated lesson from one redacted `<= 300`-char excerpt (`<= 6`/day default, `<= 3`/pass). Reflector and agent drafts **always stay in quarantine** until you approve them.
4. **Statistical & provisional measurement (`lessons.py`):** Measured from the exact timestamp the agent first reads the lesson (`lesson_measure.first_shown`), explicitly tracking `basis` (`failures_per_call` vs `failures_per_day`):
   - **Effective (`helps`):** Baseline predicts `>= 3.0` post-exposure failures and observed failures drop with one-sided Poisson `p < 0.10`.
   - **Live provisional measurement (`0.14.3`):** `evaluate()` persists `rate_before`, `rate_after`, and `basis` even while `verdict` is `None`. Active lessons read for `>= 3` days that cut failure rate by `>= 50%` display live `measuring (...)` progress and contribute `0.5` weight to the Evolution Index (capped at `85` until at least one lesson is formally `effective`).
   - **Ineffective (`retired` in `auto`):** Observed failure rate stays at or above `90%` of a positive baseline across `>= 3` failures, or the tool goes unused for 30 days.
5. **Memory contradictions, skill stratification & confounding (`memory_care.py`, `skill_health.py`, `experiments.py`):**
   - `memory_care.review` flags single-value numeric contradictions (`conflict`, advisory only, `0` automatic token savings) and checks Hermes 1.0's `_scan_memory_content` threat scanner before restoring backups (`unsafe_content`).
   - `skill_outcomes` compares loaded skills against tool-using turns (`with_tools`) so conversational turns never penalize operational skills.
   - `experiments` marks bursts of `>= 5` concurrent changes as `confounded`, downgrading `config_review` proposals to `low` risk.

![Lessons tab in v0.14.3 with crisp tool badges and basis-aware per-call measured effects](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-lessons-en.png)

## 2. The Evolution Index (`0–100`)

Computed per profile and day (`evolution_index.py`) once at least 2 components have enough 7-day sample, and rendered as a 5-part visual breakdown on **Overview**:

| Component | Default Weight | What it measures | Minimum 7d sample |
|---|---:|---|---|
| `tools` | `30%` | Share of non-failing tool calls (`tool_daily`). | `40` tool calls |
| `turns` | `25%` | Completed, non-slow interactive turns (`turn_daily`). | `20` turns |
| `you` | `20%` | How rarely the owner had to correct or re-ask (`feedback_daily`). | `20` interactive turns |
| `lessons` | `10%` | Proven effective (`1.0`) + provisional 3-day `>= 50%` cuts (`0.5`). | `1.0` combined weight |
| `health` | `15%` | Gateway state, SQLite WAL integrity, disk/memory/swap, OS health. | Active health reading |

When the score moves, `insights.py` attributes the exact component delta, flags same-day failure spikes, and ranks up to **3 highest-impact next steps**.

## 3. Modes & Automatic Actions

| Action | Manual | Assist *(default)* | Auto *(opt-in)* | Undo |
|---|---|---|---|---|
| Measure, score, scan drift & propose | Yes | Yes | Yes | — |
| Remove exact duplicate line in `MEMORY.md` & `USER.md` | Proposal | **Automatic** | **Automatic** | Restores threat-checked backup from `memory-backups/` |
| Flag single-value numeric memory contradictions (`conflict`) | Advisory | Advisory | Advisory *(never auto-dropped)* | Manual edit in screen 8 or `MEMORY.md` |
| Retire ineffective / unused derived lessons | Proposal | Proposal | **Automatic** | `evolution lessons approve <id>` |
| Offer proven lessons to sibling profiles | Manual export | Manual export | **Automatic** *(arrives waiting)* | `evolution lessons retire <id>` |
| Lock skill rewritten `>= 3` times in 7d by curator | Proposal | Proposal | **Automatic** *(<= 3/pass)* | `hermes -p <profile> curator unlock <skill>` |
| Move failed `plugins/.install-*` folder to 30d trash | Proposal | Proposal | **Automatic** | `evolution decisions undo <id>` |
| Repair dead user gateway systemd Python path | `care fix-gateway` | `care fix-gateway` | **Automatic** *(<= 1/day, when dead)* | `evolution care undo-gateway` |
| Install plugin by catalog name in active profile | `update --install-missing` | Proposal | **Automatic** *(catalog lead only)* | `evolution decisions undo <id>` |
| Free unused tool versions (`hermes pm gc`, `>= 300 MB`) | `care gc` | Proposal | **Automatic** *(<= 1/week, when unused)* | Re-downloaded by Hermes on demand |
| Disable/remove/update plugins, archive skills, OS `apt` | **Owner only** | **Owner only** | **Owner only** | Printed per proposal |

![Proposals tab in v0.14.3 with instant filter bar, risk badges, and Apply all](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-proposals-en.png)

## 4. Complete CLI Reference

Syntax: `hermes -p <profile> evolution <command> [--lang en|pt] [--format md|json]`

| Command | Options & behavior |
|---|---|
| *(none)*, `menu` | Interactive 15-screen operator menu (`status` when non-interactive or inside an agent shell). |
| `status [--no-learn]` | Needs attention, 5-part Evolution Index & drivers, hook `p50`/`p95` cost, health, all profiles. |
| `report [--days N]` | Digest over `1–90` days (default `7`) compared against the preceding `N` days. |
| `learn [--notify-only]` | Run an immediate learning pass (`120 s` backfill budget). |
| `lessons list [--status S]` | List lessons (`active`, `candidate`, `quarantined`, `retired`) with `basis` (`failures_per_call` / `failures_per_day`). |
| `lessons review` | Step through waiting lessons interactively in your terminal (`[a]pprove`, `[r]eject`, `[p]ass`, `[q]uit`). |
| `lessons approve <id> \| retire <id>` | Activate a waiting lesson or retire an active one (operator terminal only). |
| `lessons add "<text>" [--tool T] [--activate]` | Add your own `12–240` char lesson (`quarantined` unless `--activate`). |
| `lessons export --out F` / `import --from P\|F [--dry-run] [--activate]` | Export proven lessons or import from another profile/file. |
| `proposals list [--status S]` | List proposals (`open`, `approved`, `rejected`, `done`), highest risk first. |
| `proposals approve <id> \| reject <id> [--note N]` | Execute reversible Hermes command (or display manual command) / dismiss for 30 days. |
| `decisions list \| undo <id>` | Show audit history of operator and Auto actions, or undo action `<id>`. |
| `fleet [show \| check]` | All profiles, gateway memory vs. cache budget, post-update drift, Hermes warnings (`check` refreshes now). |
| `fleet auto [status \| on \| off] [--profiles a,b] [--owner suggested]` | Enable Auto across profiles via `hermes config set`, saving prior settings for `off`. |
| `fleet report [--hours N]` / `fleet schedule [--hour H] [--deliver C]` | 24h cross-profile summary and daily `--no-agent` Hermes cron job. |
| `environment [show \| scan \| catalog]` | Cross-profile plugin/skill scan, 51-hook outcome-aware AST overlap detection, catalog status. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Health checks, backup-first `doctor --fix`, safe `pm gc`, gateway unit repair & undo. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Run Hermes' `plugins update` per profile; align `--ref` pins to current profile's commit. |
| `system [check \| plan \| upgrade \| repair \| report] [--full] [--exclude pkg]` | Debian/Ubuntu `apt` health, simulation, systemd-isolated root upgrade, and `dpkg` repair. |
| `owner [list \| add <id> \| remove <id> \| add-platform <p> \| remove-platform <p>]` | Inspect chat sender IDs and print `hermes config set` commands. |
| `skills` · `experiments` · `usage` · `schedule-digest [--deliver C]` | Curator rewrite churn, 7d before/after change verdicts (`confounded` tagged), token/cost breakdown, staggered Monday cron. |

## 5. Settings Reference

Configured in `config.yaml` under `plugins.entries.hermes-atlas-evolution.settings` or in **Evolution → Settings**:

![Settings tab in v0.14.3 showing Mode, fleet_managed, and overlay_pins](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-settings-en.png)

| Key | Type & Default | Trust Rule & Effect |
|---|---|---|
| `mode` | `"assist"` (`auto`, `assist`, `manual`) | Only `manual` honored from `settings.json`; `assist`/`auto` require `config.yaml`. |
| `lessons` | `"auto"` (`auto`, `suggest`, `off`) | `auto` activates built-in templates after 2 owner hits; `suggest` queues all; `off` only measures. |
| `language` | `"auto"` (`auto`, `en`, `pt`) | Follows profile `HERMES_LANGUAGE` / `display.language` / locale when `auto`. |
| `fleet_managed` | `true` (`bool`) | When `false`, lead profile never installs or trashes leftovers here (`settings.json` can only turn off). |
| `overlay_pins` | `[]` (`list[str]`, max `8`) | `config.yaml` only. `"<builder.py>\|<guide.md>"` watched for SHA-256 drift after Hermes updates. |
| `owner_sender_ids` | `[]` (`list[str]`) | `config.yaml` only. Sender IDs treated as you in messaging channels. |
| `owner_platforms` | `[]` (`list[str]`) | `config.yaml` only. Private platforms where every chat is yours (e.g., private `telegram`). |
| `reflector` | `true` (`bool`) | Enables LLM drafting via `ctx.llm` (`evolution_reflector`). Turning on applies on restart. |
| `reflector_daily_limit` | `6` (`1–50`) | Above `6` honored from `config.yaml` only. |
| `autopilot_minutes` | `60` (`0` or `15–1440`) | Background pass interval (`0` = manual `evolution learn` only). |
| `runtime_guard` | `true` (`bool`) | `config.yaml` only to disable. Vetoes destructive gateway/Hermes/plugin shell commands. |
| `tool_hints` | `false` (`bool`) | `config.yaml` only to enable. Appends lesson hint on failing tool calls (with cooperative deferral). |
| `agent_tools` | `false` (`bool`) | `config.yaml` only to enable. Registers `hermes_atlas_evolution_lessons` for the agent. |
| `feedback_signals` | `true` (`bool`) | Counts corrections, repeated questions, and thanks as numbers only. |
| `slow_turn_seconds` | `60` (`5–3600`) | Threshold in seconds for counting a turn as slow. |
