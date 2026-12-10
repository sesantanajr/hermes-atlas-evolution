# Primeros Pasos

[English](../en-US/getting-started.md) · [Português (Brasil)](../pt-BR/getting-started.md) · **Español** · [Inicio de Documentación](README.md)

Pasa de cero a una flota de Hermes observable y con automejora causal en menos de cinco minutos.

## 1. Requisitos

- **Hermes Agent `>= 0.23.1`** (`hermes --version` funcionando en tu terminal; totalmente optimizado hasta **`1.0.0+` "The Olympus Release"**).
- `git` (utilizado por el instalador oficial de plugins de Hermes).
- Cero paquetes externos de Python — Atlas Evolution utiliza únicamente la biblioteca estándar de Python `3.11–3.14` (incluyendo un respaldo YAML puro para ejecuciones autónomas en CLI).

## 2. Instalación

Hermes carga los plugins **por perfil**. Añade `-p <perfil>` para perfiles con nombre (`default` es el perfil raíz).

### Opción A — Un perfil (Catálogo Oficial de Hermes)

```bash
hermes plugins install hermes-atlas-evolution
hermes plugins enable hermes-atlas-evolution

# Perfil con nombre
hermes -p work plugins install hermes-atlas-evolution
hermes -p work plugins enable hermes-atlas-evolution
```

### Opción B — Un perfil (Repositorio GitHub)

```bash
hermes plugins install sesantanajr/hermes-atlas-evolution --enable
hermes -p work plugins install sesantanajr/hermes-atlas-evolution --enable
```

### Opción C — Todos los perfiles a la vez (`install.sh`)

```bash
git clone https://github.com/sesantanajr/hermes-atlas-evolution.git
sh hermes-atlas-evolution/install.sh --all --yes --install-missing             # desde GitHub
sh hermes-atlas-evolution/install.sh --all --yes --install-missing --catalog   # desde el catálogo de Hermes
```

`install.sh` ejecuta exclusivamente los comandos oficiales de Hermes (`plugins update` donde ya está instalado, `plugins install --enable` donde falta), informa sobre perfiles fijados con `--ref`, jamás lee `.env` ni `auth.json` y admite `--profiles a,b`, `--restart` y `--version`.

## 3. Qué Ocurre en los Primeros 10 Minutos

1. **Carga en caliente y precarga asíncrona:** La instalación activa el plugin de inmediato en un gateway en ejecución sin reiniciarlo, precargando en segundo plano los metadatos AST de transformaciones para cero bloqueos fríos en turnos.
2. **Reproducción de 14 días de historial:** Dos minutos después de cargar (o al instante con `hermes -p default evolution learn`), la primera pasada lee hasta 14 días del `state.db` local mediante URI de solo lectura (`?mode=ro`) para iniciar con métricas y lecciones reales.
3. **Flota y doctor offline:** El perfil líder (`default`, o el primer perfil activo con el plugin) escanea plugins y skills en todos los perfiles y ejecuta las comprobaciones de `hermes doctor` offline (los controles globales del servidor se ejecutan una sola vez en el líder).
4. **Modo seguro por defecto (`assist`):** Solo limpia duplicados exactos palabra por palabra entre `MEMORY.md` y `USER.md` (guardando copia de seguridad). Todo lo demás espera como propuesta.

![Menú interactivo de 15 pantallas en terminal en v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-menu-en.png)

## 4. Configura la Flota y Tus Chats

```bash
# Revisa todos los perfiles, memoria del gateway y deriva post-actualización en una vista
hermes -p default evolution fleet

# Activa el Modo Auto en todos los perfiles (reversible con `fleet auto off`)
hermes -p default evolution fleet auto on

# Registra tu ID de Telegram / Discord / API para que tus chats directos enseñen y reciban todas las lecciones
hermes -p default evolution owner
hermes -p default evolution owner add 123456789

# Programa informes sin gastar tokens (tareas cron `--no-agent` de Hermes)
hermes -p default evolution fleet schedule --hour 8 --deliver telegram
hermes -p default evolution schedule-digest --deliver telegram
```

## 5. Decide desde Terminal o Panel Web

- **Menú de terminal:** Ejecuta `hermes -p <perfil> evolution` en tu terminal para revisar lecciones en espera (pantalla 1), propuestas abiertas (pantalla 2), ajustes (pantalla 6), repeticiones y contradicciones de memoria (pantalla 8), entorno (pantalla 14) o flota (pantalla 15).
- **Panel web:** Abre la pestaña **Evolution** en Hermes Dashboard o Hermes Desktop para inspeccionar el **desglose de las 5 partes del Índice de Evolución**, reducciones por llamada/día y estado de la flota (requiere iniciar sesión en el dashboard para aprobar/cambiar ajustes; solo lectura sin sesión).

Siguiente: [Ciclo de Evolución y Referencia](evolution-loop.md) · [Flota, Salud y Servidor](maintenance.md)
