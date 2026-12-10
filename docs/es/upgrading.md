# Actualización y Migración

[English](../en-US/upgrading.md) · [Português (Brasil)](../pt-BR/upgrading.md) · **Español** · [Inicio de Documentación](README.md)

Atlas Evolution jamás se actualiza a sí mismo ni realiza conexiones propias de red — toda actualización se ejecuta mediante los comandos oficiales `plugins update` y `plugins install` de Hermes.

## 1. Actualiza Todos los Perfiles

```bash
# Revisa versión instalada, commit SHA y pin --ref en todos los perfiles
hermes -p default evolution update --list

# Actualiza todos los perfiles instalados (ejecuta el comando de Hermes en cada perfil, este primero)
hermes -p default evolution update --all

# O desde un clon del repositorio sin cargar el plugin
sh install.sh --all --yes --restart

# Reinicia el gateway una vez para cargar el código nuevo en memoria
hermes gateway restart
```

| Estado del perfil | Qué hace `evolution update` |
|---|---|
| Instalado desde el catálogo de Hermes | Ejecuta `hermes -p <perfil> plugins update hermes-atlas-evolution` (avanza al pin revisado del catálogo). |
| Instalado desde GitHub | Ejecuta `hermes -p <perfil> plugins update hermes-atlas-evolution` (hace fast-forward de la rama git). |
| Fijado con `--ref <sha>` | Alinea al commit exacto del perfil donde ejecutas `evolution update` (`plugins install <url> --force --ref <sha>`) cuando ambos provienen de este repositorio; los perfiles ya alineados se reconocen como actuales sin reinstalar. |
| Sin el plugin (con `--install-missing`) | Instala el mismo origen/commit que corre en el perfil actual. |
| Enlace simbólico de desarrollo o fork externo | No se modifica nunca. |

Las actualizaciones desatendidas las gestiona el propio Hermes si activas `hermes -p <perfil> config set plugins.auto_apply true` o pulsas **Update all** en Hermes Desktop / Dashboard.

---

## Actualizar a `0.14.3`

Actualiza todos los perfiles y reinicia `hermes-gateway` (y `hermes-dashboard` si corre por separado) una vez. **No requiere ninguna migración manual de base de datos ni de configuración** — las tablas aditivas (`recovery_daily`) y columnas nuevas se crean automáticamente al abrir.

- **Entorno cero-conflicto limpio y `hermes doctor` 1.0:** Ejecuta `hermes -p default evolution learn` y `hermes -p default evolution environment scan`. Las propuestas antiguas de falsos positivos `plugin_transform_overlap` (como guardas `BoolOp` en `atlas-token-cache`), la mezcla de claves de herramientas en `custom_providers` y las alertas obsoletas de `os_reboot_required` en perfiles secundarios se cierran automáticamente.
- **Ruta rápida sub-milisegundo y protección de caché de prompt:** Los lotes optimistas de `8 ms` sin savepoints, la precarga AST en segundo plano, la lectura única `mode=ro` en `status`/`/snapshot` y la ordenación determinista por `lesson.id` entran en vigor en cuanto se reinicia el gateway.
- **Recuperaciones causales y tasas provisionales en vivo:** Las lecciones activas muestran de inmediato su unidad explícita (`%/llamada` o `/día`) y el progreso `measuring (...)` en **Evolution → Lessons**, junto con el nuevo desglose visual de las **5 partes del Índice de Evolución** en **Overview**.

## Versiones Anteriores (`0.11.0` – `0.14.2`)

- **`0.14.2`:** Cesión cooperativa en `transform_tool_result`, análisis AST por resultado (`ok` vs `error`), protección de builds `+local`, `drift_plugin_provenance`, crons semanales escalonados y documentación/Wiki trilingües.
- **`0.14.0`:** Añadió `hermes evolution fleet`, `fleet auto on|off`, `fleet schedule`, presupuesto de memoria del gateway, explicación de advertencias de `agent.log` y `overlay_pins`.
- **`0.13.0`:** El `mode` por defecto pasó de `auto` a `assist` (quien ya configuró `mode: auto` lo conserva); cero consultas propias de red; limpieza de `HERMES_YOLO*` en procesos hijos.
- **`0.12.0`:** Añadió `lesson_measure` (medición desde la primera lectura), `fleet_managed`, registro global `gateway-repair.json` y soporte del lanzador de Hermes `0.23.2+`.
- **`0.11.0`:** Eliminó subcomandos heredados `ops` / `tick` / notas de `0.1`. Historial completo: [CHANGELOG.es.md](../../CHANGELOG.es.md).
