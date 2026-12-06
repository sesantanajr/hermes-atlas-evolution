# Ciclo de Evolución y Referencia

[English](../en-US/evolution-loop.md) · [Português (Brasil)](../pt-BR/evolution-loop.md) · **Español** · [Inicio de Documentación](README.md)

Cómo Atlas Evolution observa Hermes, convierte fallos recurrentes en lecciones medidas, calcula el **Índice de Evolución (`0–100`)** y expone cada comando y ajuste.

## 1. Arquitectura de Extremo a Extremo

```mermaid
flowchart LR
    A["Hooks de Hermes + Historial 14d"] --> B["Firmas de Fallo y Contadores Diarios"]
    B --> C["14 Plantillas Integradas"]
    B -.-> D["Reflector (<= 6/día, Redactado)"]
    C --> E["Playbook (Activas / Candidatas)"]
    D -.->|"Cuarentena"| E
    E --> F["Prompt de Sistema y Pistas Cooperativas"]
    B --> G["Medición Estadística e Índice de Evolución"]
    H["Doctor Offline, Deriva y Análisis AST"] --> I["Propuestas y Cuidado Auto Reversible"]
    G --> I
```

1. **Señales privadas (`signals.py`, `experience.py`):** Las llamadas fallidas se reducen en memoria a `(herramienta, clase_de_fallo, detalle_filtrado)` sobre 22 clases de fallo. Jamás se almacena texto de conversación, prompts ni argumentos crudos.
2. **Derivación de lecciones (`lessons.py`):** Cuando una firma se repite `>= 3` veces en `>= 2` sesiones o días (`MIN_OCCURRENCES = 3`), una plantilla integrada genera una frase breve (`active` en `lessons: auto` tras 2 ocurrencias en tus propios turnos; `candidate` en `suggest`). Los rechazos de aprobación (`approval_refused`) nunca generan lecciones.
3. **Reflector (`reflector.py`):** Para fallos sin plantilla en turnos del propietario, la tarea auxiliar `evolution_reflector` de Hermes redacta una lección validada por JSON a partir de un fragmento limpio de `<= 300` caracteres (`<= 6`/día por defecto, `<= 3`/pasada). Los borradores del reflector y del agente **permanecen siempre en cuarentena** hasta que los apruebes.
4. **Medición estadística (`lessons.py`):** Calculada desde el instante exacto en que el agente lee la lección por primera vez (`lesson_measure.first_shown`):
   - **Efectiva (`helps`):** La línea base predice `>= 3,0` fallos posteriores y los fallos reales bajan con Poisson unilateral `p < 0,10`.
   - **Peso provisional (`0.14.2`):** Lecciones activas mostradas durante `>= 3` días que reducen la tasa de fallo en `>= 50%` aportan peso `0,5` al Índice de Evolución mientras reúnen muestra completa.
   - **Inefectiva (`retired` en `auto`):** La tasa de fallo sigue igual o mayor tras `>= 30` llamadas, o la herramienta lleva 30 días sin usarse.

![Pestaña Lessons en v0.14.2 con filtro instantáneo y reducciones medidas de fallos](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-lessons-en.png)

## 2. El Índice de Evolución (`0–100`)

Se calcula por perfil y día (`evolution_index.py`) en cuanto al menos 2 componentes alcanzan su muestra mínima de 7 días:

| Componente | Peso Base | Qué mide | Muestra mínima (7d) |
|---|---:|---|---|
| `tools` | `30%` | Proporción de llamadas a herramientas sin error (`tool_daily`). | `40` llamadas |
| `turns` | `25%` | Turnos interactivos completados y sin lentitud (`turn_daily`). | `20` turnos |
| `feedback` | `15%` | Correcciones y preguntas repetidas frente a señales positivas tuyas. | `20` turnos tuyos |
| `lessons` | `15%` | Lecciones probadas (`1,0`) + provisionales de 3 días (`0,5`) vs. evaluadas. | `1` lección evaluada/provisional |
| `health` | `15%` | Gateway, integridad WAL de SQLite, sesiones huérfanas, contexto y plugins. | Lectura activa de salud |

Cuando la puntuación cambia, `insights.py` explica exactamente qué componente la movió (`tools 92 → 62 · terminal +147 errors`), detecta picos en el mismo día y ordena hasta **3 pasos prioritarios**.

