# Solución de Problemas

[English](../en-US/troubleshooting.md) · [Português (Brasil)](../pt-BR/troubleshooting.md) · **Español** · [Inicio de Documentación](README.md)

Empieza con `hermes -p <perfil> evolution status` o `hermes -p default evolution fleet` — ambos muestran primero los problemas activos junto con el comando exacto para resolverlos.

## Gateway y Actualizaciones

### El gateway falla tras actualizar Hermes (`status=203/EXEC` o `gateway_program_deleted`)
- **Causa:** Hermes reemplazó su intérprete de Python integrado mientras `hermes-gateway.service` sigue apuntando `ExecStart` a la ruta eliminada.
- **Solución:**
  ```bash
  hermes -p default evolution care fix-gateway
  # Deshacer si alguna vez lo necesitas:
  hermes -p default evolution care undo-gateway
  ```
  *(Se niega de forma segura si un gateway de este `HERMES_HOME` está en ejecución; detenlo primero o ejecútalo cuando termine.)*

### `hermes plugins update` dice `Plugin 'hermes-atlas-evolution' is pinned to <sha>`
- **Causa:** Ese perfil se instaló con `--ref <sha-40-hex>`, que Hermes bloquea durante `plugins update` normales.
- **Solución:** Actualiza primero tu perfil líder no fijado (`default`) y luego alinea los perfiles fijados al commit de `default`:
  ```bash
  hermes -p default plugins update hermes-atlas-evolution
  hermes -p default evolution update --all --yes
  ```

### `status` o `fleet` avisa que un gateway en ejecución usa código antiguo del plugin
- **Causa:** `plugins update` actualiza los archivos en disco sin recargar un proceso de gateway ya abierto.
- **Solución:** Ejecuta `hermes gateway restart` una vez cuando esté libre (y reinicia `hermes-dashboard` si ejecutas el dashboard web como servicio separado).

### `fleet` informa `Plugin provenance drift` (`drift_plugin_provenance`)
- **Causa:** La carpeta `<perfil>/plugins/<nombre>` perdió su directorio `.git`, por lo que `hermes plugins update` la omite.
- **Solución:** Revisa `hermes -p <perfil> plugins list` y reinstala ese plugin desde su fuente original cuando quieras recibir actualizaciones de nuevo.

---

## Panel Web, Permisos y Guardián

### El panel muestra `Read-only` o `(text hidden: read it in your terminal)`
- **Causa:** El dashboard no tiene autenticación configurada (o se abrió con `HERMES_DASHBOARD_SESSION_TOKEN`). Como cualquier proceso local — incluido el terminal del agente — puede leer un dashboard local abierto, el texto privado y las acciones de escritura permanecen bloqueados.
- **Solución:** Activa el inicio de sesión del dashboard (`hermes dashboard` / `dashboard.public_url`) o decide en tu propio terminal con `hermes -p <perfil> evolution`.

### El comando se niega a ejecutarse en "el terminal de un agente" (o el guardián bloquea `hermes evolution`)
- **Causa:** Las decisiones del operador (`approve`, `retire`, `apply`, `undo`, `fleet auto`, `owner`, `update`, `care fix`, `system`) comprueban `HERMES_SESSION_ID`, `ATLAS_EVOLUTION_AGENT`, ancestros en `/proc` y cgroups del gateway — y en `0.14.3` el guardián también bloquea subcomandos mutables `hermes evolution` directamente en `pre_tool_call` (manteniendo abiertos `status`, `report` y `lessons list`).
- **Solución:** Ejecuta los comandos de cambio directamente desde tu propia sesión SSH / terminal local.

### Al restaurar memoria aparece bloqueo del escáner de amenazas de Hermes (`unsafe_content`)
- **Causa:** En `0.14.3`, `memory_care.restore` verifica las entradas restauradas con `_scan_memory_content` de Hermes 1.0 para que textos maliciosos en copias antiguas jamás regresen a `MEMORY.md`.
- **Solución:** Revisa manualmente el respaldo en `<perfil>/evolution/memory-backups/` y conserva solo hechos limpios.

### Un ajuste modificado en `settings.json` fue ignorado
- **Causa:** Las claves que amplían confianza (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_sender_ids`, `owner_platforms`, `reflector_daily_limit > 6`, `overlay_pins`) se leen **únicamente** desde `config.yaml` de Hermes, ya que las herramientas de archivo del agente pueden escribir en `<perfil>/evolution/settings.json`.
- **Solución:** Configúralas con `hermes -p <perfil> config set plugins.entries.hermes-atlas-evolution.settings.<clave> <valor>` y ejecuta `hermes gateway restart` para las claves registradas al inicio (`runtime_guard`, `tool_hints`, activar `agent_tools` o `reflector`).

### `fleet` o `status` muestra `config unread` (`config.yaml` no se leyó)
- **Causa:** `0.14.3` incluye un respaldo YAML en la biblioteca estándar (`yaml_lite.py`) cuando falta `PyYAML`, por lo que `config unread` indica un error de sintaxis YAML o de permisos en `config.yaml`. El plugin pasa a modo `Manual` por seguridad.
- **Solución:** Valida `config.yaml` con `hermes -p <perfil> doctor` o `hermes -p <perfil> config check`.

---

## Puntuaciones y Desinstalación

### El Índice de Evolución muestra `not yet` / `needs a few days of use`
- **Causa:** Al menos 2 subpuntuaciones deben alcanzar su muestra mínima de 7 días (p. ej., `>= 40` llamadas a herramientas y `>= 20` turnos).
- **Solución:** El uso normal lo completa automáticamente; consulta los conteos brutos con `hermes -p <perfil> evolution status --format json`.

### Desinstalación limpia
```bash
hermes -p <perfil> plugins remove hermes-atlas-evolution
hermes gateway restart
```
Los datos en `<perfil>/evolution/` se conservan hasta que borres esa carpeta manualmente; el Modo Auto recuerda los perfiles desinstalados y jamás vuelve a instalarse allí por su cuenta.

¿Sigues con dudas? Abre un [issue](https://github.com/sesantanajr/hermes-atlas-evolution/issues) adjuntando `hermes -p <perfil> evolution status --format json` (no contiene texto de conversaciones).
