# Flota, Salud y Mantenimiento del Servidor

[English](../en-US/maintenance.md) · [Português (Brasil)](../pt-BR/maintenance.md) · **Español** · [Inicio de Documentación](README.md)

Todo lo que Atlas Evolution supervisa en tu instalación de Hermes, la memoria del gateway, el estado post-actualización y el servidor Linux — sin invocar al agente ni consumir tokens.

## 1. Vista de Flota, Memoria del Gateway y Deriva Post-Actualización (`0.14.0–0.14.2`)

Ejecuta `hermes -p default evolution fleet` (`fleet check` para actualizar al instante) o abre **Evolution → Fleet**:

![Salida en terminal de hermes evolution fleet en v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-fleet-en.png)

- **Matriz de perfiles:** Versión, modo (`Auto` / `Assist` / `Manual` / `config unread` / `off`), antigüedad de la última pasada (marca retrasos), lecciones activas/pendientes, fallos 7d, turnos 7d (y lentos) y acciones automáticas 7d.
- **Memoria del gateway vs. presupuesto de caché (`gateway_memory.py`):** Compara `/proc/<pid>/status` (`VmRSS`, `RssAnon`), `MemoryHigh` / `MemoryMax` / `MemoryPeak` de systemd y cgroup v2 con el presupuesto `agent_cache` de Hermes — sugiriendo ajustes exactos cuando los picos expulsan conversaciones activas.
- **Deriva post-actualización (`drift.py`):**
  - **Overlays obsoletos:** Detecta módulos Python cargados fuera del árbol de Hermes (`runtime-overlays.json`) cuyo archivo original cambió en la nueva versión.
  - **Pines SHA-256 de generadores (`overlay_pins`):** Lee (jamás ejecuta) scripts generadores (`EXPECTED = "<sha256>"`) y avisa cuando el archivo de Hermes ya no coincide con el hash fijado.
  - **Stashes estacionados y plugins desactivados:** Muestra cambios locales guardados en stash por `hermes update` (`update_receipts/`) y plugins apagados durante la actualización.
  - **Deriva de procedencia de plugins (`drift_plugin_provenance`, novedad en `0.14.2`):** Lee recibos `plugin-check` y alerta cuando la carpeta de un plugin perdió su `.git`, evitando que `plugins update` lo omita en silencio.
- **Avisos de Hermes en los logs (`logsignals.py`):** Resume advertencias de `logs/agent.log` en conteos y picos claros (backups pre-actualización incompletos, bloqueos del bucle de eventos, puertos del navegador rechazados, denegaciones seguras de `tools.override`, ejecución como root y la carrera conocida `#94736` en SQLite).

## 2. Salud de Hermes y Doctor Diario Offline

![Pestaña Health en v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-health-en.png)

| Comprobación | Fuente | Alerta cuando |
|---|---|---|
| **Gateway** | `gateway_state.json`, `state/gateway.heartbeat`, `gateway.pid`, `/proc/locks`, systemd | Latido > 3 min, proceso caído, Python de `ExecStart` eliminado (`gateway_program_deleted`) o RSS > 2× mediana semanal (y > 512 MB). |
| **Base de sesiones** | `state.db` (`mode=ro`), `state.db-wal` | Ilegible, falla `PRAGMA quick_check` semanal o WAL > `64 MB`. |
| **Disco y carpetas** | `statvfs`, subcarpetas del perfil (sin tocar `.env` ni `auth.json`) | `< 1 GB` libre (`< 256 MB` crítico), se llena en `< 14` días o una carpeta creció `>= 1 GB` y `>= 50%` en 7d. |
| **RAM, Swap y Carga** | `/proc/meminfo`, loadavg | `< 10%` de RAM libre, `> 80%` de swap en uso o carga 15m `> 2×` CPUs. |
| **Herramientas (`pm gc`)** | `tools/facts.json`, `/proc/*/exe`, unidades systemd | `>= 300 MB` sin uso (bloquea GC si algún servicio o proceso activo aún ejecuta desde una carpeta antigua). |
| **`hermes doctor` offline** | Proceso aislado `python -I` 1×/día por perfil activo | Omite red/SSH/contenedores, aplica límite de `120 s` y piso de `600 MB` de RAM libre, convirtiendo hallazgos en propuestas claras. |

### Reparación del Servicio del Gateway (`care fix-gateway`)

Cuando una actualización de Hermes sustituye su Python integrado y systemd falla con `status=203/EXEC`:

```bash
hermes -p default evolution care fix-gateway   # guarda copia .atlas-<hora>-<rand>.bak, actualiza Exec*, recarga e inicia
hermes -p default evolution care undo-gateway  # restaura la unidad anterior desde <raíz>/evolution/gateway-repair.json
```

Se niega por seguridad si cualquier gateway de este `HERMES_HOME` está corriendo, arrancando o parando. En Modo `Auto`, repara servicios de usuario caídos como máximo una vez al día.

## 3. Actualización Segura del Sistema Operativo (`system`)

Para **Ubuntu y Debian (`apt`)**, ejecutada manualmente como `root` en tu propia terminal (nunca por el agente ni en Modo Auto):

```bash
hermes -p default evolution system check                   # solo lectura: paquetes, seguridad, reinicio, bloqueos y holds
hermes -p default evolution system plan                    # apt-get update + simulación en seco
hermes -p default evolution system upgrade --exclude nginx # actualización en unidad systemd aislada con copia de /etc
hermes -p default evolution system repair                  # recupera dpkg interrumpido y libera holds tras corte eléctrico
hermes -p default evolution system report                  # muestra el último informe y comandos de reversión de versión
```

Garantías de seguridad:
1. Rechaza actuar si otro bloqueo `apt`/`dpkg` está activo o si el perfil/plugin pertenece a un usuario no-root.
2. Guarda listas de paquetes y copia `0600` de `/etc` en `/var/lib/hermes-atlas-evolution/system/<run>/` (`0700`, fuera de los backups de Hermes, últimas 5 ejecuciones).
3. Corre dentro de una unidad systemd propia (`hermes-evolution-os-upgrade-<run>`) con `--force-confold` y `NEEDRESTART_MODE=l` (una caída de SSH jamás corrompe `dpkg`) y verifica todos los servicios al terminar.