## 3. Modos y Acciones Automáticas

| Acción | Manual | Asistido *(por defecto)* | Auto *(tú lo activas)* | Cómo deshacer |
|---|---|---|---|---|
| Medir, puntuar, escanear deriva y proponer | Sí | Sí | Sí | — |
| Quitar entrada duplicada exacta entre `MEMORY.md` y `USER.md` | Propuesta | **Automático** | **Automático** | Restaura copia de `memory-backups/` |
| Retirar lecciones derivadas ineficaces / sin uso | Propuesta | Propuesta | **Automático** | `evolution lessons approve <id>` |
| Ofrecer lecciones probadas a otros perfiles | Exportar manual | Exportar manual | **Automático** *(llega esperando)* | `evolution lessons retire <id>` |
| Bloquear skill reescrita `>= 3` veces en 7d por el curador | Propuesta | Propuesta | **Automático** *(<= 3/pasada)* | `hermes -p <perfil> curator unlock <skill>` |
| Mover carpeta fallida `plugins/.install-*` a papelera (30d) | Propuesta | Propuesta | **Automático** | `evolution decisions undo <id>` |
| Reparar ruta Python borrada del servicio systemd de usuario | `care fix-gateway` | `care fix-gateway` | **Automático** *(<= 1/día, parado)* | `evolution care undo-gateway` |
| Instalar plugin desde catálogo en perfil activo sin él | `update --install-missing` | Propuesta | **Automático** *(líder de catálogo)* | `evolution decisions undo <id>` |
| Liberar versiones antiguas de herramientas (`pm gc`, `>= 300 MB`) | `care gc` | Propuesta | **Automático** *(<= 1/sem, libre)* | Hermes vuelve a descargarla si se pide |
| Desactivar/quitar/actualizar plugins, archivar skills, `apt` | **Solo tú** | **Solo tú** | **Solo tú** | Mostrado en cada propuesta |

![Pestaña Proposals en v0.14.2 con filtro instantáneo, etiquetas de riesgo y Apply all](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-proposals-en.png)

## 4. Referencia Completa de Comandos

Sintaxis: `hermes -p <perfil> evolution <comando> [--lang en|pt] [--format md|json]`

| Comando | Opciones y comportamiento |
|---|---|
| *(ninguno)*, `menu` | Menú interactivo de 15 pantallas en tu terminal (en un pipe o shell del agente imprime `status`). |
| `status [--no-learn]` | Atención prioritaria, Índice de evolución y causas, latencia `p50`/`p95` de hooks, salud y perfiles. |
| `report [--days N]` | Resumen de `1–90` días (por defecto `7`) frente al periodo anterior. |
| `learn [--notify-only]` | Ejecuta una pasada de aprendizaje ahora (`120 s` de presupuesto para historial). |
| `lessons list [--status S]` | Lista lecciones (`active`, `candidate`, `quarantined`, `retired`). Oculta textos escritos en shells del agente. |
| `lessons review` | Revisa lecciones pendientes paso a paso en tu terminal (`[a]pprove`, `[r]eject`, `[p]ass`, `[q]uit`). |
| `lessons approve <id> \| retire <id>` | Activa una lección pendiente o retira una activa (solo en tu terminal). |
| `lessons add "<texto>" [--tool T] [--activate]` | Añade una lección propia de `12–240` caracteres (`quarantined` salvo con `--activate`). |
| `lessons export --out F` / `import --from P\|F [--dry-run] [--activate]` | Exporta lecciones probadas o importa desde otro perfil/archivo. |
| `proposals list [--status S]` | Lista propuestas (`open`, `approved`, `rejected`, `done`), mayor riesgo primero. |
| `proposals approve <id> \| reject <id> [--note N]` | Ejecuta el comando reversible de Hermes (o muestra el comando manual) / descarta por 30 días. |
| `decisions list \| undo <id>` | Muestra el historial auditable de decisiones tuyas y de Auto, o deshace `<id>`. |
| `fleet [show \| check]` | Todos los perfiles, memoria del gateway vs. caché, deriva post-actualización y avisos (`check` relee al instante). |
| `fleet auto [status \| on \| off] [--profiles a,b] [--owner suggested]` | Activa Modo Auto en los perfiles vía `hermes config set`, guardando los valores previos para `off`. |
| `fleet report [--hours N]` / `fleet schedule [--hour H] [--deliver C]` | Informe multiperfil de 24h y tarea diaria `--no-agent` en Hermes. |
| `environment [show \| scan \| catalog]` | Auditoría de plugins y skills, análisis AST cero-conflicto por resultado y estado del catálogo. |
| `care [check \| doctor \| pm-doctor \| fix \| gc \| fix-gateway \| undo-gateway]` | Salud de Hermes, `doctor --fix` con respaldo previo, `pm gc` seguro y reparación/deshacer del gateway. |
| `update [--all \| --profiles a,b] [--install-missing] [--list] [--yes]` | Ejecuta `plugins update` por perfil; alinea copias fijadas con `--ref` al commit del perfil actual. |
| `system [check \| plan \| upgrade \| repair \| report] [--full] [--exclude pkg]` | Comprobación, simulación, actualización aislada vía systemd y reparación `dpkg` en Debian/Ubuntu. |
| `owner [list \| add <id> \| remove <id> \| add-platform <p> \| remove-platform <p>]` | Muestra remitentes por canal e imprime comandos `hermes config set`. |
| `skills` · `experiments` · `usage` · `schedule-digest [--deliver C]` | Rotación de skills, veredictos antes/después, uso/coste estimado y cron semanal de lunes (minutos escalonados `01–55` en perfiles con nombre en `0.14.2`). |

