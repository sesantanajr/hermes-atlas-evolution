# Updating & Migration

**English** · [Português (Brasil)](../pt-BR/upgrading.md) · [Español](../es/upgrading.md) · [Docs Home](README.md)

Atlas Evolution never updates itself and makes zero network calls of its own — updates always run through Hermes' own `plugins update` and `plugins install`.

## 1. Update Every Profile

```bash
# Inspect installed version, commit SHA, and --ref pin across all profiles
hermes -p default evolution update --list

# Update every installed profile (runs Hermes' own command in each profile, this one first)
hermes -p default evolution update --all

# Or from a git clone without loading the plugin
sh install.sh --all --yes --restart

# Reload long-running services once after updating files on disk
hermes gateway restart
```

| Profile State | What `evolution update` does |
|---|---|
| Installed from Hermes catalog | Runs `hermes -p <profile> plugins update hermes-atlas-evolution` (moves to catalog's reviewed pin). |
| Installed from GitHub | Runs `hermes -p <profile> plugins update hermes-atlas-evolution` (fast-forwards git branch). |
| Pinned with `--ref <sha>` | Aligns to the exact commit SHA of the profile you run `evolution update` from (`plugins install <url> --force --ref <sha>`) when both come from this repository; recognized as current without re-installing once aligned. |
| Missing (with `--install-missing`) | Installs the exact source/commit running in the current profile. |
| Symlinked checkout or third-party fork | Left untouched. |

Unattended updates are handled natively by Hermes when you opt in via `hermes -p <profile> config set plugins.auto_apply true` or click **Update all** in Hermes Desktop / Dashboard.

---

## Updating to `0.14.3`

Update all profiles and restart `hermes-gateway` (and `hermes-dashboard` if run separately) once. **Zero manual database or config migration is required** — additive SQLite tables (`recovery_daily`) and columns are created automatically on load.

- **Clean zero-conflict environment & Hermes 1.0 doctor:** Run `hermes -p default evolution learn` and `hermes -p default evolution environment scan`. Any older false-positive `plugin_transform_overlap` proposals (e.g., `BoolOp` guards on `atlas-token-cache`), tool-key bleeding on `custom_providers`, or stale secondary-profile `os_reboot_required` flags clear automatically.
- **Sub-millisecond hot path & prompt-cache protection:** `8 ms` optimistic savepoint-free observer batching, off-thread AST transform prewarming, single-connection `mode=ro` `status`/`/snapshot` reads, and deterministic `lesson.id` playbook ordering take effect immediately upon gateway restart.
- **Causal recoveries & live provisional lesson rates:** Active lessons immediately display explicit `%/call` or `/day` measurement units and live `measuring (...)` progress in **Evolution → Lessons**, alongside the new **5-part Evolution Index breakdown** on **Overview**.

## Earlier Releases (`0.11.0` – `0.14.2`)

- **`0.14.2`:** Cooperative `transform_tool_result` runtime yield, outcome-aware (`ok` vs `error`) AST analysis, `+local` patched build protection, `drift_plugin_provenance`, staggered weekly crons, and trilingual docs/Wiki.
- **`0.14.0`:** Unified `hermes evolution fleet`, `fleet auto on|off`, `fleet schedule`, gateway memory budget checks, `agent.log` warning explanations, and `overlay_pins`.
- **`0.13.0`:** Default `mode` changed from `auto` to `assist` (explicit `mode: auto` settings are kept); removed all self-network lookups; stripped `HERMES_YOLO*` from child processes.
- **`0.12.0`:** Added `lesson_measure` (measuring lessons from first exposure), `fleet_managed`, global `gateway-repair.json`, and Hermes `0.23.2+` launcher recognition.
- **`0.11.0`:** Removed deprecated `0.3` `ops` / `tick` / `0.1` note subcommands. Full history: [CHANGELOG.md](../../CHANGELOG.md).
