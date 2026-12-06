# Registro de cambios

Todos los cambios relevantes de **Atlas Evolution** (`hermes-atlas-evolution`) se documentan aquí.
Otros idiomas: [English](CHANGELOG.md) · [Português (Brasil)](CHANGELOG.pt-BR.md).

## 0.14.2 — 2026-12-06

Versión enfocada en **coexistencia cero-conflicto**, rendimiento no bloqueante en pasarelas multiperfil, precisión estática AST, justicia estadística en el Índice de Evolución y documentación moderna trilingüe (`EN` · `ES` · `PT-BR`) con capturas Retina actualizadas.

### Coexistencia cero-conflicto y análisis estático profundo
- **Cesión cooperativa en `transform_tool_result` (`integration.py`, `hints.py`):** `with_lesson` actúa estrictamente sobre herramientas fallidas (`status in ("error", "blocked")`, nunca sobre JSON `{"success": true}`) y, cuando un plugin habilitado cargado después también transforma resultados de error en esa herramienta, cede `transform_tool_result` (`return None`) y entrega la pista de forma aditiva en el siguiente `pre_llm_call`.
- **Analizador AST sensible a resultados (`ok` vs `error`) y predicados regex (`environment.py`, `radar.py`):** detecta callbacks disjuntos por resultado (`ok` solo éxito vs. `error` solo fallo), desenvuelve llamadas delegadas a múltiples funciones auxiliares y compone predicados `re.compile` de permiso/veto, eliminando decenas de falsos avisos de solapamiento entre plugins y conservando únicamente colisiones reales.
- **Protección de builds `+local` y commits fijados (`environment.py`):** builds locales parcheados con identificador SemVer / PEP 440 `+local` (p. ej. `0.8.0+atlas.1`) y enlaces simbólicos nunca reciben propuestas de sobrescritura desde el catálogo; los perfiles fijados con `--ref` al mismo commit del perfil líder ya no generan bucles de reinstalación.

### Rendimiento, base de datos y métricas
- **Presupuestos SQLite por contexto (`operations.py`, `hints.py`, `integration.py`):** `busy_timeout` respeta el presupuesto de cada llamador (`35 ms` en hooks observadores, `250 ms` en lecturas `mode=ro` del prompt y pistas, `5 s` en comandos CLI), y la activación de `WAL` ocurre una sola vez por proceso.
- **Caché inteligente en `playbook_section` (`integration.py`):** tras vencer el TTL de 60s, verifica `(COUNT(*), MAX(updated))` antes de recalcular subconsultas, y `ScopeSwitchRefused` impide lecturas cruzadas de `config.yaml` en ámbitos agrupados.
- **Percentiles justos (`selfcost.py`):** `p50_ms` ponderado por volumen de llamadas y `p95_ms` / `self_slow` aislados de ejecuciones frías puntuales en la CLI.
- **Índice de evolución más justo (`evolution_index.py`, `lessons.py`):** lecciones activas leídas durante `>= 3` días que reducen la tasa de fallo en `>= 50%` aportan peso provisional (`0,5`) antes de acumular `3,0` fallos esperados; plantilla `not_found` más clara.

### Flota, deriva, panel web y documentación trilingüe
- **Deriva de procedencia (`drift.py`, `status.py`, `fleet.py`):** detecta `drift_plugin_provenance` en recibos `plugin-check` cuando la carpeta de un plugin pierde su `.git`, prioriza el checkout explícito en `latest_config_version` y distingue `config unread` de `off`.
- **Crons escalonados (`evolve.py`):** resúmenes semanales en perfiles con nombre escalonan sus minutos (`01`–`55`) para evitar picos simultáneos los lunes a las 08:00.
- **Panel web y CLI (`dashboard/`, `install.sh`, `skills/`):** editor de `overlay_pins` en **Settings**, barras de filtrado instantáneo en **Lessons** y **Proposals**, soporte de `_cursiva_`, conteo separado de plugins integrados de Hermes, `--version` y ayuda en español en `install.sh`, skill `evolution-review` trilingüe y nueva documentación + Wiki completa en **Inglés, Español y Português (Brasil)** con 18 capturas Retina de la `0.14.2`.

## 0.14.1 — 2026-11-28
- Correcciones de estabilidad en lecturas de `fleet` y ajustes de compatibilidad con Hermes `0.23.5+`.

## 0.14.0 — 2026-11-25
- Vista unificada de flota (`hermes evolution fleet`), interruptor `fleet auto on|off`, informes diarios programables sin tokens, presupuesto de memoria del gateway, señales de advertencias en `agent.log` y detección de deriva post-actualización (`overlay_pins`, overlays, stashes).

## 0.13.0 — 2026-11-18
- Modo `assist` por defecto, cero acceso de red propio, cumplimiento estricto de las reglas 3, 11, 12 y 13 del catálogo de Hermes y limpieza de variables `HERMES_YOLO*` en procesos hijos.

## 0.12.0 — 2026-11-15
- Medición de lecciones desde la primera exposición real (`lesson_measure`), opción `fleet_managed`, diario global de reparaciones del gateway (`gateway-repair.json`) y soporte del lanzador de Hermes `0.23.2+`.

## 0.10.0 – 0.11.0 — 2026-11-10
- Índice de evolución (`0–100`), medición de coste propio por hook (`selfcost`), paquetes exportables de lecciones y simplificación de comandos heredados.
