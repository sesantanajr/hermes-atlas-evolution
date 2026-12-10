# Ciclo de Evolución y Referencia

[English](../en-US/evolution-loop.md) · [Português (Brasil)](../pt-BR/evolution-loop.md) · **Español** · [Inicio de Documentación](README.md)

Cómo Atlas Evolution observa Hermes (`0.23.1` – `1.0.0+`), rastrea recuperaciones causales, convierte errores recurrentes en lecciones medidas seguras para la caché de prompt, calcula el **Índice de Evolución** (`0–100`) en 5 partes y expone todos los comandos y ajustes.

## 1. Arquitectura Causal de Extremo a Extremo

```mermaid
flowchart LR
    A["Hooks de Hermes + Backfill 14d"] --> B["Firmas Limpias y Recuperaciones Causales"]
    B --> C["14 Plantillas Concisas"]
    B -.-> D["Reflector (<= 6/día, Prioridad Causal)"]
    C --> E["Manual Determinista (Ordenado por ID)"]
    D -.->|"Cuarentena"| E
    E --> F["Prompt Seguro para Caché y Pistas Cooperativas"]
    B --> G["Evaluación Poisson / Provisional e Índice 5 Partes"]
    H["Doctor 1.0 Offline, Deriva y AST de 51 Hooks"] --> I["Propuestas y Acciones Auto Reversibles"]
    G --> I
```

1. **Señales limpias y causales (`signals.py`, `experience.py`):**
   - Los fallos de herramientas se reducen en memoria a `(herramienta, clase_de_fallo, pista_breve_filtrada)` en 22 clases. El texto de conversaciones, prompts y argumentos crudos jamás se almacena.
   - El código de salida `1` benigno de `grep`/`egrep`/`fgrep`/`rg`/`diff`/`cmp` ("sin coincidencias" / "archivos distintos") se descarta como error (salidas `>= 2` sí cuentan), las pistas `command_failed` incluyen el programa CLI real (`git_exit_128`, `rg_exit_2`) y `manage_connections` se excluye de cuellos de botella de latencia.
   - **Recuperación causal en el mismo turno (`recovery_daily`):** Cuando una llamada fallida va seguida en el mismo turno por una llamada exitosa a la misma herramienta, `TurnTracker` registra `(firma, herramienta, programa_exitoso)` para que el reflector priorice fallos que el agente ya descubrió cómo resolver.
2. **Derivación de lecciones y estabilidad de caché de prompt (`lessons.py`):**
   - Cuando una firma se repite `>= 3` veces en `>= 2` sesiones o días (`MIN_OCCURRENCES = 3`), una plantilla integrada genera una lección concisa (`<= 240` caracteres) de una frase (`active` en `lessons: auto` tras 2 impactos en tus propios turnos; `candidate` en `suggest`). Los plugins reescritores instalados (`atlas-rtk`, `rtk-rewrite`) suprimen falsas lecciones `missing_dependency` sobre sus binarios, y `approval_refused` jamás se convierte en lección.
   - **Orden determinista seguro para caché:** Tras elegir el top-K por evidencia, tanto el manual del prompt como las lecciones privadas en DMs se ordenan por `lesson.id`, evitando invalidar el prefijo de `prompt_caching.cache_ttl: auto` cuando empatan contadores.
3. **Reflector (`reflector.py`):** Para fallos sin plantilla del propietario (priorizando los recuperados causalmente), la tarea auxiliar `evolution_reflector` redacta una lección validada en JSON a partir de un fragmento redactado de `<= 300` caracteres (`<= 6`/día por defecto). Los borradores del reflector y del agente **permanecen siempre en cuarentena** hasta que los apruebes.
4. **Medición estadística y provisional (`lessons.py`):** Medida desde el instante exacto de la primera lectura (`lesson_measure.first_shown`), indicando explícitamente la unidad `basis` (`failures_per_call` vs `failures_per_day`):
   - **Efectiva (`helps`):** La línea base predice `>= 3,0` fallos tras la exposición y los fallos observados caen con Poisson unilateral `p < 0,10`.
   - **Medición provisional en vivo (`0.14.3`):** `evaluate()` persiste `rate_before`, `rate_after` y `basis` incluso mientras `verdict` es `None`. Las lecciones activas leídas durante `>= 3` días que reducen la tasa de fallo en `>= 50%` muestran progreso `measuring (...)` y aportan peso `0,5` al Índice de Evolución (con tope `85` hasta que al menos una lección sea formalmente `effective`).
   - **Ineficaz (`retired` en `auto`):** La tasa observada se mantiene `>= 90%` de una línea base positiva en `>= 3` fallos, o la herramienta queda sin uso durante 30 días.
5. **Contradicciones de memoria, skills estratificadas y confusión (`memory_care.py`, `skill_health.py`, `experiments.py`):**
   - `memory_care.review` marca contradicciones numéricas de un solo valor (`conflict`, solo consultivo, sin borrado automático) y consulta el escáner `_scan_memory_content` de Hermes 1.0 al restaurar copias (`unsafe_content`).
   - `skill_outcomes` estratifica el impacto de skills sobre turnos con herramientas (`with_tools`) para no penalizar skills operativas por turnos conversacionales.
   - `experiments` marca ráfagas de `>= 5` cambios simultáneos como `confounded`, rebajando propuestas `config_review` a riesgo `low`.

