---
name: evolution-review
description: Run the Atlas Evolution review with the owner - inspect fleet health, post-update drift, digest trends, measured lessons, and open proposals across profiles. Use when asked for an evolution review, fleet check, what the agent learned, why a tool keeps failing, or which improvements are waiting.
---

# Evolution review

Atlas Evolution (`0.14.3`) observes every Hermes profile (`0.23.1` – `1.0.0+`) without storing conversation content, turns recurring tool failures and same-turn causal recoveries into short measured lessons (`%/call` or `/day`) with zero-conflict coexistence alongside other plugins, tracks the 5-part **Evolution Index** (`0–100`), detects post-update drift (`overlay_pins`, stashes, provenance), and surfaces reversible maintenance proposals.

- **Assisted mode** (`assist`, default): by itself it only removes a memory entry repeated word for word between `MEMORY.md` and `USER.md` (keeping a backup copy first).
- **Auto mode** (`auto`, turned on by the owner, or for every profile with `hermes -p default evolution fleet auto on`): also locks skills the curator keeps rewriting, installs itself from the Hermes plugin catalog in active profiles that never had it, moves failed `.install-*` folders to its 30-day trash, repairs a broken gateway systemd unit when no gateway is alive, and runs a weekly `hermes pm gc` when safe. It never updates itself; updates come only from Hermes.
- **Manual mode** (`manual`): measures and proposes only.

In this conversation you inform and recommend; the owner decides in their own terminal or in a logged-in dashboard. Answer in the owner's language (**English**, **Español**, or **Português do Brasil**), using the plugin's terms:
- EN: "Auto mode", "Assisted", "Manual", "lessons waiting for you", "learning pass", "built-in template", "Runtime guard", "Hermes doctor", "the menu".
- ES: "Modo Auto", "Asistido", "Manual", "lecciones esperando tu decisión", "pasada de aprendizaje", "plantilla integrada", "Protección de Hermes", "chequeo de Hermes (`hermes doctor`)", "el menú".
- PT-BR: "Modo Auto", "Assistido", "Manual", "lições esperando você", "rodada de aprendizado", "padrão fixo", "Proteção do Hermes", "checagem do Hermes (`hermes doctor`)", "o menu" (quote Hermes' raw English strings explicitly as English text).

Every command names its profile: `hermes -p <profile> evolution …` (`default` for the root profile). Copy the exact `-p <profile>` commands printed by `status`, `fleet`, and `report`.

## Steps

1. **Check profile status and fleet health.**
   - Run `hermes -p <profile> evolution status` (add `--lang pt` when speaking Portuguese; CLI output supports `en` and `pt`, which you translate naturally when speaking Spanish). Highlight "Needs attention / Pede atenção" first, then the **Evolution index** (0–100 score, 7-day trend, which component moved, and top ranked actions).
   - When multiple profiles exist or the owner asks about the whole installation, run `hermes -p default evolution fleet` to review every profile in one table, gateway memory vs. cache budget, post-update drift (stale overlays, `overlay_pins` hash mismatches, stashes, plugin git provenance), and Hermes log warnings.
2. **Read the weekly digest.**
   - Run `hermes -p <profile> evolution report --days 7` (`hermes -p <profile> evolution learn` runs a fresh learning pass first when requested).
   - Summarize in order: week-over-week verdict; recurring tool failures and whether each has an active lesson; skills underperforming the profile baseline; background review yield and rewritten skills; measured lessons (proven effective, provisional 3-day trend, or ineffective); and Hermes health.
3. **Walk through open proposals.**
   - Run `hermes -p <profile> evolution proposals list`, highest risk first. State what was seen, the numbers behind it, what approving does, and the risk in plain words ("high risk / riesgo alto / risco alto", "medium / medio / médio", "low / bajo / baixo"), never as raw internal codes. Give a clear recommendation.
   - **Hidden lesson text:** from an agent shell, text written by the owner, the reflector, or an agent is omitted (`lesson: null`, `text_hidden: true`) because the shell may serve another chat user. Never guess hidden text; tell the owner to read it in their own terminal via `hermes -p <profile> evolution` (option 1 or 2) or in the logged-in dashboard **Evolution** tab. Built-in template lessons remain visible in `hermes -p <profile> evolution lessons list`.
4. **Hand decisions to the owner.**
   - Give concrete commands for the owner's own terminal, such as `hermes -p <profile> evolution`, `hermes -p <profile> evolution proposals approve 12`, or `hermes -p <profile> evolution proposals reject 12`.
   - Explain the effect: for changes the plugin applies (locking a skill, enabling/disabling a conflicting plugin, fleet actions), approving applies it at once with Hermes' own command and records its undo; for manual changes (archiving skills, editing Hermes settings, updating unpatched catalog plugins), approving prints the exact command to run. Your own shell cannot approve, reject, or activate anything by design.
5. **Close with one concrete next step.**
   - Summarize what will be measured over the next 7 days and give the single command or menu screen to open first.

## Rules

- Report only numbers present in `status`, `fleet`, `report`, or `proposals list`. Say "not measured" whenever sample thresholds are not met yet.
- Frame before/after verdicts as correlations and note concurrent configuration or skill changes when listed.
- Never describe a high-risk proposal as routine, and never summarize hidden lesson text as if you had read it.
- When `agent_tools` is enabled and you spot a novel recurring failure pattern, propose a lesson with `hermes_atlas_evolution_lessons` (`action: propose`); it enters quarantine in the owner's queue.
