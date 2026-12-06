# Solución de Problemas

[English](../en-US/troubleshooting.md) · [Português (Brasil)](../pt-BR/troubleshooting.md) · **Español** · [Inicio de Documentación](README.md)

Empieza siempre con `hermes -p <perfil> evolution status` o `hermes -p default evolution fleet` — ambos muestran arriba lo que requiere atención junto con el comando exacto para resolverlo.

## Gateway y Actualizaciones

### El gateway no arranca tras actualizar Hermes (`status=203/EXEC` o `gateway_program_deleted`)
- **Causa:** Hermes sustituyó su intérprete de Python interno mientras `hermes-gateway.service` sigue apuntando `ExecStart` a la ruta eliminada.
- **Solución:**
  ```bash
  hermes -p default evolution care fix-gateway
  # Para deshacer si alguna vez lo necesitas:
  hermes -p default evolution care undo-gateway
  ```
  *(Por seguridad se niega a actuar mientras haya un gateway de este `HERMES_HOME` activo; detenlo primero o ejecútalo cuando esté parado.)*

### `hermes plugins update` responde `Plugin 'hermes-atlas-evolution' is pinned to <sha>`
- **Causa:** Ese perfil se instaló con `--ref <sha-40-hex>`, por lo que Hermes bloquea actualizaciones ordinarias sobre copias fijadas.
- **Solución:** Actualiza primero tu perfil líder no fijado (`default`) y luego alinea los perfiles fijados a su commit:
  ```bash
  hermes -p default plugins update hermes-atlas-evolution
  hermes -p default evolution update --all --yes
  ```

### `status` o `fleet` avisa de que el gateway en ejecución usa código antiguo
- **Causa:** `plugins update` en CLI reemplaza los archivos en disco sin recargar un proceso de gateway ya iniciado.
- **Solución:** Ejecuta `hermes gateway restart` una vez cuando esté libre (y reinicia `hermes-dashboard` si ejecutas el panel web como servicio independiente).

### `fleet` reporta `Deriva de procedencia de plugin` (`drift_plugin_provenance`)
- **Causa:** La carpeta del plugin en `<perfil>/plugins/<nombre>` perdió su directorio `.git`, por lo que `hermes plugins update` lo omite.
- **Solución:** Revisa `hermes -p <perfil> plugins list` y reinstala ese plugin desde su origen cuando quieras volver a recibir actualizaciones.

---

## Panel Web, Permisos y Protección

### El panel muestra `Read-only` o `(text hidden: read it in your terminal)`
- **Causa:** El dashboard no tiene login configurado (o se abrió mediante `HERMES_DASHBOARD_SESSION_TOKEN`). Como cualquier proceso local — incluida la terminal del propio agente — puede leer un dashboard local sin login, los textos escritos de lecciones y las acciones de escritura permanecen bloqueados.
- **Solución:** Activa la autenticación del dashboard (`dashboard.public_url` / login) o decide desde tu propia terminal con `hermes -p <perfil> evolution`.

### Un comando se niega a ejecutarse en "la terminal de un agente"
- **Causa:** Las aprobaciones, deshacer, `owner`, `update` y comandos del sistema comprueban `HERMES_SESSION_ID`, `ATLAS_EVOLUTION_AGENT`, el árbol de procesos padre y los cgroups del gateway (`/proc`) para impedir que un agente apruebe sus propias propuestas.
- **Solución:** Ejecuta el comando directamente en tu propia sesión SSH o terminal local.

### Un ajuste guardado en `settings.json` fue ignorado
- **Causa:** Las claves que amplían confianza o permisos (`mode` != `manual`, `runtime_guard: false`, `tool_hints: true`, `agent_tools: true`, `owner_sender_ids`, `owner_platforms`, `reflector_daily_limit > 6`, `overlay_pins`) solo cuentan desde `config.yaml` de Hermes, ya que las herramientas de archivos del agente pueden escribir en `<perfil>/evolution/settings.json`.
- **Solución:** Configúralas con `hermes -p <perfil> config set plugins.entries.hermes-atlas-evolution.settings.<clave> <valor>` y ejecuta `hermes gateway restart` para claves de registro de hooks (`runtime_guard`, `tool_hints`, encender `agent_tools` o `reflector`).

### `fleet` o `status` muestra `config unread` (`config.yaml` no leído)
- **Causa:** Ejecución autónoma `python -m hermes_atlas_evolution` con un intérprete de Python sin `PyYAML`, o error de sintaxis en `config.yaml`. El plugin pasa a modo `Manual` por seguridad.
- **Solución:** Ejecuta mediante `hermes -p <perfil> evolution …` (usa el Python de Hermes con `PyYAML`) o comprueba el archivo con `hermes -p <perfil> config check`.

---

## Puntuación y Desinstalación

### El Índice de Evolución muestra `not yet` / `needs a few days of use`
- **Causa:** Al menos 2 subpuntuaciones deben alcanzar su muestra mínima de 7 días (p. ej. `>= 40` llamadas de herramientas y `>= 20` turnos).
- **Solución:** El uso habitual lo completará automáticamente; consulta los conteos actuales con `hermes -p <perfil> evolution status --format json`.

### Desinstalar por completo
```bash
hermes -p <perfil> plugins remove hermes-atlas-evolution
hermes gateway restart
```
Los datos en `<perfil>/evolution/` se conservan hasta que borres esa carpeta manualmente; el Modo Auto recuerda dónde estuvo el plugin y jamás vuelve a instalarlo allí por sí solo.

¿Sigues con dudas? Abre un [issue](https://github.com/sesantanajr/hermes-atlas-evolution/issues) adjuntando `hermes -p <perfil> evolution status --format json` (no contiene ningún texto de conversación).
