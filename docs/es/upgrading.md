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
| Fijado con `--ref <sha>` | Alinea al commit exacto del perfil donde ejecutas `evolution update` (`plugins install <url> --force --ref <sha>`) cuando ambos provienen de este repositorio; en `0.14.2`, los perfiles ya alineados se reconocen como actuales sin reinstalar. |
| Sin el plugin (con `--install-missing`) | Instala el mismo origen/commit que corre en el perfil actual. |
| Enlace simbólico de desarrollo o fork externo | No se modifica nunca. |

Las actualizaciones desatendidas las gestiona el propio Hermes si activas `hermes -p <perfil> config set plugins.auto_apply true` o pulsas **Update all** en Hermes Desktop / Dashboard.

---

## Actualizar a `0.14.2`

Actualiza todos los perfiles y reinicia `hermes-gateway` y `hermes-dashboard` una vez. **No requiere ninguna migración manual.**

- **Runtime cero-conflicto y limpieza automática de falsos positivos:** Ejecuta `hermes -p default evolution environment scan` (o espera a la siguiente pasada horaria) — las propuestas obsoletas de falsos solapamientos (`plugin_hints_overlap` frente a plugins de solo éxito, falsos `plugin_transform_overlap` en cachés de lectura, bucles en perfiles fijados y sobrescritura de builds `+local`) se cierran automáticamente.
- **Presupuestos sub-milisegundo en SQLite:** Los límites de `35 ms` en hooks, `250 ms` `mode=ro` en el prompt y el aislamiento de `p50`/`p95` del gateway entran en vigor en cuanto se reinicia el gateway.
- **Mejoras del panel web:** Recarga el navegador para disponer de las barras de búsqueda instantánea en **Lessons** y **Proposals** y del editor de `overlay_pins` en **Settings**.

## Versiones Anteriores (`0.11.0` – `0.14.0`)

- **`0.14.0`:** Añadió `hermes evolution fleet`, `fleet auto on|off`, `fleet schedule`, presupuesto de memoria del gateway, explicación de advertencias de `agent.log`, `overlay_pins` y detección de lanzadores personalizados del gateway.
- **`0.13.0`:** El `mode` por defecto pasó de `auto` a `assist` (quien ya configuró `mode: auto` lo conserva); cero consultas propias de red; limpieza de `HERMES_YOLO*` en procesos hijos.
- **`0.12.0`:** Añadió `lesson_measure` (medición desde la primera lectura), `fleet_managed`, registro global `gateway-repair.json` y soporte del lanzador de Hermes `0.23.2+`.
- **`0.11.0`:** Eliminó subcomandos heredados `ops` / `tick` / notas de `0.1` (`status` indica cómo exportar notas antiguas si existen). Historial completo: [CHANGELOG.es.md](../../CHANGELOG.es.md).
