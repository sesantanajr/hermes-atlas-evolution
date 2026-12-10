# Flota, Salud y Servidor

[English](../en-US/maintenance.md) · [Português (Brasil)](../pt-BR/maintenance.md) · **Español** · [Inicio de Documentación](README.md)

Todo lo que Atlas Evolution comprueba en tu instalación de Hermes (`0.23.1` – `1.0.0+`), memoria del gateway, estado post-actualización y servidor Linux — sin invocar al agente ni gastar tokens.

## 1. Vista Unificada de Flota, Memoria del Gateway y Deriva Post-Actualización (`0.14.0` – `0.14.3`)

Ejecuta `hermes -p default evolution fleet` (o `fleet check` para actualizar al instante) o abre **Evolution → Fleet**:

![Salida en terminal de hermes evolution fleet en v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-fleet-en.png)

- **Matriz de perfiles:** Versión, modo (`Auto` / `Assist` / `Manual` / `config unread` / `off`), antigüedad de la última pasada, lecciones activas/en espera, fallos en 7d, turnos en 7d (y lentos) y acciones automáticas en 7d.
- **Respeto al drenaje cortés (`polite drain`, `0.14.3`):** Durante actualizaciones de Hermes (`gateway_state: "draining"` o marcadores `.updating`), las pasadas en segundo plano se posponen automáticamente para evitar contención en SQLite o subprocesos.
- **Memoria del gateway vs. presupuesto de caché (`gateway_memory.py`):** Compara `/proc/<pid>/status` (`VmRSS`, `RssAnon`), `MemoryHigh` / `MemoryMax` / `MemoryPeak` de systemd y cgroup v2 frente al presupuesto `agent_cache` de Hermes — recomendando ajustes exactos cuando los picos desalojan conversaciones activas.
- **Deriva post-actualización (`drift.py`):**
  - **Overlays en tiempo de ejecución obsoletos:** Detecta módulos Python cargados fuera del árbol de Hermes (`runtime-overlays.json`) cuyo archivo original cambió en una versión nueva.
  - **Pines SHA-256 (`overlay_pins`):** Lee (jamás ejecuta) tus scripts constructores de overlays (`EXPECTED = "<sha256>"`) y alerta cuando el archivo actualizado de Hermes ya no coincide.
  - **Stashes git y plugins desactivados:** Señala modificaciones locales guardadas por `hermes update` (`update_receipts/`) y plugins apagados durante actualizaciones.
  - **Procedencia `.git` de plugins (`drift_plugin_provenance`):** Lee recibos `plugin-check` y alerta cuando un plugin instalado perdió su carpeta `.git` para que `plugins update` no lo omita en silencio.
- **Señales del log de Hermes (`logsignals.py`):** Resume advertencias de `logs/agent.log` en conteos y picos legibles (respaldos previos incompletos, bloqueos del bucle de eventos, puertos rechazados del navegador, denegaciones benignas `tools.override`, avisos de root y carreras conocidas de cierre SQLite).

## 2. Salud de Hermes y Doctor Offline Diario (`0.14.3`)

![Pestaña Health en v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-health-en.png)

| Control | Fuente | Alerta cuando |
|---|---|---|
| **Gateway** | `gateway_state.json`, `state/gateway.heartbeat`, `gateway.pid`, `/proc/locks`, `/proc/<pid>/fd` (seguro en OverlayFS en `0.14.3`), systemd | Latido > 3 min obsoleto, proceso caído, Python de `ExecStart` eliminado (`gateway_program_deleted`), o RSS > 2× mediana semanal (y > 512 MB). |
| **Base de Sesiones** | `state.db` (URI `?mode=ro`, Regla HX015), `state.db-wal` | Ilegible, `PRAGMA quick_check` semanal falla, o WAL > `64 MB`. |
| **Disco y Crecimiento** | `statvfs`, subcarpetas del perfil (`.env` / `auth.json` intactos) | `< 1 GB` libre (`< 256 MB` crítico), `< 14` días para llenarse, o carpeta creció `>= 1 GB` y `>= 50%` en 7d. |
| **RAM, Swap y Carga** | `/proc/meminfo`, loadavg | `< 10%` RAM libre, `> 80%` swap usada, o carga 15m `> 2×` CPUs. |
| **Almacén de Herramientas (`pm gc`)** | `tools/facts.json`, `/proc/*/exe`, unidades systemd | `>= 300 MB` de versiones sin uso (bloquea GC si algún servicio o proceso vivo aún ejecuta desde una carpeta retirada). |
| **`hermes doctor` 1.0 Offline** | Hijo aislado `python -I` 1×/día por perfil activo | Reconoce controles de Hermes 1.0 (`custom_providers`, `retired_session_reset`, `dashboard_sign_in`), aísla claves ausentes en `tool_keys`, omite controles de servidor en perfiles secundarios y adopta el `system_check` más reciente del líder. |

### Reparación del Intérprete del Servicio del Gateway (`care fix-gateway`)

Cuando una actualización de Hermes reemplaza su Python integrado y systemd falla con `status=203/EXEC`:

```bash
hermes -p default evolution care fix-gateway   # respalda la unidad como .atlas-<hora>-<rand>.bak, actualiza Exec*, recarga e inicia
hermes -p default evolution care undo-gateway  # restaura la unidad anterior desde <raíz>/evolution/gateway-repair.json
```

Se niega de forma segura siempre que algún gateway de este `HERMES_HOME` esté corriendo, iniciando o deteniéndose. En Modo `Auto`, repara servicios de usuario muertos como máximo una vez al día.

## 3. Actualizaciones Seguras de Linux (`system`)

Para **Ubuntu y Debian (`apt`)**, ejecutadas manualmente como `root` en tu propio terminal (jamás por el agente ni por el Modo Auto):

```bash
hermes -p default evolution system check                   # solo lectura: paquetes pendientes, seguridad, reinicio, cerrojos, holds
hermes -p default evolution system plan                    # apt-get update + simulación dry-run
hermes -p default evolution system upgrade --exclude nginx # actualización aislada por systemd con copia de /etc y post-control
hermes -p default evolution system repair                  # recupera dpkg interrumpido / holds tras corte eléctrico
hermes -p default evolution system report                  # muestra el informe de la última actualización y comandos de reversión
```

Garantías de seguridad:
1. Se niega si otro cerrojo `apt`/`dpkg` está activo o si el perfil/plugin es escribible por un usuario no root.
2. Guarda manifiestos de paquetes y una copia solo-root (`0700`/`0600`) de `/etc` en `/var/lib/hermes-atlas-evolution/system/<ejec>/` (fuera de los respaldos de Hermes; se conservan las últimas 5 ejecuciones).
3. Corre dentro de una unidad systemd independiente (`hermes-evolution-os-upgrade-<ejec>`) con `--force-confold` y `NEEDRESTART_MODE=l` para que cortes de SSH o reinicios del gateway jamás corrompan `dpkg`, verificando todos los servicios previos al terminar.