![Pestaña Lessons en v0.14.3 con insignias limpias de herramientas y efectos medidos por llamada](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-lessons-en.png)

## 2. El Índice de Evolución (`0–100`)

Calculado por perfil y día (`evolution_index.py`) cuando al menos 2 partes alcanzan muestra mínima de 7 días, y mostrado con barras visuales de sus 5 partes en **Overview**:

| Componente | Peso por Defecto | Qué mide | Muestra mínima (7d) |
|---|---:|---|---|
| `tools` | `30%` | Proporción de llamadas a herramientas sin error (`tool_daily`). | `40` llamadas |
| `turns` | `25%` | Turnos interactivos completados y no lentos (`turn_daily`). | `20` turnos |
| `you` | `20%` | Qué tan poco tuvo que corregir o repetir preguntas el propietario (`feedback_daily`). | `20` turnos interactivos |
| `lessons` | `10%` | Lecciones efectivas (`1,0`) + cortes provisionales `>= 50%` en 3d (`0,5`). | `1,0` peso combinado |
| `health` | `15%` | Gateway, integridad SQLite WAL, disco/memoria/swap y salud del servidor. | Lectura activa de salud |

Cuando la puntuación varía, `insights.py` atribuye la variación exacta por componente, señala picos del día y prioriza hasta **3 acciones de mayor impacto**.

## 3. Modos y Acciones Automáticas

| Acción | Manual | Asistido *(por defecto)* | Auto *(opcional)* | Deshacer |
|---|---|---|---|---|
| Medir, puntuar, detectar deriva y proponer | Sí | Sí | Sí | — |
| Eliminar línea idéntica duplicada en `MEMORY.md` y `USER.md` | Propuesta | **Automático** | **Automático** | Restaura copia verificada desde `memory-backups/` |
| Señalar contradicción numérica en memoria (`conflict`) | Consultivo | Consultivo | Consultivo *(jamás borra solo)* | Edición manual en pantalla 8 o archivo |
| Retirar lecciones derivadas ineficaces / sin uso | Propuesta | Propuesta | **Automático** | `evolution lessons approve <id>` |
| Ofrecer lecciones probadas a perfiles hermanos | Exportar manual | Exportar manual | **Automático** *(llega en espera)* | `evolution lessons retire <id>` |
| Bloquear skill reescrita `>= 3` veces en 7d por el curador | Propuesta | Propuesta | **Automático** *(<= 3/pasada)* | `hermes -p <perfil> curator unlock <skill>` |
| Mover carpeta fallida `plugins/.install-*` a papelera (30d) | Propuesta | Propuesta | **Automático** | `evolution decisions undo <id>` |
| Reparar ruta Python muerta del servicio systemd del gateway | `care fix-gateway` | `care fix-gateway` | **Automático** *(<= 1/día, si muerto)* | `evolution care undo-gateway` |
| Instalar plugin por catálogo en perfil activo | `update --install-missing` | Propuesta | **Automático** *(líder de catálogo)* | `evolution decisions undo <id>` |
| Liberar herramientas antiguas (`hermes pm gc`, `>= 300 MB`) | `care gc` | Propuesta | **Automático** *(<= 1/sem, sin uso)* | Hermes las descarga de nuevo bajo demanda |
| Desactivar/eliminar/actualizar plugins, archivar skills, `apt` | **Solo propietario** | **Solo propietario** | **Solo propietario** | Impreso en cada propuesta |

![Pestaña Proposals en v0.14.3 con filtro instantáneo, insignias de riesgo y Apply all](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-proposals-en.png)

## 4. Referencia Completa de CLI

Sintaxis: `hermes -p <perfil> evolution <comando> [--lang en|pt] [--format md|json]`

