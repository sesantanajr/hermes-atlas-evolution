# Integración con Hermes y Diseño Cero-Conflicto

[English](../en-US/hermes-integration.md) · [Português (Brasil)](../pt-BR/hermes-integration.md) · **Español** · [Inicio de Documentación](README.md)

Referencia técnica de cómo Atlas Evolution se integra con Hermes Agent `>= 0.23.1`, garantiza hooks sub-milisegundo sin bloqueos y elimina colisiones entre plugins.

## 1. Coexistencia Cero-Conflicto entre Plugins (`0.14.2`)

Hermes ejecuta los callbacks `transform_tool_result` en orden de carga (`requires_plugins` y luego orden alfabético) y **conserva únicamente la primera mutación distinta de `None`**. En `0.14.2`, Atlas Evolution elimina conflictos tanto en ejecución como en el análisis estático:

```mermaid
sequenceDiagram
    participant T as Herramienta con Fallo
    participant AE as Atlas Evolution (with_lesson)
    participant LP as Plugin Posterior (transform_tool_result)
    participant LLM as Siguiente pre_llm_call

    T->>AE: status in ("error", "blocked") y no {"success": true}
    alt Otro plugin activo cargado después también transforma errores en esta herramienta
        AE-->>LP: return None (¡cede el turno de transformación!)
        LP-->>LLM: Mutación del plugin posterior conservada intacta
        AE->>LLM: Entrega la pista de lección de forma aditiva en pre_llm_call
    else Ningún plugin posterior transforma errores en esta herramienta
        AE-->>LLM: Añade pista breve de 1 línea una vez por sesión
    end
```

### Escáner Estático AST por Resultado y Predicados (`environment.py`, `radar.py`)
`environment.code_hooks()` analiza hasta `4 MB` de los archivos `.py` de cada plugin mediante `ast` (jamás importa ni ejecuta código de terceros):
- **Desenvoltura de wrappers:** Sigue envoltorios como `measured("transform_tool_result", plugin.with_lesson)` y delegaciones `self.<helper>(tool_name)` / funciones auxiliares del módulo.
- **Disyunción de resultados (`ok` vs `error`):** Distingue callbacks exclusivos de éxito (`status not in OK_SET`, `payload.get("success") is not True`, descarte de `"error" in parsed` → `outcomes = "ok"`) frente a manejadores exclusivos de error (`outcomes = "error"`). Un plugin de solo éxito (enriquecedores de citas, cachés de lectura, avisos de seguridad en escritura) tiene **cero solapamiento** con pistas de solo fallo.
- **Predicados regex y conjuntos compuestos:** Evalúa constantes `frozenset`/`set`/`tuple` y expresiones `re.compile(...)` de permiso/veto (`VERBOS_LEITURA`, `VETO_EFEITO`) entre múltiples funciones auxiliares, eliminando falsos avisos de riesgo alto entre cachés de lectura y escáneres de escritura.
- **Protección de builds parcheados (`+local`):** Versiones con identificador SemVer / PEP 440 `+local` (p. ej. `0.8.0+atlas.1`) o checkouts por enlace simbólico quedan excluidos de propuestas de sobrescritura del catálogo.

![Pestaña Environment en v0.14.2 mostrando doctor por perfil, plugins de usuario vs integrados y detección real de solapamiento](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-environment-en.png)

## 2. Presupuestos SQLite, Modo Solo Lectura y Seguridad Multiperfil

Cada callback está instrumentado en `selfcost.py` (tiempo real + CPU del hilo) y falla abierto (`fail-open`):

| Ruta | Modo y Timeout SQLite | Optimización en `0.14.2` |
|---|---|---|
| Hooks observadores (`post_tool_call`, `post_llm_call`, etc.) | Conexión WAL compartida, **`35 ms`** `busy_timeout`, vaciado en cola | Nunca bloquea un turno; `WAL` inicializado una sola vez por `(db_path, pid)`. |
| Prompt de sistema (`playbook_section`) y `HintIndex` | URI de solo lectura (`?mode=ro`), **`250 ms`** `busy_timeout` | Caché de `60 s` + revisión `(COUNT(*), MAX(updated))` evita subconsultas si nada cambió. |
| Comandos CLI y Panel Web | WAL lectura/escritura, **`5.000 ms`** `busy_timeout` | `p50`/`p95` del gateway caliente aislados de ejecuciones frías puntuales en la CLI. |
| Gateway multiperfil (`secret_scope`) | Guardia ante `ScopeSwitchRefused` | `_read_hermes_config` verifica que `get_config_path()` pertenezca a `self.home` antes de `load_config_readonly()`. |

## 3. Hooks Registrados, Panel Web y Protección en Tiempo Real

- **Hooks (`plugin.yaml`):** `pre_tool_call` (Protección en tiempo real; omitido automáticamente bajo `plugins.isolation: host` para que un host caído nunca bloquee herramientas), `post_tool_call`, `transform_tool_result` (solo con `tool_hints: true` y `lessons != "off"`), `pre_llm_call`, `post_llm_call`, `post_api_request`, `api_request_error`, `post_auxiliary_call`, `on_session_end`, `on_session_finalize`, `on_session_reset`, `on_session_delete`, `on_skill_lifecycle`, `subagent_start`, `post_compaction`, `on_kanban_dispatch_tick`.
- **Panel Web (`dashboard/`):** JavaScript puro sin compilación sobre elementos React de `window.__HERMES_PLUGIN_SDK__` (jamás usa `innerHTML` ni `eval`). Las decisiones exigen login verificado por Hermes o credencial de Desktop más cabecera `X-Atlas-Evolution: 1`.
- **Protección en Tiempo Real (`guard.py`):** Inspecciona hasta `20.000` caracteres y `8` niveles anidados (`bash -c`, `$()`, `eval`, `watch`, `find -exec`, `python -c`, `busybox`) en `< 0,7 s`, vetando comandos que detendrían/matarían el gateway, borrarían Hermes/Python/perfil o alterarían `hermes-atlas-evolution`.
