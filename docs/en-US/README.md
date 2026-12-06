# Atlas Evolution Documentation

**English** · [Português (Brasil)](../pt-BR/README.md) · [Español](../es/README.md) · [Project README](../../README.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki)

Lean, practical documentation for **Atlas Evolution `0.14.2`** (`hermes-atlas-evolution`) — zero-conflict self-improvement, multi-profile fleet observability, post-update drift detection, and reversible care for Hermes Agent.

![Dashboard Overview in v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-overview-en.png)

## Start Here

| Guide | When to read it |
|---|---|
| [Getting Started](getting-started.md) | Install in one profile or across a whole fleet, run the first pass, set up chat ownership, and enable Auto mode. |
| [Updating & Migration](upgrading.md) | Roll out updates across profiles (`evolution update`, `install.sh`, `--ref` pins, `+local` patched builds) and review `0.14.2` changes. |
| [Troubleshooting](troubleshooting.md) | Fast symptom → cause → command lookup for gateway restarts, pinned commits, read-only panels, and runtime guard vetoes. |

## Architecture & Reference

| Guide | What it covers |
|---|---|
| [The Evolution Loop & Index](evolution-loop.md) | Signals, 14 built-in templates, quarantine reflector, statistical measurement, fair `0.14.2` Evolution Index (`0–100`), modes, every CLI command, and every setting. |
| [Fleet, Health & Server Care](maintenance.md) | Fleet overview, gateway memory vs. cache budget, post-update drift (`overlay_pins`, stashes, provenance), daily offline `hermes doctor`, gateway systemd repair, and Debian/Ubuntu `apt` updates. |
| [Hermes Integration & Zero-Conflict Design](hermes-integration.md) | Registered hooks, SQLite caller budgets (`35 ms` / `250 ms ro`), cooperative `transform_tool_result` deferral, outcome-aware AST scanner, dashboard security model, and runtime guard. |

## Governance & History

- [CHANGELOG.md](../../CHANGELOG.md) · [SECURITY.md](../../SECURITY.md) · [CONTRIBUTING.md](../../CONTRIBUTING.md)