| Comando | Opciones y comportamiento |
|---|---|
| *(ninguno)*, `menu` | Menú interactivo de 15 pantallas en tu terminal (`status` si no es interactivo o dentro de un agente). |
| `status [--no-learn]` | Atención prioritaria, Índice de Evolución en 5 partes, coste `p50`/`p95` de hooks, salud y perfiles. |
| `report [--days N]` | Resumen de `1–90` días (por defecto `7`) comparado frente a los `N` días previos. |
| `learn [--notify-only]` | Ejecuta una pasada de aprendizaje inmediata (`120 s` de presupuesto para backfill). |
| `lessons list [--status S]` | Lista lecciones (`active`, `candidate`, `quarantined`, `retired`) con `basis` (`failures_per_call` / `failures_per_day`). |
| `lessons review` | Revisa lecciones en espera paso a paso en terminal (`[a]pprove`, `[r]eject`, `[p]ass`, `[q]uit`). |
| `lessons approve <id> \| retire <id>` | Activa una lección en espera o retira una activa (solo terminal del operador). |
| `lessons add "<texto>" [--tool T] [--activate]` | Añade una lección propia de `12–240` caracteres (`quarantined` salvo `--activate`). |
| `lessons export --out F` / `import --from P\|F [--dry-run] [--activate]` | Exporta lecciones probadas o importa desde otro perfil/archivo. |
| `proposals list [--status S]` | Lista propuestas (`open`, `approved`, `rejected`, `done`), mayor riesgo primero. |
| `proposals approve <id> \| reject <id> [--note N]` | Ejecuta comando reversible de Hermes (o muestra comando manual) / descarta por 30 días. |
| `decisions list \| undo <id>` | Muestra el historial de auditoría o deshace la acción `<id>`. |
| `fleet [show \| check]` | Todos los perfiles, memoria del gateway vs. caché, deriva post-actualización y avisos (`check` refresca ya). |
| `fleet auto [status \| on \| off] [--profiles a,b] [--owner suggested]` | Activa Modo Auto en los perfiles vía `hermes config set`, guardando ajustes previos para `off`. |
| `fleet report [--hours N]` / `fleet schedule [--hour H] [--deliver C]` | Resumen de 24h entre perfiles y cron diario `--no-agent`. |
| `environment [show \| scan \| catalog]` | Escaneo de plugins/skills, análisis AST de 51 hooks por resultado y estado del catálogo. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Controles de salud, `doctor --fix` con respaldo, `pm gc` seguro y reparación/deshacer del gateway. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Ejecuta `plugins update` por perfil y alinea pines `--ref` al commit del perfil actual. |
| `system [check \| plan \| upgrade \| repair \| report] [--full] [--exclude pkg]` | Salud `apt`, simulación, actualización aislada por systemd como root y recuperación de `dpkg`. |
| `owner [list \| add <id> \| remove <id> \| add-platform <p> \| remove-platform <p>]` | Inspecciona remitentes de chat e imprime comandos `hermes config set`. |
| `skills` · `experiments` · `usage` · `schedule-digest [--deliver C]` | Rotación del curador, veredictos antes/después (`confounded`), uso/coste estimado y cron semanal escalonado. |

## 5. Referencia de Ajustes

Configurados en `config.yaml` bajo `plugins.entries.hermes-atlas-evolution.settings` o en **Evolution → Settings**:

![Pestaña Settings en v0.14.3 mostrando Mode, fleet_managed y overlay_pins](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/panel-settings-en.png)

| Clave | Tipo y Valor por Defecto | Regla de Confianza y Efecto |
|---|---|---|
| `mode` | `"assist"` (`auto`, `assist`, `manual`) | Solo `manual` se acepta desde `settings.json`; `assist`/`auto` requieren `config.yaml`. |
| `lessons` | `"auto"` (`auto`, `suggest`, `off`) | `auto` activa plantillas tras 2 fallos propios; `suggest` pide aprobación; `off` solo mide. |
| `language` | `"auto"` (`auto`, `en`, `pt`) | Sigue `HERMES_LANGUAGE` / `display.language` / configuración regional cuando es `auto`. |
| `fleet_managed` | `true` (`bool`) | Si es `false`, el líder nunca instala ni limpia restos en este perfil (`settings.json` solo puede apagarlo). |
| `overlay_pins` | `[]` (`list[str]`, máx `8`) | Solo en `config.yaml`. `"<builder.py>\|<guía.md>"` vigilado por SHA-256 tras actualizar Hermes. |
| `owner_sender_ids` | `[]` (`list[str]`) | Solo en `config.yaml`. IDs de remitentes tratados como tú en canales de mensajería. |
| `owner_platforms` | `[]` (`list[str]`) | Solo en `config.yaml`. Plataformas privadas donde todo chat es tuyo (p. ej., `telegram` privado). |
| `reflector` | `true` (`bool`) | Activa borradores vía `ctx.llm` (`evolution_reflector`). Activarlo aplica al reiniciar. |
| `reflector_daily_limit` | `6` (`1–50`) | Valores superiores a `6` solo se aceptan desde `config.yaml`. |
| `autopilot_minutes` | `60` (`0` o `15–1440`) | Intervalo de pasadas automáticas (`0` = solo `evolution learn` manual). |
| `runtime_guard` | `true` (`bool`) | Solo `config.yaml` puede desactivarlo. Bloquea comandos destructivos contra gateway/Hermes/plugin. |
| `tool_hints` | `false` (`bool`) | Solo `config.yaml` puede activarlo. Añade pistas en errores (con cesión cooperativa a plugins posteriores). |
| `agent_tools` | `false` (`bool`) | Solo `config.yaml` puede activarlo. Registra `hermes_atlas_evolution_lessons` para el agente. |
| `feedback_signals` | `true` (`bool`) | Cuenta correcciones, preguntas repetidas y agradecimientos únicamente como números. |
| `slow_turn_seconds` | `60` (`5–3600`) | Umbral en segundos para contabilizar un turno como lento. |
