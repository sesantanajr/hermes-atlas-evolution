# Integración con Hermes y Diseño Cero-Conflicto

[English](../en-US/hermes-integration.md) · [Português (Brasil)](../pt-BR/hermes-integration.md) · **Español** · [Inicio de Documentación](README.md)

Referencia técnica sobre cómo Atlas Evolution `0.14.3` se integra con **Hermes Agent `0.23.1` – `1.0.0+` ("The Olympus Release")**, garantiza hooks no bloqueantes sub-milisegundo, conserva el linaje de sesiones en el gateway multiplex y elimina conflictos entre plugins.

## 1. Coexistencia Cero-Conflicto entre Plugins (`0.14.3`)

Hermes ejecuta `transform_tool_result` en orden de carga (`requires_plugins` y luego orden alfabético) y **conserva únicamente la primera mutación distinta de `None`** (junto con los hooks `FIRST_WINS` `transform_api_error_classification` y `pre_verify` en Hermes 1.0). Atlas Evolution `0.14.3` garantiza cero conflictos tanto en tiempo de ejecución como en el análisis estático:

```mermaid
sequenceDiagram
    participant T as Herramienta Fallida
    participant AE as Atlas Evolution (with_lesson)
    participant LP as Plugin Posterior (transform_tool_result)
    participant LLM as Siguiente pre_llm_call

    T->>AE: status in ("error", "blocked") y no {"success": true}
    alt Plugin posterior activo también transforma errores en esa herramienta (precargado)
        AE-->>LP: return None (cede el turno en ~0 ms!)
        LP-->>LLM: Mutación del plugin posterior intacta
        AE->>LLM: Entrega la pista de forma aditiva en pre_llm_call
    else Ningún plugin posterior transforma errores en esa herramienta
        AE-->>LLM: Añade pista concisa de 1 línea una vez por sesión
    end
```

### Analizador AST Estático de 51 Hooks (`environment.py`, `radar.py`, `knowledge/`)
`environment.code_hooks()` analiza hasta `4 MB` de los archivos `.py` de cada plugin hermano mediante `ast` de Python (jamás importa ni ejecuta código):
- **Los 51 hooks de Hermes 1.0 y registro por palabra clave:** Reconoce `ctx.register_hook` posicional y por nombre (`hook_name=..., handler=...`), desenvuelve wrappers (`measured("transform_tool_result", plugin.with_lesson)`) y rastrea parámetros reales de herramienta (`_tool_vars_of`).
- **Disyunción por resultado (`ok` vs `error`) y `BoolOp`:** Reconoce guardas `BoolOp(Or/And)` (`tool_name == "a" or tool_name == "b"`), cadenas `elif` aplanadas, ramas de preprocesamiento sin falso estrechamiento de ámbito y separación entre manejadores de solo éxito y solo error — logrando **cero falsos positivos** con `atlas-token-cache`, `atlas-rtk`, `atlas-jev-research`, `security-guidance`, `skill-retrieval` y `agentmemory`.
- **Skills Hub, SemVer 2.0 y protección `+local`:** Lee `name:` en el frontmatter de `SKILL.md` para cruzarlo con `.usage.json`, falla en cerrado si `.usage.json` está corrupto, omite skills del Hub (`.hub/lock.json`) y `plan`, compara pre-lanzamientos SemVer 2.0 (`1.0.0-rc.1 < 1.0.0`) y respeta builds parcheados `+local` (`5.0.0+atlas.1`).

![Pestaña Environment en v0.14.3 mostrando controles doctor 1.0 offline, escaneo cero-conflicto y protección de builds +local](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-environment-en.png)

## 2. Presupuestos Sub-Milisegundo, Lotes Optimistas y Linaje Multiplex

Cada callback de hook está envuelto en `selfcost.py` (reloj real + CPU del hilo) y falla en abierto:

