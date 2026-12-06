# Documentación de Atlas Evolution

[English](../en-US/README.md) · [Português (Brasil)](../pt-BR/README.md) · **Español** · [README del Proyecto](../../README.es.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos)

Documentación concisa, moderna y práctica de **Atlas Evolution `0.14.2`** (`hermes-atlas-evolution`) — automejora sin conflictos, observabilidad multiperfil de la flota, detección de deriva post-actualización y mantenimiento reversible para Hermes Agent.

![Vista general del panel en v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-overview-en.png)

## Empieza Aquí

| Guía | Cuándo leerla |
|---|---|
| [Primeros Pasos](getting-started.md) | Instalar en un perfil o en toda la flota, ejecutar la primera pasada, registrar tus chats y activar el Modo Auto. |
| [Actualización y Migración](upgrading.md) | Actualizar todos los perfiles (`evolution update`, `install.sh`, commits fijados `--ref`, builds `+local`) y revisar los cambios de `0.14.2`. |
| [Solución de Problemas](troubleshooting.md) | Guía rápida síntoma → causa → comando para reinicios del gateway, commits fijados, paneles de solo lectura y la Protección en tiempo real. |

## Arquitectura y Referencia

| Guía | Qué cubre |
|---|---|
| [Ciclo de Evolución y Referencia](evolution-loop.md) | Señales, 14 plantillas integradas, reflector en cuarentena, medición estadística, Índice de Evolución justo (`0–100`), modos, todos los comandos y ajustes. |
| [Flota, Salud y Servidor](maintenance.md) | Vista unificada de flota, memoria del gateway vs. presupuesto de caché, deriva post-actualización (`overlay_pins`, stashes, procedencia `.git`), `hermes doctor` offline diario, reparación del gateway y `apt` en Debian/Ubuntu. |
| [Integración con Hermes y Cero-Conflicto](hermes-integration.md) | Hooks registrados, tiempos SQLite (`35 ms` / `250 ms ro`), cesión cooperativa en `transform_tool_result`, analizador AST por resultado, panel web y Protección en tiempo real. |

## Gobernanza e Historial

- [CHANGELOG.es.md](../../CHANGELOG.es.md) · [SECURITY.md](../../SECURITY.md) · [CONTRIBUTING.md](../../CONTRIBUTING.md)
