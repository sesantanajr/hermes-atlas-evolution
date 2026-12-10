# Getting Started

**English** · [Português (Brasil)](../pt-BR/getting-started.md) · [Español](../es/getting-started.md) · [Docs Home](README.md)

Go from zero to an observable, causally self-improving Hermes fleet in under five minutes.

## 1. Prerequisites

- **Hermes Agent `>= 0.23.1`** (`hermes --version` working in your terminal; fully optimized through **`1.0.0+` "The Olympus Release"**).
- `git` (used by Hermes' own plugin installer).
- Zero Python packages to install — Atlas Evolution uses the Python `3.11–3.14` standard library only (including a pure-stdlib YAML fallback for standalone CLI runs).

## 2. Install

Hermes loads plugins **per profile**. Add `-p <profile>` for named profiles (`default` is the root profile).

### Option A — Single profile (Hermes Plugin Catalog)

```bash
hermes plugins install hermes-atlas-evolution
hermes plugins enable hermes-atlas-evolution

# Named profile
hermes -p work plugins install hermes-atlas-evolution
hermes -p work plugins enable hermes-atlas-evolution
```

### Option B — Single profile (GitHub repository)

```bash
hermes plugins install sesantanajr/hermes-atlas-evolution --enable
hermes -p work plugins install sesantanajr/hermes-atlas-evolution --enable
```

### Option C — Every profile at once (`install.sh`)

```bash
git clone https://github.com/sesantanajr/hermes-atlas-evolution.git
sh hermes-atlas-evolution/install.sh --all --yes --install-missing             # from GitHub
sh hermes-atlas-evolution/install.sh --all --yes --install-missing --catalog   # from the Hermes catalog
```

`install.sh` runs only Hermes' own commands (`plugins update` where installed, `plugins install --enable` where missing), skips `--ref` pinned profiles with instructions, never reads `.env` or `auth.json`, and supports `--profiles a,b`, `--restart`, and `--version`.

## 3. What Happens in the First 10 Minutes

1. **Hot load & off-thread prewarm:** Installing loads the plugin into a running gateway immediately without restarting, prewarming hook transform metadata in the background so turns experience zero cold stalls.
2. **14-day history replay:** Two minutes after load (or immediately via `hermes -p default evolution learn`), the first learning pass replays up to 14 days of local `state.db` sessions via read-only URI (`?mode=ro`) so your **Evolution Index** and lessons start populated.
3. **Fleet & offline doctor check:** The lead profile (`default`, or the first active profile with the plugin) scans plugins and skills across all profiles and runs Hermes' `hermes doctor` checks offline (running host-only checks once on the lead profile).
4. **Safe default (`assist`):** Only exact word-for-word duplicates between `MEMORY.md` and `USER.md` are cleaned automatically (with a backup copy). Everything else waits as a proposal.

![Interactive 15-screen terminal menu in v0.14.3](https://raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/1bf4a7e847ab4507841346a5a75223076589ee05/screenshots/terminal-menu-en.png)

## 4. Configure Fleet & Ownership

```bash
# Inspect every profile, gateway memory, and post-update drift in one view
hermes -p default evolution fleet

# Turn Auto mode on across every profile (reversible via `fleet auto off`)
hermes -p default evolution fleet auto on

# Mark your Telegram / Discord / API sender ID so your direct chats teach and receive all lessons
hermes -p default evolution owner
hermes -p default evolution owner add 123456789

# Schedule token-free reports (Hermes `--no-agent` cron jobs)
hermes -p default evolution fleet schedule --hour 8 --deliver telegram
hermes -p default evolution schedule-digest --deliver telegram
```

## 5. Decide from Terminal or Dashboard

- **Terminal menu:** Run `hermes -p <profile> evolution` in your own terminal to review waiting lessons (screen 1), open proposals (screen 2), settings (screen 6), memory repeats and contradictions (screen 8), environment (screen 14), or fleet (screen 15).
- **Web dashboard:** Open the **Evolution** tab in Hermes Dashboard or Hermes Desktop to inspect the **5-part Evolution Index breakdown**, basis-aware lesson reductions, and fleet status (requires dashboard login to approve/change settings; read-only without login).

Next: [The Evolution Loop & Index](evolution-loop.md) · [Fleet, Health & Server Care](maintenance.md)
