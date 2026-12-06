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
| Pinned with `--ref <sha>` | Aligns to the exact commit SHA of the profile you run `evolution update` from (`plugins install <url> --force --ref <sha>`) when both come from this repository; recognized as current without re-installing once aligned (`0.14.2`). |
| Missing (with `--install-missing`) | Installs the exact source/commit running in the current profile. |
| Symlinked checkout or third-party fork | Left untouched. |

Unattended updates are handled natively by Hermes when you opt in via `hermes -p <profile> config set plugins.auto_apply true` or click **Update all** in Hermes Desktop / Dashboard.

---

## Updating to `0.14.2`

Update all profiles and restart `hermes-gateway` and `hermes-dashboard` once. **Zero manual migration required.**

- **Zero-conflict runtime & clean scan:** Run `hermes -p default evolution environment scan` (or wait for the next hourly pass) — obsolete false-positive proposals (`plugin_hints_overlap` against success-only plugins, false `plugin_transform_overlap` on regex-vetoed caches, pinned self-drift loops, and catalog overwrites of `+local` patched plugins) close automatically.
- **Sub-millisecond hook & prompt budgets:** `35 ms` observer timeouts, `250 ms` `mode=ro` prompt reads, and warm-gateway `p50`/`p95` isolation take effect as soon as the gateway restarts.
- **Dashboard upgrades:** Refresh your browser to get instant filter bars in **Lessons** and **Proposals**, plus the new `overlay_pins` editor in **Settings**.

## Earlier Releases (`0.11.0` – `0.14.0`)

- **`0.14.0`:** Added `hermes evolution fleet`, `fleet auto on|off`, `fleet schedule`, gateway memory budget checks, `agent.log` warning explanations, `overlay_pins`, and custom gateway launcher recognition.
- **`0.13.0`:** Default `mode` changed from `auto` to `assist` (explicit `mode: auto` settings are kept); removed all self-network lookups; stripped `HERMES_YOLO*` from child processes.
- **`0.12.0`:** Added `lesson_measure` (measuring lessons from first exposure), `fleet_managed`, global `gateway-repair.json`, and Hermes `0.23.2+` launcher recognition.
- **`0.11.0`:** Removed deprecated `0.3` `ops` / `tick` / `0.1` note subcommands (legacy `0.1` notes remain safely exportable via `status` instructions). Full history: [CHANGELOG.md](../../CHANGELOG.md).
