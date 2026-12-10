# Troubleshooting

**English** · [Português (Brasil)](../pt-BR/troubleshooting.md) · [Español](../es/troubleshooting.md) · [Docs Home](README.md)

Start with `hermes -p <profile> evolution status` or `hermes -p default evolution fleet` — both list active issues first alongside the exact command to fix them.

## Gateway & Updates

### Gateway fails after a Hermes update (`status=203/EXEC` or `gateway_program_deleted`)
- **Cause:** Hermes replaced its bundled Python interpreter while `hermes-gateway.service` still points `ExecStart` at the deleted path.
- **Fix:**
  ```bash
  hermes -p default evolution care fix-gateway
  # Undo if ever needed:
  hermes -p default evolution care undo-gateway
  ```
  *(Refuses safely if a gateway for this `HERMES_HOME` is currently running; stop it first or run after it exits.)*

### `hermes plugins update` says `Plugin 'hermes-atlas-evolution' is pinned to <sha>`
- **Cause:** That profile was installed with `--ref <40-hex-sha>`, which Hermes locks across normal `plugins update` runs.
- **Fix:** Update your unpinned lead profile (`default`) first, then align pinned profiles to `default`'s commit:
  ```bash
  hermes -p default plugins update hermes-atlas-evolution
  hermes -p default evolution update --all --yes
  ```

### `status` or `fleet` warns that a running gateway runs older plugin code
- **Cause:** CLI `plugins update` updates files on disk without reloading an already-running gateway process.
- **Fix:** Run `hermes gateway restart` once when idle (and restart `hermes-dashboard` if you run the web dashboard as a separate service).

### `fleet` reports `Plugin provenance drift` (`drift_plugin_provenance`)
- **Cause:** A plugin's directory under `<profile>/plugins/<name>` lost its `.git` folder, so `hermes plugins update` skips it.
- **Fix:** Inspect `hermes -p <profile> plugins list` and reinstall that plugin from its intended source when you want updates again.

---

## Dashboard, Permissions & Guard

### Dashboard shows `Read-only` or `(text hidden: read it in your terminal)`
- **Cause:** The dashboard has no login configured (or was opened via `HERMES_DASHBOARD_SESSION_TOKEN`). Because any local process — including the agent's terminal — can read an unauthenticated local dashboard, operator/reflector lesson text and write actions stay locked.
- **Fix:** Enable dashboard authentication (`hermes dashboard` / `dashboard.public_url`) or decide in your own terminal via `hermes -p <profile> evolution`.

### Command refuses to run in "an agent's terminal" (or runtime guard vetoes `hermes evolution`)
- **Cause:** Operator decisions (`approve`, `retire`, `apply`, `undo`, `fleet auto`, `owner`, `update`, `care fix`, `system`) verify `HERMES_SESSION_ID`, `ATLAS_EVOLUTION_AGENT`, `/proc` ancestry, and gateway cgroups — and in `0.14.3` the runtime guard also blocks mutating `hermes evolution` subcommands directly at `pre_tool_call` (while allowing read-only `status`, `report`, and `lessons list`).
- **Fix:** Run mutating commands directly in your own SSH / local terminal session.

### Memory restore says `Blocked by Hermes' memory threat scanner` (`unsafe_content`)
- **Cause:** In `0.14.3`, `memory_care.restore` passes restored entries through Hermes 1.0's `_scan_memory_content` guard so prompt-injection or credential-exfiltration payloads in old backups are never written back into `MEMORY.md`.
- **Fix:** Inspect the backup file in `<profile>/evolution/memory-backups/` manually and add only clean factual text.

### Setting changed in `settings.json` was ignored
- **Cause:** Trust-widening keys (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_sender_ids`, `owner_platforms`, `reflector_daily_limit > 6`, `overlay_pins`) are read **only** from Hermes' `config.yaml`, because agent file tools can write `<profile>/evolution/settings.json`.
- **Fix:** Set them with `hermes -p <profile> config set plugins.entries.hermes-atlas-evolution.settings.<key> <value>`, then run `hermes gateway restart` for hook-registration keys (`runtime_guard`, `tool_hints`, enabling `agent_tools` or `reflector`).

### `fleet` or `status` shows `config unread` (`config.yaml` was not read)
- **Cause:** `0.14.3` includes a pure-stdlib YAML fallback (`yaml_lite.py`) when `PyYAML` is absent, so `config unread` indicates invalid YAML syntax or file permissions on `config.yaml`. The plugin safely falls back to `Manual` mode.
- **Fix:** Validate `config.yaml` with `hermes -p <profile> doctor` or `hermes -p <profile> config check`.

---

## Scores & Removal

### Evolution Index shows `not yet` / `needs a few days of use`
- **Cause:** At least 2 subscores must meet their 7-day minimum sample (e.g., `>= 40` tool calls and `>= 20` turns).
- **Fix:** Normal usage populates it automatically; inspect raw sample counts via `hermes -p <profile> evolution status --format json`.

### Uninstall cleanly
```bash
hermes -p <profile> plugins remove hermes-atlas-evolution
hermes gateway restart
```
Data in `<profile>/evolution/` is preserved until you remove that folder manually; Auto mode remembers removed profiles and will never re-install there by itself.

Still stuck? Open an [issue](https://github.com/sesantanajr/hermes-atlas-evolution/issues) attaching `hermes -p <profile> evolution status --format json` (contains zero conversation text).