| Ruta | Modo SQLite y Presupuesto | Optimización de Latencia y Arquitectura (`0.14.3`) |
|---|---|---|
| Hooks observadores (`post_tool_call`, `post_llm_call`, etc.) | Conexión WAL compartida, **`8 ms`** `busy_timeout` (`3 ms` espera de cerrojo), `PRAGMA synchronous=NORMAL` en Linux/Windows (`FULL` en macOS) | Lotes optimistas sin savepoints (replay con savepoint solo ante fallo), drenaje líder-seguidor y vaciado diferido asíncrono `_drain_soon`. |
| `transform_tool_result` (`with_lesson`) | `HintIndex` en caché (`250 ms` `?mode=ro`) | Precarga asíncrona de `compute_later_transforms()` en `_preload`; cesión conservadora si no se leyó la config — **cero escaneos AST síncronos en turnos**. |
| Prompt (`playbook_section`) y `_owner_lessons` en DMs | URI de solo lectura (`?mode=ro`), **`250 ms`** `busy_timeout` | Caché de `60 s` + revisión `(COUNT(*), MAX(updated))` + orden determinista por `lesson.id` para `prompt_caching.cache_ttl: auto`. |
| `status.build` y `/snapshot` del Panel | Conexión única de solo lectura (`?mode=ro`) | Consultas consolidadas + adopción del `system_check` más reciente del líder + `selfcost.summary` seguro en `readonly=True`. |
| Gateway multiplex, `profile_routes` y `auto_resume` | `_process_lineage` global en proceso + respaldo `mode=ro` en `state.db` | Propaga confianza propietario/tercero entre perfiles trabajadores y reinicios; los turnos `cron`/`subagent` no contaminan `strangers` en rutinas continuadas de Inbox. |

## 3. Panel Web y Protección en Tiempo Real Reforzada

### El Panel Web
`dashboard/` es JavaScript puro sin paso de compilación sobre elementos React de `window.__HERMES_PLUGIN_SDK__` (jamás `innerHTML` ni `eval`), con numeración de secuencia contra respuestas obsoletas al cambiar de pestaña. Las decisiones exigen inicio de sesión verificado por Hermes o concesión de Desktop más la cabecera `X-Atlas-Evolution: 1`.

### La Protección en Tiempo Real (`guard.py`)
`guard.py` inspecciona hasta `20.000` caracteres y `8` niveles anidados de shell/intérprete (`bash -c`, sustituciones de comando anidadas balanceadas, `eval`, `watch`, `find -exec`, `busybox`) en `< 0,7 s`:
- Permite sondas benignas `kill -0` / `kill -s 0` de actividad mientras bloquea señales letales hacia PIDs del gateway/Hermes.
- Inspecciona invocaciones de intérpretes inline (`python -c`, `node -e`, `ruby -e`, `perl -e`) frente a señales letales `os.kill` / `os.killpg` / `process.kill` y borrados en rutas protegidas (`shutil.rmtree`, `os.remove`, `os.unlink`, `Path.unlink`, `fs.rmSync`).
- Bloquea subcomandos mutables `hermes evolution` / `python -m hermes_atlas_evolution` invocados por el agente (`approve`, `retire`, `apply`, `undo`, `auto`, `fix`, `upgrade`, `update`, etc.), manteniendo abiertas las consultas de solo lectura (`status`, `report`, `lessons list`).
- Se omite automáticamente bajo `plugins.isolation: host` (mostrado mediante la píldora `Runtime guard off (plugin host)`) para que una caída del host aislado jamás bloquee herramientas.

### Qué Lee el Plugin
Todos los archivos externos de Hermes (`config.yaml` con respaldo `yaml_lite`, `state.db` vía `?mode=ro`, `logs/agent.log`, `logs/update_receipts/`, `memories/`, `skills/`, `plugins/`, `cron/jobs.json`, `tools/facts.json`, `overlay_pins`) se abren en solo lectura con banderas no bloqueantes y límites de tamaño. **`.env`, `*.env` y `auth.json` jamás se tocan.**
