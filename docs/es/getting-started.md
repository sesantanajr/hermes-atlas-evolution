# Primeros Pasos

[English](../en-US/getting-started.md) · [Português (Brasil)](../pt-BR/getting-started.md) · **Español** · [Inicio de Documentación](README.md)

De cero a una flota Hermes observable y en evolución continua en menos de cinco minutos.

## 1. Requisitos Previos

- **Hermes Agent `>= 0.23.1`** (`hermes --version` funcionando en tu terminal; verificado hasta `0.23.6`).
- `git` (utilizado por el instalador oficial de plugins de Hermes).
- Ninguna dependencia externa de Python — usa únicamente la biblioteca estándar de Python `3.11–3.14`.

## 2. Instalación

Hermes carga los plugins **por perfil**. Añade `-p <perfil>` para perfiles con nombre (`default` es el perfil raíz).

### Opción A — Un perfil (Catálogo de Plugins de Hermes)

```bash
hermes plugins install hermes-atlas-evolution
hermes plugins enable hermes-atlas-evolution

# Perfil con nombre
hermes -p trabajo plugins install hermes-atlas-evolution
hermes -p trabajo plugins enable hermes-atlas-evolution
```

### Opción B — Un perfil (Directo desde GitHub)

```bash
hermes plugins install sesantanajr/hermes-atlas-evolution --enable
hermes -p trabajo plugins install sesantanajr/hermes-atlas-evolution --enable
```

### Opción C — Todos los perfiles a la vez (`install.sh`)

```bash
git clone https://github.com/sesantanajr/hermes-atlas-evolution.git
sh hermes-atlas-evolution/install.sh --all --yes --install-missing             # desde GitHub
sh hermes-atlas-evolution/install.sh --all --yes --install-missing --catalog   # desde el catálogo de Hermes
```

`install.sh` ejecuta exclusivamente los comandos propios de Hermes (`plugins update` donde ya existe, `plugins install --enable` donde falta), respeta copias fijadas con `--ref` mostrando el comando exacto, nunca lee `.env` ni `auth.json`, y acepta `--profiles a,b`, `--restart` y `--version` (con ayuda localizada en español).

## 3. Qué Sucede en los Primeros 10 Minutos

1. **Carga en caliente:** La instalación se activa en un gateway en ejecución sin necesidad de reiniciarlo.
2. **Reproducción de 14 días:** Dos minutos tras cargar (o al instante con `hermes -p default evolution learn`), la primera pasada lee hasta 14 días del `state.db` en modo de solo lectura para que el **Índice de Evolución** y las lecciones no arranquen vacíos.
3. **Flota y doctor offline:** El perfil líder (`default`, o el primer perfil activo con el plugin) escanea plugins y skills en todos los perfiles y ejecuta `hermes doctor` sin usar la red.
4. **Modo por defecto seguro (`assist`):** Por sí solo únicamente elimina líneas repetidas palabra por palabra entre `MEMORY.md` y `USER.md` (guardando una copia previa). Todo lo demás aguarda como propuesta.

![Menú interactivo de 15 pantallas en terminal en v0.14.2](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1c5ce608e232f99f1d268dfd50010e8b609aad2d/screenshots/terminal-menu-en.png)

## 4. Configura la Flota y Tus Chats

```bash
# Revisa todos los perfiles, la memoria del gateway y la deriva en una sola vista
hermes -p default evolution fleet

# Activa el Modo Auto en todos los perfiles (reversible con `fleet auto off`)
hermes -p default evolution fleet auto on

# Registra tu ID de Telegram / Discord / API para que tus chats directos enseñen y reciban todas las lecciones
hermes -p default evolution owner
hermes -p default evolution owner add 123456789

# Programa informes periódicos sin agente ni consumo de tokens (cron `--no-agent` de Hermes)
hermes -p default evolution fleet schedule --hour 8 --deliver telegram
hermes -p default evolution schedule-digest --deliver telegram
```

## 5. Decide desde la Terminal o el Panel Web

- **Menú de terminal:** Ejecuta `hermes -p <perfil> evolution` en tu propia terminal para revisar lecciones pendientes (opción 1), propuestas abiertas (opción 2), ajustes (opción 6), entorno (opción 14) o flota (opción 15).
- **Panel web:** Abre la pestaña **Evolution** en Hermes Dashboard o Hermes Desktop (requiere inicio de sesión en el dashboard para aprobar o guardar cambios; sin login opera en modo de solo lectura).

Siguientes pasos: [Ciclo de Evolución y Referencia](evolution-loop.md) · [Flota, Salud y Servidor](maintenance.md)
