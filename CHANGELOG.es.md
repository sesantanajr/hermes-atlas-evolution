# Registro de cambios

Todos los cambios relevantes de **Atlas Evolution** (`hermes-atlas-evolution`) se documentan aquí.
Otros idiomas: [English](CHANGELOG.md) · [Português (Brasil)](CHANGELOG.pt-BR.md).

## 0.14.3 — 2026-12-09

Actualización mayor de arquitectura multiversión (`0.23.1` → `0.23.6` → **Hermes Agent `1.0.0` "The Olympus Release"**),
latencia sub-milisegundo, aprendizaje causal, rigor estadístico, coexistencia cero-conflicto con todo el ecosistema Atlas
y los 2.972 plugins del catálogo de Hermes, blindaje de seguridad en tiempo de ejecución e interfaz renovada.

### Latencia sub-milisegundo y lotes optimistas en SQLite
- **Fin del bloqueo frío de `1,79 s` en `transform_tool_result` (`integration.py`):** precarga asíncrona de `compute_later_transforms()` en `_preload` y cesión conservadora (`return None` + entrega aditiva en `pre_llm_call`) sin análisis AST síncrono en mitad de un turno.
- **Lotes SQLite sin savepoints en la ruta rápida (`operations.py`):** una sola transacción `BEGIN IMMEDIATE` con aislamiento por savepoint solo ante fallo, drenaje líder-seguidor, vaciado diferido `_drain_soon`, `PRAGMA synchronous=NORMAL` en WAL (Linux/Windows; `FULL` en macOS) y presupuesto de `8 ms` en hooks (`3 ms` de espera de cerrojo).
- **Lecturas consolidadas y `yaml_lite.py` puro stdlib (`integration.py`, `status.py`, `dashboard/plugin_api.py`, `selfcost.py`, `yaml_lite.py`):** caché de `_owner_lessons`, vía rápida diaria para `_NOTICE_SHOWN_DAY`, conexión única `mode=ro` en `status.build` y `/snapshot` (adoptando el `system_check` más reciente del perfil líder), `selfcost.summary` seguro en solo lectura y parser YAML stdlib sin depender de `PyYAML`.

### Integración profunda con Hermes Agent 1.0 y pasarela multiplex
- **Linaje entre perfiles y `delegation.auto_resume` (`integration.py`):** registro de proceso compartido por `root_of(home)` para rutas `profile_routes` de `advanced-delegation` y respaldo de solo lectura en `state.db` (`_state_db_parent` / `_state_db_session`) tras reinicios de pasarela, sin filtrar lecciones privadas a terceros.
- **Rutinas continuadas en Inbox y mensajes multimodales (`integration.py`, `signals.py`):** los turnos `cron` y `subagent` ya no contaminan `self.strangers`; `FeedbackSensor` extrae bloques multimodales, ignora mensajes sintéticos `"Your run was stopped by "` y trata la primera respuesta humana tras un `cron` como inicio limpio.
- **Drenaje cortés (`polite drain`), `hermes doctor` 1.0 y OverlayFS (`autopilot.py`, `doctor.py`, `hermes_care.py`):** pausa automática durante actualizaciones de Hermes (`draining` / `.updating`), nuevas claves de `doctor` 1.0 (`custom_providers`, `retired_session_reset`, `dashboard_sign_in`), aislamiento de `tools` en `tool_keys`, apertura `mode=ro` de `state.db` (Regla HX015) y verificación de `/proc/<pid>/fd` en contenedores OverlayFS.

### Motor de aprendizaje causal, caché de prompt y rigor estadístico
- **Recuperaciones causales en el mismo turno y señales limpias (`signals.py`, `reflector.py`):** nueva tabla aditiva `recovery_daily` que registra qué programa CLI resolvió un fallo en el mismo turno y prioriza esas firmas en el reflector; salida `1` benigna de `grep`/`rg`/`diff`/`cmp` excluida de errores, pistas `command_failed` por programa (`git_exit_128`, `rg_exit_2`) y `manage_connections` en `NOT_LATENCY`.
- **Orden determinista y evaluación provisional (`lessons.py`):** ordenación por `lesson.id` tras la selección top-K para proteger `prompt_caching.cache_ttl: auto`; persistencia provisional de `rate_before`, `rate_after` y `basis` (activando `lessons_helping` en el Índice de Evolución); plantillas `blocked_by_policy` bajo `240` caracteres y lectura directa de `rewriter_binaries` (`atlas-rtk`, `rtk-rewrite`).
- **Memoria, skills y confusión experimental (`memory_care.py`, `skill_health.py`, `experiments.py`, `proposals.py`):** detección consultiva de contradicciones numéricas (`conflict`), escáner `_scan_memory_content` al restaurar memoria (`unsafe_content`), estratificación de skills sobre turnos con herramientas (`with_tools`) y marcado de ráfagas simultáneas (`concurrent >= 5`) como `confounded`.

### Cero conflictos, guardián reforzado e interfaz renovada
- **Analizador AST y catálogo ampliados (`environment.py`, `knowledge/`):** soporte de `BoolOp(Or/And)`, cadenas `elif`, `register_hook` por palabra clave, los 51 hooks de Hermes 1.0, nombre real en frontmatter de `SKILL.md`, cierre seguro ante `.usage.json` corrupto, SemVer 2.0 y metadatos verificados ampliados.
- **Guardián en tiempo de ejecución (`guard.py`):** extracción anidada de `$(...)`, permiso para sondas `kill -0`, bloqueo de señales letales y borrados destructivos en intérpretes inline (`python -c`, `node -e`, `ruby -e`, `perl -e`) y bloqueo de subcomandos mutables `hermes evolution` invocados por el agente.
- **Panel web y menú de terminal (`dashboard/dist/`, `menu.py`, `explain.py`):** desglose visual de las **5 partes del Índice de Evolución**, unidad explícita `%/llamada` vs `/día`, píldora `guardHost`, motivo explícito de rechazo al aplicar propuestas, control de secuencia entre pestañas, Markdown enriquecido y rutas `categoría/nombre` en `explain`.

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
