# Documentación de Atlas Evolution

[English](../en-US/README.md) · [Português (Brasil)](../pt-BR/README.md) · **Español** · [README del Proyecto](../../README.es.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos)

Documentación moderna, concisa y práctica de **Atlas Evolution `0.14.3`** (`hermes-atlas-evolution`) — automejora causal, observabilidad sub-milisegundo de toda la flota multiperfil, coexistencia cero-conflicto, detección de deriva post-actualización y mantenimiento reversible para **Hermes Agent (`0.23.1` – `1.0.0+`)**.

![Vista general del panel en v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-overview-en.png)

## Empieza Aquí

| Guía | Cuándo leerla |
|---|---|
| [Primeros Pasos](getting-started.md) | Instalar en un perfil o en toda la flota, ejecutar la primera pasada, registrar tus chats y activar el Modo Auto. |
| [Actualización y Migración](upgrading.md) | Actualizar todos los perfiles (`evolution update`, `install.sh`, commits fijados `--ref`, builds `+local`) y revisar los cambios de `0.14.3`. |
| [Solución de Problemas](troubleshooting.md) | Guía rápida síntoma → causa → comando para reinicios del gateway, commits fijados, paneles de solo lectura y la Protección en tiempo real. |

## Arquitectura y Referencia

| Guía | Qué cubre |
|---|---|
| [Ciclo de Evolución y Referencia](evolution-loop.md) | Recuperaciones causales, 14 plantillas integradas, reflector en cuarentena, orden determinista para caché de prompt, evaluación estadística y provisional (`%/llamada` vs `/día`), Índice de Evolución en 5 partes (`0–100`), modos, comandos y ajustes. |
| [Flota, Salud y Servidor](maintenance.md) | Vista unificada de flota, memoria del gateway vs. presupuesto de caché, deriva post-actualización (`overlay_pins`, stashes, procedencia `.git`), drenaje cortés (`polite drain`), `hermes doctor` 1.0 offline diario, reparación del gateway compatible con OverlayFS y `apt` en Debian/Ubuntu. |
| [Integración con Hermes y Cero-Conflicto](hermes-integration.md) | Hooks registrados, lotes WAL optimistas de `8 ms`, precarga AST en segundo plano, linaje multiplex (`profile_routes` y `auto_resume`), analizador AST de 51 hooks, panel web y Protección en tiempo real reforzada. |

## Gobernanza e Historial

- [CHANGELOG.es.md](../../CHANGELOG.es.md) · [SECURITY.md](../../SECURITY.md) · [CONTRIBUTING.md](../../CONTRIBUTING.md)
