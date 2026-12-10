![Atlas Evolution — Automejora causal, observabilidad sub-milisegundo de flota y cuidado reversible cero-conflicto para Hermes Agent](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/banner.jpg)

# Atlas Evolution

**Automejora causal, observabilidad sub-milisegundo de toda la flota y mantenimiento reversible sin conflictos para Hermes Agent (`0.23.1` – `1.0.0+`).**
Convierte fallos repetidos y recuperaciones en el mismo turno en lecciones breves y verificadas estadísticamente, mide si cada perfil evoluciona de verdad (`0–100`), protege la caché de prompts y las rutas multiplex entre perfiles, detecta deriva tras actualizaciones y mantiene saludables el gateway y el servidor — con **cero telemetría, cero dependencias externas y deshacer en un comando**.

[English](README.md) · [Português (Brasil)](README.pt-BR.md) · **Español** · [Documentación](docs/es/README.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos) · [Cambios](CHANGELOG.es.md)

[![Checks](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml/badge.svg)](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml)
[![Versión](https://img.shields.io/github/v/tag/sesantanajr/hermes-atlas-evolution?label=versi%C3%B3n&sort=semver&color=2ea44f)](CHANGELOG.es.md)
[![Hermes Agent 0.23.1 - 1.0.0+](https://img.shields.io/badge/Hermes%20Agent-0.23.1%20%E2%80%93%201.0.0%2B-6f42c1)](https://github.com/NousResearch/hermes-agent)
![Escaneo de Hermes: safe](https://img.shields.io/badge/Hermes%20install%20scan-safe-2ea44f)
![Python 3.11 a 3.14](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.14-3776ab)
![Sin dependencias](https://img.shields.io/badge/dependencias-solo%20stdlib-555)
![Telemetría: cero](https://img.shields.io/badge/telemetr%C3%ADa-cero-2ea44f)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue)](LICENSE)

---

## Por qué usar Atlas Evolution

Una instalación de Hermes de larga duración acumula silenciosamente fricción entre perfiles: errores repetidos de herramientas, plugins en conflicto o inactivos, skills sin uso o duplicadas, entradas de memoria repetidas o contradictorias en cada prompt, overlays o stashes obsoletos tras actualizar Hermes, presión de memoria en el gateway y parches de seguridad del sistema operativo sin aplicar.

Incluso en **Hermes Agent 1.0 ("The Olympus Release")**, la revisión en segundo plano y el curador de skills nativos siguen siendo heurísticas por sesión — sin medición estadística entre turnos, sin atribución causal del comando que resolvió el error, sin visibilidad de deriva multiperfil y sin arbitraje cooperativo de hooks.

**Atlas Evolution (`0.14.3`)** cierra todas esas brechas desde dentro de Hermes sin almacenar el texto de las conversaciones:

| Pilar | Qué ofrece `0.14.3` en la práctica |
|---|---|
| **Ruta rápida sub-milisegundo** | Presupuesto de `8 ms` en hooks SQLite WAL, lotes optimistas sin savepoints con drenaje líder-seguidor, precarga asíncrona de AST en segundo plano (cero bloqueos fríos en turnos) y conexión única `mode=ro` en el prompt y en `status`. |
| **Aprendizaje causal y seguro para caché** | Registra recuperaciones error→éxito en el mismo turno (`recovery_daily`), filtra salidas `1` benignas de `grep`/`rg`/`diff`/`cmp`, ordena lecciones por `lesson.id` protegiendo `prompt_caching.cache_ttl: auto`, y mide cada lección desde su primera lectura real (`%/llamada` o `/día`). |
| **Hermes 1.0 multiplex y linaje** | Propaga el linaje propietario/tercero en el gateway multiplex de proceso único, rutas `profile_routes` de `advanced-delegation`, reanudación `delegation.auto_resume` (respaldo de solo lectura en `state.db`), rutinas continuadas en Inbox, bloques multimodales y drenaje cortés (`polite drain`) de `hermes update`. |
| **Ecosistema cero-conflicto** | `with_lesson` jamás toca respuestas `{"success": true}` y cede `transform_tool_result` (`return None`) ante plugins posteriores de error, entregando la pista en `pre_llm_call`. El analizador AST de 51 hooks elimina falsas alarmas con `atlas-token-cache`, `atlas-rtk`, `security-guidance` y builds `+local`. |
| **Índice de Evolución (`0–100`)** | Puntuación diaria por perfil combinando **Fiabilidad de herramientas**, **Turnos fluidos**, **Bajas correcciones**, **Impacto de lecciones** (incluyendo cortes provisionales `>= 50%` en 3+ días) y **Salud del entorno** — con barras visuales de sus 5 partes y acciones priorizadas. |
| **Rigor en memoria, skills y experimentos** | Limpia duplicados exactos entre `MEMORY.md` y `USER.md` (con respaldo), señala contradicciones numéricas (`conflict`) sin borrarlas automáticamente, verifica restauraciones con el escáner de amenazas de Hermes 1.0, estratifica skills sobre turnos con herramientas y marca ráfagas simultáneas (`>= 5`) como `confounded`. |
| **Flota, doctor offline y deriva** | Todos los perfiles en una tabla, `fleet auto on|off`, memoria del gateway vs. `agent_cache`, pines SHA-256 en `overlay_pins`, procedencia `.git` (`drift_plugin_provenance`), `hermes doctor` offline aislado diario, detección de cerrojos compatible con OverlayFS y actualizaciones `apt` seguras en Debian/Ubuntu. |

---

## Recorrido Visual (`v0.14.3`)

### Panel Web — Vista General y Desglose de las 5 Partes del Índice de Evolución
![Vista general del panel en v0.14.3 mostrando Índice de Evolución 99/100, barras de las 5 partes, análisis de cifras y borrador del reflector en cuarentena](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-overview-en.png)

### Panel Web — Flota Multiperfil, Actualización Hermes 1.0 y Modo Auto Global
![Pestaña Fleet del panel en v0.14.3 mostrando 5 perfiles en 0.14.3, verificación tras actualizar de 0.23.6 a 1.0.0 e interruptor Auto para todos](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-fleet-en.png)

### Panel Web — Lecciones Medidas por Llamada/Día y Filtro Instantáneo
![Pestaña Lessons en v0.14.3 con insignias limpias de herramientas, reducciones verificadas por llamada, medición provisional activa y borrador del reflector](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-lessons-en.png)

### Menú Interactivo de Terminal (15 Pantallas)
![Menú interactivo de 15 pantallas en terminal en v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-menu-en.png)

Más vistas Retina de `0.14.3`: [Propuestas](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-proposals-en.png) · [Entorno y Escaneo Cero-Conflicto](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-environment-en.png) · [Ajustes y `overlay_pins`](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-settings-en.png) · [Salud](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-health-en.png) · [Flota en Terminal](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-fleet-en.png) · [Entorno en Terminal](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-environment-en.png)

---

## Inicio Rápido

Requiere **Hermes Agent `>= 0.23.1`** (optimizado hasta **`1.0.0+`**) y `git`. Hermes carga los plugins por perfil (`-p <perfil>`).

```bash
# 1. Un perfil — desde el catálogo oficial de plugins de Hermes (pin revisado)
hermes plugins install hermes-atlas-evolution
hermes plugins enable hermes-atlas-evolution

# O directamente desde GitHub
hermes plugins install sesantanajr/hermes-atlas-evolution --enable
```

```bash
# 2. Todos los perfiles a la vez — usando los comandos oficiales de Hermes vía install.sh
git clone https://github.com/sesantanajr/hermes-atlas-evolution.git
sh hermes-atlas-evolution/install.sh --all --install-missing             # desde GitHub
sh hermes-atlas-evolution/install.sh --all --install-missing --catalog   # desde el catálogo de Hermes
```

La instalación se activa en caliente en un gateway en ejecución sin reiniciarlo. Dos minutos después de cargar (o al instante con `hermes -p default evolution learn`), la primera pasada reproduce hasta **14 días** del historial local `state.db` en solo lectura para arrancar con métricas y lecciones reales.

```bash
# 3. Revisa toda tu flota y activa el cuidado automático reversible
hermes -p default evolution                # menú interactivo de 15 pantallas
hermes -p default evolution fleet          # todos los perfiles, memoria del gateway y deriva
hermes -p default evolution fleet auto on  # Modo Auto en todos los perfiles (fleet auto off revierte todo)
```

Siguientes pasos: [Primeros Pasos](docs/es/getting-started.md) · [Actualizar a 0.14.3](docs/es/upgrading.md#actualizar-a-0143)

---

## Arquitectura Causal, Coexistencia Cero-Conflicto y Modos

```mermaid
flowchart LR
    H["Hooks Hermes 0.23-1.0 e Historial 14d"] --> S["Señales WAL Optimistas y Recuperaciones Causales"]
    S --> L["14 Plantillas y Reflector en Cuarentena"]
    L --> D["Prompt Seguro para Caché y Cesión Cooperativa"]
    S --> M["Evaluación Poisson / Provisional e Índice 5 Partes (0-100)"]
    R["Doctor 1.0 Offline, Deriva y AST de 51 Hooks"] --> P["Propuestas y Cuidado Reversible"]
    M --> P
```

### Matriz de Coexistencia Cero-Conflicto

| Subsistema / Plugin Hermano | Cómo Coexiste `0.14.3` Sin Conflicto |
|---|---|
| **`atlas-token-cache` / `security-guidance` / `atlas-jev-research`** | El análisis AST por resultado (`ok` vs `error`) y `BoolOp` demuestra conjuntos disjuntos; los builds `+local` nunca reciben propuestas de sobrescritura. |
| **`atlas-rtk` / `rtk-rewrite`** | El hash del comando en `pre_tool_call` detecta reescrituras (`rewritten_command`) y suprime falsas lecciones `missing_dependency` para binarios reescritores. |
| **`advanced-delegation` (`profile_routes` y `auto_resume`)** | El linaje compartido en el proceso + respaldo `mode=ro` en `state.db` conservan la confianza del propietario entre perfiles trabajadores sin filtrarla a terceros. |
| **`prompt_caching` (`cache_ttl: auto`)** | El manual y las lecciones privadas ordenan por `lesson.id` tras la selección top-K, manteniendo idéntico el prefijo del prompt cuando empatan contadores. |
| **Plugins posteriores en `transform_tool_result`** | La precarga AST en segundo plano detecta transformaciones posteriores de error y cede el turno (`return None`), entregando la pista en `pre_llm_call`. |
| **`hermes update` y drenaje cortés** | El piloto automático detecta `gateway_state: "draining"` y marcadores `.updating`, posponiendo la pasada hasta que finalice la actualización. |

### Modos de Autonomía

| Modo | Actúa por sí solo | Espera tu decisión |
|---|---|---|
| **Asistido** *(por defecto)* | Elimina entradas repetidas palabra por palabra entre `MEMORY.md` y `USER.md` (guardando copia previa). | Todo lo demás. |
| **Auto** *(tú lo activas)* | Además retira lecciones ineficaces/obsoletas, ofrece lecciones probadas a otros perfiles (como candidatas), bloquea skills reescritas `>= 3` veces por el curador, mueve carpetas `.install-*` fallidas a su papelera (30 días), repara el Python del servicio del gateway cuando ningún gateway está vivo, ejecuta `hermes pm gc` semanal (`>= 300 MB` libres) e instala el plugin por nombre de catálogo en perfiles activos que nunca lo tuvieron. | Desactivar/eliminar/actualizar plugins, archivar skills, resolver conflictos numéricos de memoria, cambiar ajustes de Hermes o actualizar el sistema operativo. |
| **Manual** | Nada — solo mide y propone. | Todo. |

Cada acción automática o aprobada vuelve a verificar el disco justo antes de ejecutarse y queda registrada en `decisions` con deshacer en un paso (`hermes -p <perfil> evolution decisions undo <id>`). Configura `fleet_managed: false` en cualquier perfil donde el perfil líder no deba actuar solo.

---

## Comandos Principales y Ajustes

Ejecuta `hermes -p <perfil> evolution <comando>` (`--lang en|pt` en todos; `--format md|json` en todos salvo `menu`; la skill integrada `evolution-review` responde también en español).

| Comando | Qué hace |
|---|---|
| *(ninguno)*, `menu` | Menú interactivo de 15 pantallas en tu terminal (en un pipe o shell del agente imprime `status`). |
| `status` | Atención prioritaria, Índice de Evolución (`0–100`) en 5 partes y causas de cambio, latencia `p50`/`p95` de hooks y salud. |
| `fleet [show \| check \| auto \| report \| schedule]` | Todos los perfiles en una tabla, Modo Auto global, informe de 24h y programación diaria sin tokens. |
| `report [--days N]` | Resumen de N días (por defecto `7`) frente al periodo anterior: fallos, skills estratificadas, lecciones y coste de revisiones. |
| `learn` | Ejecuta una pasada de aprendizaje ahora mismo. |
| `lessons list \| review \| approve \| retire \| add \| export \| import` | Lista (`%/llamada` o `/día`), revisa, añade o comparte lecciones entre perfiles. |
| `proposals list \| approve <id> \| reject <id>` | Cola de propuestas (con detección de confusión experimental); aplica vía comando oficial de Hermes con deshacer. |
| `decisions list \| undo <id>` | Historial completo de decisiones y acciones automáticas con deshacer en un paso. |
| `environment [show \| scan \| catalog]` | Auditoría de plugins y skills, análisis AST de 51 hooks, protección `+local` y doctor offline. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Salud de Hermes, reparación con respaldo previo, limpieza de herramientas y reparación del gateway. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Ejecuta `plugins update` en los perfiles elegidos (alineando copias fijadas con `--ref` al commit actual). |
| `system [check \| plan \| upgrade \| repair \| report]` | Planificación, actualización aislada y reparación `apt`/`dpkg` en Debian/Ubuntu (ejecutadas por ti como root). |
| `owner`, `skills`, `experiments`, `usage`, `schedule-digest` | Tus IDs en chats, rotación de skills, veredictos antes/después, uso/coste estimado y cron semanal escalonado. |

Opciones principales en `plugins.entries.hermes-atlas-evolution.settings` dentro de `config.yaml` (o en **Evolution → Settings**):
- `mode` (`assist` | `auto` | `manual`), `lessons` (`auto` | `suggest` | `off`), `language` (`auto` | `en` | `pt`)
- `fleet_managed` (`true`), `overlay_pins` (`["/ruta/build_overlay.py|docs/reconstruir.md"]`)
- `reflector` (`true`), `reflector_daily_limit` (`6`), `autopilot_minutes` (`60`), `runtime_guard` (`true`)
- `owner_sender_ids` (`[]`), `owner_platforms` (`[]`), `tool_hints` (`false`), `agent_tools` (`false`), `slow_turn_seconds` (`60`)

Los ajustes que amplían confianza o permisos (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_*`, `reflector_daily_limit > 6`, `overlay_pins`) se respetan **únicamente** desde `config.yaml`, nunca desde `<perfil>/evolution/settings.json`.

---

## Transparencia (Regla 13 del Catálogo de Hermes)

Verificado contra el código de `0.14.3` ([modelo completo de amenazas en SECURITY.md](SECURITY.md)):

- **Red:** Ningún socket ni acceso propio a la red, cero telemetría y cero auto-actualización. Solo herramientas externas acceden a la red cuando corresponde: (1) `plugins install` / `plugins update` de Hermes (`evolution update`, `install.sh` o instalación por catálogo en Modo Auto), (2) `ctx.llm` de Hermes en el reflector (`<= 6`/día fragmentos redactados de `<= 300` caracteres, siempre en cuarentena) y (3) `care doctor` o `system plan|upgrade|repair` (`apt-get`) iniciados por ti.
- **Lecturas fuera de `<perfil>/evolution/`:** Solo lectura, con límite de tamaño y sin bloqueo en los perfiles de la misma raíz Hermes: `config.yaml` (con respaldo stdlib `yaml_lite`; las claves nunca se guardan ni registran), `state.db` (URI `?mode=ro`, Regla HX015 de Hermes), `logs/agent.log` y `logs/update_receipts/`, `memories/MEMORY.md` y `USER.md`, `skills/` y `.hub/lock.json`, `cron/jobs.json`, metadatos de `plugins/` y hasta `4 MB` de `.py` analizados con `ast` (jamás importados), `cache/plugin-catalog.json`, `tools/facts.json`, estado/pid/latido del gateway, scripts en `overlay_pins` (leídos, nunca ejecutados) y `/proc` (incluyendo `/proc/<pid>/fd`), `systemctl`, `loginctl`, `apt`/`dpkg` y `/etc/os-release` en Linux. **Nunca toca `.env`, `*.env` ni `auth.json`.**
- **Escrituras fuera de `<perfil>/evolution/`:** Eliminación de duplicados idénticos en `memories/MEMORY.md` (con respaldo en `memory-backups/` y escáner de amenazas de Hermes al restaurar); carpetas `plugins/.install-*` fallidas movidas a `evolution/trash/`; reparación de `ExecStart` en la unidad systemd del gateway (con copia `.bak` al lado); `hermes config set` y scripts de resumen en `<perfil>/scripts/` bajo tu orden; y, solo en `system upgrade|repair` ejecutado como root, `/var/lib/hermes-atlas-evolution/system/` (`0700`, últimas 5 ejecuciones, incluyendo un tar `0600` de `/etc` con credenciales del servidor).
- **Comandos ejecutados:** `hermes -p <perfil> …` mediante lista de argumentos sin shell y sin `HERMES_YOLO*` / `HERMES_ACP_AUTO_APPROVE`, `systemctl` al reparar el gateway, `git --no-optional-locks` de solo lectura en el checkout de Hermes, consultas `apt`/`dpkg` de solo lectura y `apt-get` vía `systemd-run` como root.
- **Qué ve el agente:** Hasta 8 lecciones activas (`<= 1.200` caracteres, ordenadas por `lesson.id`) en el prompt de sistema; hasta 5 lecciones del propietario en chats directos (`<= 900` caracteres) en el primer mensaje del propietario; pistas opcionales en fallos (`tool_hints`, con cesión cooperativa ante plugins posteriores); bloqueos fijos de `runtime_guard` (incluyendo sustituciones anidadas, señales/borrados en intérpretes inline y subcomandos mutables `hermes evolution`); y `hermes_atlas_evolution_lessons` si `agent_tools` está activo.
- **Trabajo en segundo plano y datos:** Hilo de reloj (10 min), precarga asíncrona de transformaciones y pasada de aprendizaje con prioridad reducida de CPU (`autopilot_minutes`, 60 por defecto, pospuesta durante `hermes update`), instantánea horaria de overlays en el gateway e hijo diario de 120s de `hermes doctor` offline (controles de máquina una sola vez en el líder; en pausa bajo 600 MB de RAM libre). Almacena solo contadores, firmas filtradas, recuperaciones causales por programa (`recovery_daily`), hashes de sesión, lecciones, propuestas, decisiones, fragmentos redactados del reflector (14d) y papelera (30d) en `<perfil>/evolution/` y `<raíz>/evolution/` (`0700`/`0600`).

---

## Compatibilidad y Documentación

- **Hermes Agent:** `>= 0.23.1` hasta **`1.0.0+`** ("The Olympus Release" — gateway multiplex de proceso único con 11+ perfiles, `advanced-delegation` `profile_routes` y `auto_resume`, compatible con `plugins.isolation: host`, escaneo `plugin-guard-v16` `safe`).
- **Python y Sistemas:** Python `3.11–3.14`, 100% biblioteca estándar (incluyendo `yaml_lite` autónomo). Probado en CI en Linux (`3.11–3.14`), macOS (`3.13`) y Windows (`3.13`).
- **Idiomas:** Interfaz en tiempo real (CLI, menú y panel web) en **Inglés** y **Português (Brasil)** (`install.sh` y la skill `evolution-review` incluyen soporte en **Español**); documentación completa y Wiki en **Español**, **Inglés** y **Português (Brasil)**.

| Idioma | README | Documentación | Cambios | Wiki |
|---|---|---|---|---|
| **Español** | [README.es.md](README.es.md) | [docs/es/](docs/es/README.md) | [CHANGELOG.es.md](CHANGELOG.es.md) | [Wiki (ES)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos) |
| **English** | [README.md](README.md) | [docs/en-US/](docs/en-US/README.md) | [CHANGELOG.md](CHANGELOG.md) | [Wiki (EN)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Getting-Started) |
| **Português (Brasil)** | [README.pt-BR.md](README.pt-BR.md) | [docs/pt-BR/](docs/pt-BR/README.md) | [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md) | [Wiki (PT-BR)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos) |

## Contribución, Seguridad y Licencia

- **Contribuir:** Lee [CONTRIBUTING.md](CONTRIBUTING.md). Los 880+ tests viven en la rama `tests` y las capturas Retina en la rama `assets` para mantener ligero el clon en cada perfil.
- **Seguridad:** Reporta vulnerabilidades en privado siguiendo [SECURITY.md](SECURITY.md).
- **Licencia y Autor:** [MIT](LICENSE) · Creado por **Sérgio Sant'Ana Júnior** ([LinkedIn](https://www.linkedin.com/in/sergiosantanacloud/)).
