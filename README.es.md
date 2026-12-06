![Atlas Evolution — Automejora, observabilidad de flota y cuidado reversible para Hermes Agent](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/banner.jpg)

# Atlas Evolution

**Automejora sin conflictos, observabilidad de toda la flota y mantenimiento reversible para Hermes Agent.**
Convierte errores recurrentes de herramientas en lecciones breves y medidas, evalúa si cada perfil evoluciona (`0–100`), detecta deriva tras actualizaciones y mantiene saludables el gateway y el servidor — sin telemetría, sin dependencias externas y con deshacer paso a paso.

[English](README.md) · [Português (Brasil)](README.pt-BR.md) · **Español** · [Documentación](docs/es/README.md) · [Wiki](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos) · [Cambios](CHANGELOG.es.md)

[![Checks](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml/badge.svg)](https://github.com/sesantanajr/hermes-atlas-evolution/actions/workflows/checks.yml)
[![Versión](https://img.shields.io/github/v/tag/sesantanajr/hermes-atlas-evolution?label=versi%C3%B3n&sort=semver&color=2ea44f)](CHANGELOG.es.md)
[![Hermes Agent >= 0.23.1](https://img.shields.io/badge/Hermes%20Agent-%E2%89%A5%200.23.1-6f42c1)](https://github.com/NousResearch/hermes-agent)
![Escaneo de Hermes: safe](https://img.shields.io/badge/Hermes%20install%20scan-safe-2ea44f)
![Python 3.11 a 3.14](https://img.shields.io/badge/python-3.11%20%E2%80%93%203.14-3776ab)
![Sin dependencias](https://img.shields.io/badge/dependencias-solo%20stdlib-555)
[![Licencia: MIT](https://img.shields.io/badge/licencia-MIT-blue)](LICENSE)

---

## Por qué usar Atlas Evolution

Una instalación de Hermes que opera durante semanas acumula fricción invisible en sus perfiles: el agente repite el mismo fallo de herramienta, dos plugins compiten por el mismo hook o quedan instalados sin cargarse, las skills quedan sin uso, la memoria repite entradas en cada prompt, los overlays y stashes quedan obsoletos tras actualizar Hermes, el gateway supera su presupuesto de memoria y el servidor acumula parches de seguridad pendientes.

**Atlas Evolution** (`hermes-atlas-evolution`) observa cada perfil desde dentro de Hermes sin almacenar el texto de las conversaciones, explica qué cambió y qué hacer primero, coexiste sin conflictos con cualquier otro plugin y aplica únicamente acciones seguras y reversibles bajo tu control.

| Capacidad | Qué obtienes en la práctica |
|---|---|
| **Toda la flota en una vista** | `hermes -p default evolution fleet` y la pestaña **Fleet** muestran versión, modo, última pasada, lecciones, fallos, turnos lentos, memoria del gateway vs. presupuesto de caché, deriva post-actualización y avisos del log. |
| **Lecciones medidas** | Fallos repetidos (`>= 3` veces en `>= 2` sesiones o días) se convierten en lecciones de una frase, medidas desde su primera lectura (`p < 0,10` o reducción provisional >= 50% en 3+ días) y retiradas si no ayudan. |
| **Coexistencia cero-conflicto** | `with_lesson` jamás toca respuestas `{"success": true}`; si otro plugin cargado después también transforma errores en esa herramienta, cede `transform_tool_result` (`return None`) y entrega la pista en `pre_llm_call`. |
| **Índice de evolución (0–100)** | Puntuación diaria por perfil combinando herramientas, turnos, feedback del propietario, lecciones efectivas y salud de Hermes — con tendencia de 7 días y hasta 3 pasos priorizados. |
| **Deriva post-actualización** | Lee recibos de actualización de Hermes, hashes SHA-256 fijados en `overlay_pins`, stashes pendientes, plugins desactivados y pérdida de procedencia `.git` (`drift_plugin_provenance`). |
| **Doctor diario sin red** | Ejecuta las comprobaciones de `hermes doctor` offline una vez al día por perfil activo, repara la ruta de Python del servicio del gateway cuando es seguro y jamás toca `.env` ni `auth.json`. |
| **Protección en tiempo real** | Bloquea comandos del agente que reiniciarían/matarían el gateway, borrarían Python/Hermes o desactivarían este plugin. |
| **Servidor al día** | Planificación, actualización aislada vía `systemd-run` con copia de `/etc` y recuperación de `dpkg` en Debian/Ubuntu (ejecutadas por ti como root). |

---

## Recorrido Visual (`v0.14.2`)

### Panel Web — Vista General e Índice de Evolución
![Vista general del panel en v0.14.2 mostrando Índice de Evolución 98/100, lecciones activas, aprobación de borrador del reflector y comandos para compartir lecciones](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-overview-en.png)

### Panel Web — Flota Multiperfil, Memoria del Gateway y Deriva Post-Actualización
![Pestaña Fleet del panel en v0.14.2 mostrando 5 perfiles, memoria del gateway, deriva tras actualizar Hermes, avisos de logs e interruptor Auto para todos](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-fleet-en.png)

### Panel Web — Lecciones Medidas y Filtro Instantáneo (`0.14.2`)
![Pestaña Lessons en v0.14.2 con barra de filtrado instantáneo, plantillas activas con efecto medido y borrador del reflector](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-lessons-en.png)

### Menú Interactivo de Terminal (15 Pantallas) y Flota en CLI
![Menú interactivo de 15 pantallas en terminal en v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-menu-en.png)

Más vistas de `0.14.2`: [Propuestas](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-proposals-en.png) · [Entorno y Escaneo Cero-Conflicto](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-environment-en.png) · [Ajustes y `overlay_pins`](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-settings-en.png) · [Salud](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-health-en.png) · [Flota en Terminal](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-fleet-en.png)

---

## Inicio Rápido

Requiere **Hermes Agent 0.23.1+** y `git`. Hermes carga los plugins por perfil (`-p <perfil>`).

```bash
# 1. Un perfil — desde el catálogo de plugins de Hermes (versión revisada)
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

La instalación se activa en caliente en un gateway en ejecución sin reiniciarlo. En su primera pasada (2 minutos después de cargar, o al instante con `hermes -p default evolution learn`), reproduce hasta 14 días del historial local para arrancar con métricas y lecciones reales.

```bash
# 3. Revisa toda tu flota y activa el cuidado automático reversible
hermes -p default evolution                # menú interactivo de 15 pantallas
hermes -p default evolution fleet          # todos los perfiles, memoria del gateway y deriva
hermes -p default evolution fleet auto on  # Modo Auto en todos los perfiles (fleet auto off revierte todo)
```

Siguientes pasos: [Primeros pasos](docs/es/getting-started.md) · [Actualizar a 0.14.2](docs/es/upgrading.md#actualizar-a-0142)

---

## Cómo Funciona y Modos

```mermaid
flowchart LR
    H["Hooks de Hermes e Historial 14d"] --> S["Señales Privadas (SQLite WAL)"]
    S --> L["Plantillas Fijas y Reflector en Cuarentena"]
    L --> D["Entrega Cero-Conflicto (Prompt / Cesión Cooperativa)"]
    S --> M["Medición e Índice de Evolución (0-100)"]
    R["Doctor Offline, Deriva y Flota"] --> P["Propuestas y Cuidado Reversible"]
    M --> P
```

| Modo | Actúa por sí solo | Espera tu decisión |
|---|---|---|
| **Asistido** *(por defecto)* | Elimina entradas repetidas palabra por palabra entre `MEMORY.md` y `USER.md` (guardando copia previa). | Todo lo demás. |
| **Auto** *(tú lo activas)* | Además retira lecciones ineficaces/obsoletas, ofrece lecciones probadas a otros perfiles, bloquea skills reescritas >= 3 veces por el curador, mueve carpetas `.install-*` fallidas a su papelera (30 días), repara el Python del servicio del gateway cuando ningún gateway está vivo, ejecuta `hermes pm gc` semanal (>= 300 MB libres) e instala el plugin por nombre de catálogo en perfiles activos que nunca lo tuvieron. | Desactivar/eliminar/actualizar plugins, archivar skills, cambiar ajustes de Hermes o actualizar el sistema operativo. |
| **Manual** | Nada — solo mide y propone. | Todo. |

Cada acción automática o aprobada vuelve a verificar el disco justo antes de ejecutarse y queda registrada en `decisions` con comando para deshacer (`hermes -p <perfil> evolution decisions undo <id>`). Configura `fleet_managed: false` en cualquier perfil donde el perfil líder no deba actuar solo.

---

## Comandos Principales y Ajustes

Ejecuta `hermes -p <perfil> evolution <comando>` (`--lang en|pt` en todos; `--format md|json` en todos salvo `menu`; la skill integrada `evolution-review` responde también en español).

| Comando | Qué hace |
|---|---|
| *(ninguno)*, `menu` | Menú interactivo de 15 pantallas en tu terminal (en un pipe o shell del agente imprime `status`). |
| `status` | Atención prioritaria, Índice de evolución (`0–100`) y causas de cambio, latencia `p50`/`p95` de hooks y salud. |
| `fleet [show \| check \| auto \| report \| schedule]` | Todos los perfiles en una tabla, Modo Auto global, informe de 24h y programación diaria sin tokens. |
| `report [--days N]` | Resumen de N días (por defecto `7`) frente al periodo anterior: fallos, skills, lecciones y coste de revisiones. |
| `learn` | Ejecuta una pasada de aprendizaje ahora mismo. |
| `lessons list \| review \| approve \| retire \| add \| export \| import` | Lista, revisa, añade o comparte lecciones entre perfiles. |
| `proposals list \| approve <id> \| reject <id>` | Cola de propuestas con riesgo, evidencia y ejecución con comandos de Hermes y su deshacer. |
| `decisions list \| undo <id>` | Historial completo de decisiones y acciones automáticas con deshacer en un paso. |
| `environment [show \| scan \| catalog]` | Auditoría de plugins y skills, análisis AST cero-conflicto, protección `+local` y doctor offline. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Salud de Hermes, reparación con respaldo previo, limpieza de herramientas y reparación del gateway. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Ejecuta `plugins update` en los perfiles elegidos (alineando copias fijadas con `--ref` al commit actual). |
| `system [check \| plan \| upgrade \| repair \| report]` | Planificación, actualización aislada y reparación `apt`/`dpkg` en Debian/Ubuntu (como root). |
| `owner`, `skills`, `experiments`, `usage`, `schedule-digest` | Tus IDs en chats, rotación de skills, veredictos antes/después, uso/coste estimado y cron semanal. |

Opciones principales en `plugins.entries.hermes-atlas-evolution.settings` dentro de `config.yaml` (o en **Evolution → Settings**):
- `mode` (`assist` | `auto` | `manual`), `lessons` (`auto` | `suggest` | `off`), `language` (`auto` | `en` | `pt`)
- `fleet_managed` (`true`), `overlay_pins` (`["/ruta/build_overlay.py|docs/reconstruir.md"]`)
- `reflector` (`true`), `reflector_daily_limit` (`6`), `autopilot_minutes` (`60`), `runtime_guard` (`true`)
- `owner_sender_ids` (`[]`), `owner_platforms` (`[]`), `tool_hints` (`false`), `agent_tools` (`false`), `slow_turn_seconds` (`60`)

Los ajustes que amplían confianza o permisos (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_*`, `reflector_daily_limit > 6`) se respetan **únicamente** desde `config.yaml`, nunca desde `<perfil>/evolution/settings.json`.

---

## Transparencia (Regla 13 del Catálogo de Hermes)

Verificado contra el código de `0.14.2` ([modelo completo de amenazas en SECURITY.md](SECURITY.md)):

- **Red:** Ningún socket ni acceso propio a la red, cero telemetría y cero auto-actualización. Solo herramientas externas acceden a la red cuando corresponde: (1) `plugins install` / `plugins update` de Hermes (`evolution update`, `install.sh` o instalación por catálogo en Modo Auto), (2) `ctx.llm` de Hermes en el reflector (`<= 6`/día fragmentos redactados de `<= 300` caracteres, siempre en cuarentena) y (3) `care doctor` o `system plan|upgrade|repair` (`apt-get`) iniciados por ti.
- **Lecturas fuera de `<perfil>/evolution/`:** Solo lectura, con límite de tamaño y sin bloqueo en los perfiles de la misma raíz Hermes: `config.yaml` (las claves nunca se guardan ni registran), `state.db` (`mode=ro`), `logs/agent.log` y `logs/update_receipts/`, `memories/MEMORY.md` y `USER.md`, `skills/`, `cron/jobs.json`, metadatos de `plugins/` y hasta `4 MB` de `.py` analizados con `ast` (jamás importados), `cache/plugin-catalog.json`, `tools/facts.json`, estado/pid/latido del gateway, scripts en `overlay_pins` (leídos, nunca ejecutados) y `/proc`, `systemctl`, `loginctl`, `apt`/`dpkg` y `/etc/os-release` en Linux. **Nunca toca `.env`, `*.env` ni `auth.json`.**
- **Escrituras fuera de `<perfil>/evolution/`:** Eliminación de duplicados idénticos en `memories/MEMORY.md` (con respaldo en `memory-backups/`); carpetas `plugins/.install-*` fallidas movidas a `evolution/trash/`; reparación de `ExecStart` en la unidad systemd del gateway (con copia `.bak` al lado); `hermes config set` y scripts de resumen en `<perfil>/scripts/` bajo tu orden; y, solo en `system upgrade|repair` ejecutado como root, `/var/lib/hermes-atlas-evolution/system/` (`0700`, últimas 5 ejecuciones, incluyendo un tar `0600` de `/etc` con credenciales del servidor).
- **Comandos ejecutados:** `hermes -p <perfil> …` mediante lista de argumentos sin shell y sin `HERMES_YOLO*` / `HERMES_ACP_AUTO_APPROVE`, `systemctl` al reparar el gateway, `git --no-optional-locks` de solo lectura en el checkout de Hermes, consultas `apt`/`dpkg` de solo lectura y `apt-get` vía `systemd-run` como root.
- **Qué ve el agente:** Hasta 8 lecciones activas (`<= 1.200` caracteres) en el prompt de sistema; hasta 5 lecciones del propietario en chats directos (`<= 900` caracteres) en el primer mensaje; pistas opcionales en fallos (`tool_hints`, con cesión cooperativa ante plugins posteriores); bloqueos fijos de `runtime_guard`; y `hermes_atlas_evolution_lessons` si `agent_tools` está activo.
- **Trabajo en segundo plano y datos:** Hilo de reloj (10 min) y pasada de aprendizaje con prioridad reducida de CPU (`autopilot_minutes`, 60 por defecto, una a la vez por proceso), instantánea horaria de overlays en el gateway e hijo diario de 120s de `hermes doctor` offline (en pausa bajo 600 MB de RAM libre). Almacena solo contadores, firmas filtradas, hashes de sesión, lecciones, propuestas, decisiones, fragmentos redactados del reflector (14d) y papelera (30d) en `<perfil>/evolution/` y `<raíz>/evolution/` (`0700`/`0600`).

---

## Compatibilidad y Documentación

- **Hermes Agent:** `>= 0.23.1` (verificado hasta `0.23.6`, gateway multiperfil con 11+ perfiles, compatible con `plugins.isolation: host`, escaneo `safe`).
- **Python y Sistemas:** Python `3.11–3.14`, solo biblioteca estándar. Probado en CI en Linux (`3.11–3.14`), macOS (`3.13`) y Windows (`3.13`).
- **Idiomas:** Interfaz en tiempo real (CLI, menú y panel web) en **Inglés** y **Português (Brasil)** (`install.sh` y la skill `evolution-review` incluyen soporte en **Español**); documentación completa y Wiki en **Español**, **Inglés** y **Português (Brasil)**.

| Idioma | README | Documentación | Cambios | Wiki |
|---|---|---|---|---|
| **Español** | [README.es.md](README.es.md) | [docs/es/](docs/es/README.md) | [CHANGELOG.es.md](CHANGELOG.es.md) | [Wiki (ES)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeros-Pasos) |
| **English** | [README.md](README.md) | [docs/en-US/](docs/en-US/README.md) | [CHANGELOG.md](CHANGELOG.md) | [Wiki (EN)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Getting-Started) |
| **Português (Brasil)** | [README.pt-BR.md](README.pt-BR.md) | [docs/pt-BR/](docs/pt-BR/README.md) | [CHANGELOG.pt-BR.md](CHANGELOG.pt-BR.md) | [Wiki (PT-BR)](https://github.com/sesantanajr/hermes-atlas-evolution/wiki/Primeiros-Passos) |

## Contribución, Seguridad y Licencia

- **Contribuir:** Lee [CONTRIBUTING.md](CONTRIBUTING.md). Los 850+ tests viven en la rama `tests` y las capturas en la rama `assets` para mantener ligero el clon en cada perfil.
- **Seguridad:** Reporta vulnerabilidades en privado siguiendo [SECURITY.md](SECURITY.md).
- **Licencia y Autor:** [MIT](LICENSE) · Creado por **Sérgio Sant'Ana Júnior** ([LinkedIn](https://www.linkedin.com/in/sergiosantanacloud/)).