## 5. Referencia de Ajustes

En `config.yaml` bajo `plugins.entries.hermes-atlas-evolution.settings` o en **Evolution → Settings**:

![Pestaña Settings en v0.14.2 mostrando Mode, fleet_managed y overlay_pins](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/panel-settings-en.png)

| Clave | Tipo y Valor por Defecto | Regla de Confianza y Efecto |
|---|---|---|
| `mode` | `"assist"` (`auto`, `assist`, `manual`) | En `settings.json` solo vale `manual`; `assist`/`auto` requieren `config.yaml`. |
| `lessons` | `"auto"` (`auto`, `suggest`, `off`) | `auto` activa plantillas fijas tras 2 fallos tuyos; `suggest` pide aprobación; `off` solo mide. |
| `language` | `"auto"` (`auto`, `en`, `pt`) | Sigue `HERMES_LANGUAGE` / `display.language` / locale cuando es `auto`. |
| `fleet_managed` | `true` (`bool`) | `false` impide al perfil líder instalar o mover restos a la papelera aquí (`settings.json` solo apaga). |
| `overlay_pins` | `[]` (`list[str]`, máx. `8`) | Solo `config.yaml`. `"<builder.py>\|<guía.md>"` vigilado por deriva SHA-256 tras actualizar Hermes. |
| `owner_sender_ids` | `[]` (`list[str]`) | Solo `config.yaml`. Tus IDs de remitente en canales de mensajería. |
| `owner_platforms` | `[]` (`list[str]`) | Solo `config.yaml`. Canales privados donde todo chat cuenta como tuyo (p. ej. bot privado `telegram`). |
| `reflector` | `true` (`bool`) | Activa borradores por IA vía `ctx.llm` (`evolution_reflector`). Encender aplica tras reiniciar. |
| `reflector_daily_limit` | `6` (`1–50`) | Por encima de `6` solo cuenta desde `config.yaml`. |
| `autopilot_minutes` | `60` (`0` o `15–1440`) | Intervalo de la pasada en segundo plano (`0` = solo manual). |
| `runtime_guard` | `true` (`bool`) | Solo `config.yaml` puede apagarlo. Bloquea comandos destructivos del agente en terminal. |
| `tool_hints` | `false` (`bool`) | Solo `config.yaml` puede encenderlo. Añade pista al fallar una herramienta (con cesión cooperativa). |
| `agent_tools` | `false` (`bool`) | Solo `config.yaml` puede encenderlo. Expone la herramienta `hermes_atlas_evolution_lessons` al agente. |
| `feedback_signals` | `true` (`bool`) | Cuenta correcciones, preguntas repetidas y agradecimientos solo como números. |
| `slow_turn_seconds` | `60` (`5–3600`) | Umbral en segundos para considerar lento un turno. |
