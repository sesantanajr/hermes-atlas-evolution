# Fleet, Health & Server Care

**English** · [Português (Brasil)](../pt-BR/maintenance.md) · [Español](../es/maintenance.md) · [Docs Home](README.md)

Everything Atlas Evolution checks across your Hermes installation, gateway memory, post-update state, and Linux host — without calling an agent or spending tokens.

## 1. Fleet Overview, Gateway Memory & Post-Update Drift (`0.14.0–0.14.2`)

Run `hermes -p default evolution fleet` (or `fleet check` to refresh immediately) or open **Evolution → Fleet**:

![Terminal output of hermes evolution fleet in v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-fleet-en.png)

- **Profile matrix:** Version, mode (`Auto` / `Assist` / `Manual` / `config unread` / `off`), last pass age (flags overdue passes), active/waiting lessons, 7d failures, 7d turns (and slow count), and 7d automatic actions.
- **Gateway memory vs. agent cache budget (`gateway_memory.py`):** Compares `/proc/<pid>/status` (`VmRSS`, `RssAnon`), systemd `MemoryHigh` / `MemoryMax` / `MemoryPeak`, and cgroup v2 usage against Hermes' `agent_cache` budget — recommending exact `MemoryHigh` / `MemoryMax` or cache adjustments when memory pressure evicts active conversations.
- **Post-update drift (`drift.py`):**
  - **Stale runtime overlays:** Detects Python modules loaded from outside Hermes' tree (`runtime-overlays.json`) whose upstream Hermes file changed in a newer release.
  - **Builder SHA-256 pins (`overlay_pins`):** Reads (never executes) your overlay builder scripts (`EXPECTED = "<sha256>"`) and alerts immediately when Hermes' updated file no longer matches the pin.
  - **Parked git stashes & disabled plugins:** Surfaces local modifications parked by `hermes update` (`update_receipts/`) and plugins turned off during updates.
  - **Plugin git provenance (`drift_plugin_provenance`, new in `0.14.2`):** Reads `plugin-check` receipts and alerts when an installed plugin directory lost its `.git` origin so `plugins update` would silently skip it.
- **Hermes log signals (`logsignals.py`):** Summarizes `logs/agent.log` warnings as plain-language counts and peak numbers (incomplete pre-update backups, event-loop stalls, browser port refusals, benign `tools.override` capability denials, root startup notices, known `#94736` SQLite close races).

## 2. Hermes Health & Daily Offline Doctor

![Health tab in v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-health-en.png)

| Check | Source | Alerts when |
|---|---|---|
| **Gateway** | `gateway_state.json`, `state/gateway.heartbeat`, `gateway.pid`, `/proc/locks`, systemd | Heartbeat > 3 min stale, process crashed, `ExecStart` Python deleted (`gateway_program_deleted`), or RSS > 2× weekly median (and > 512 MB). |
| **Session DB** | `state.db` (`mode=ro`), `state.db-wal` | Unreadable, weekly `PRAGMA quick_check` fails, or WAL > `64 MB`. |
| **Disk & Growth** | `statvfs`, profile subfolders (`.env` / `auth.json` never touched) | `< 1 GB` free (`< 256 MB` critical), `< 14` days to full, or a folder grew `>= 1 GB` and `>= 50%` in 7d. |
| **RAM, Swap & Load** | `/proc/meminfo`, loadavg | `< 10%` free RAM, `> 80%` swap used, or 15m load `> 2×` CPUs. |
| **Tool Store (`pm gc`)** | `tools/facts.json`, `/proc/*/exe`, systemd units | `>= 300 MB` unused tool versions (blocks GC if any service or running process still executes from a retired folder). |
| **Offline `hermes doctor`** | Isolated `python -I` child once/day per active profile | Skips network/SSH/container checks, enforces `120 s` process-group timeout and `600 MB` free-RAM floor, and turns issues into actionable proposals. |

### Gateway Service Interpreter Repair (`care fix-gateway`)

When a Hermes update replaces its bundled Python and systemd fails with `status=203/EXEC`:

```bash
hermes -p default evolution care fix-gateway   # backs up unit as .atlas-<time>-<rand>.bak, updates Exec*, reloads & starts
hermes -p default evolution care undo-gateway  # restores the previous unit file from <root>/evolution/gateway-repair.json
```

Refuses whenever any gateway of this Hermes home is already alive, starting, or stopping. In `Auto` mode, repairs dead user-scope services automatically at most once per day.

## 3. Safe Linux OS Updates (`system`)

For **Ubuntu and Debian (`apt`)**, run manually as `root` in your own terminal (never run by the agent or by Auto mode):

```bash
hermes -p default evolution system check                   # read-only: pending updates, security count, reboot, locks, holds
hermes -p default evolution system plan                    # apt-get update + dry-run simulation
hermes -p default evolution system upgrade --exclude nginx # systemd-isolated upgrade with /etc backup & post-check
hermes -p default evolution system repair                  # recover interrupted dpkg / apt-mark holds after power loss
hermes -p default evolution system report                  # inspect the latest upgrade report and downgrade commands
```

Safety guarantees:
1. Refuses if another `apt`/`dpkg` lock is active or if the Hermes profile/plugin is writable by a non-root user.
2. Saves package manifests and a root-only (`0700`/`0600`) backup of `/etc` in `/var/lib/hermes-atlas-evolution/system/<run>/` (outside Hermes backups; latest 5 runs kept).
3. Runs inside an independent systemd unit (`hermes-evolution-os-upgrade-<run>`) with `--force-confold` and `NEEDRESTART_MODE=l` so dropped SSH sessions or gateway restarts never corrupt `dpkg`, and verifies all previously running services afterward.
