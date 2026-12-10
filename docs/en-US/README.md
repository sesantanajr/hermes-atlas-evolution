# Atlas Evolution Documentation

**English** · [Português (Brasil)](../pt-BR/README.md) · [Español](../es/README.md) · [Project README](../../README.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki)

Lean, practical documentation for **Atlas Evolution `0.14.3`** (`hermes-atlas-evolution`) — causal self-improvement, sub-millisecond multi-profile fleet observability, zero-conflict plugin coexistence, post-update drift care, and reversible maintenance for **Hermes Agent (`0.23.1` – `1.0.0+`)**.

![Dashboard Overview in v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-overview-en.png)

## Start Here

| Guide | When to read it |
|---|---|
| [Getting Started](getting-started.md) | Install in one profile or across a whole fleet, run the first pass, set up chat ownership, and enable Auto mode. |
| [Updating & Migration](upgrading.md) | Roll out updates across profiles (`evolution update`, `install.sh`, `--ref` pins, `+local` patched builds) and review `0.14.3` upgrades. |
| [Troubleshooting](troubleshooting.md) | Fast symptom → cause → command lookup for gateway restarts, pinned commits, read-only panels, and runtime guard vetoes. |

## Architecture & Reference

| Guide | What it covers |
|---|---|
| [The Evolution Loop & Index](evolution-loop.md) | Causal recovery signals, 14 built-in templates, quarantine reflector, prompt-cache-safe ordering, statistical & provisional evaluation (`%/call` vs `/day`), 5-part Evolution Index (`0–100`), modes, every CLI command, and every setting. |
| [Fleet, Health & Server Care](maintenance.md) | Fleet overview, gateway memory vs. cache budget, post-update drift (`overlay_pins`, stashes, provenance), polite-drain deferral, daily offline `hermes doctor` 1.0, OverlayFS-safe gateway repair, and Debian/Ubuntu `apt` updates. |
| [Hermes Integration & Zero-Conflict Design](hermes-integration.md) | Registered hooks, `8 ms` optimistic WAL batching, off-thread AST prewarm, multiplex lineage (`profile_routes` & `auto_resume`), 51-hook AST scanner, dashboard security model, and hardened runtime guard. |

## Governance & History

- [CHANGELOG.md](../../CHANGELOG.md) · [SECURITY.md](../../SECURITY.md) · [CONTRIBUTING.md](../../CONTRIBUTING.md)
