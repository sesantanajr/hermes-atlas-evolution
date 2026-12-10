"""The whole Hermes at once: every profile, its plugins and skills, how much it is used, and what to do.

One profile looks after the whole Hermes (`lead`): the default one when the plugin is on there and has run a pass in
the last two days, else the first such profile in name order, else the first profile with the plugin on. The work is
then done once however many profiles load the plugin. `scan` reads and never writes. It follows a link only where
Hermes itself does (a plugin folder that is a link to a checkout); anywhere else a link is skipped. It reads each profile's config.yaml, each plugin's manifest, install record, git checkout and Python
source (parsed with `ast`, never imported or run), each skill's SKILL.md and Hermes' skill usage records. Every file
is opened as a regular file only (a named pipe, a device or a link is skipped) and read up to a size limit.

`findings` turns that, Hermes' plugin catalog and the knowledge base (ecosystem.py) into situations of the playbook,
each with its reason, its numbers and its action. What the plugin reads in a plugin's source:
- which tools a transform hook acts on: only some (`if tool_name != "web_search": return`, `_TOOLS.get(tool_name)`),
  all but some (`if tool_name in SKIP: return`), or any; Hermes keeps only the first transform result of each call, in
  its load order (requires_plugins first, then alphabetical by manifest name), so two plugins conflict only when they
  can transform the same tool;
- whether a `pre_tool_call` hook rewrites the terminal's command (it writes its `args["command"]`, or answers
  Hermes' {"action": "modify", "args": {"command": ...}} directive).

Nothing found here is trusted later as it was stored: before the plugin changes anything in a profile, `verify`
reads that profile again from disk and the change runs only if the same situation is still there.
"""

from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import stat
import struct
import sys
import time
from pathlib import Path

PLUGIN_ID = "hermes-atlas-evolution"
REPOSITORY = "sesantanajr/hermes-atlas-evolution"
PROFILE_MAX = 100
PLUGIN_MAX = 200
SKILL_MAX = 3000
SKILL_WALK_MAX = 20_000          # entries looked at under one profile's skills/
# What one process keeps between scans (scan cost): parsed SKILL.md files and listed skill folders, in all profiles.
# A larger Hermes is still scanned in full; past these, the rest is read again on every scan.
SKILLS_KEPT = 100_000
_FOLDERS_KEPT = 120_000
SOURCE_FILES_MAX = 400           # Python files read per plugin
SOURCE_FILE_BYTES = 128 * 1024   # a larger file is skipped (its hooks count as acting on any tool)
SOURCE_PLUGIN_BYTES = 384 * 1024    # parsed per plugin (only the files that register hooks and define their callbacks)
SOURCE_READ_BYTES = 4 * 1024 * 1024  # read per plugin to find those files
SOURCE_SCAN_BYTES = 8 * 1024 * 1024   # all plugins of one scan; past it, hooks are not read (no finding from them)
UNUSED_SKILL_DAYS = 30   # Hermes' own curator.archive_after_days default
IDLE_PLUGIN_DAYS = 1     # installed and not loaded for longer than this (a plugin just installed is left alone)
LEFTOVER_DAYS = 1
IDLE_PROFILE_DAYS = 30
LEAD_PASS_SECONDS = 2 * 86_400
LOCK_WAIT_SECONDS = 10   # the shared state's lock is waited for this long at most
SIMILAR = 0.6
FIRST_WINS = ("transform_tool_result", "transform_terminal_output", "transform_llm_output",
              "transform_api_error_classification", "pre_verify")
KINDS = ("plugin_removed", "plugin_transform_overlap", "plugin_transform_protected", "plugin_transform_unclear",
         "plugin_hints_overlap",
         "plugin_duplicate", "plugin_unused", "plugin_leftover", "plugin_update", "plugin_obsolete", "self_missing",
         "self_off", "profile_idle", "skills_unused", "skills_duplicate", "skills_similar", "skills_shared",
         "doctor_cache", "doctor_checkpoints", "doctor_security", "doctor_issue")
_TOOLISH = {"tool_name", "tool", "name", "function_name", "tool_id", "ferramenta", "nome_ferramenta", "nome", "base"}
_ARGSISH = {"args", "arguments", "tool_args", "tool_input", "params", "kwargs_args"}
_STATUSISH = {"status", "env_status", "outcome"}
_OK_STATUSES = frozenset({"ok", "success", "succeeded", "completed"})
_ERR_STATUSES = frozenset({"error", "blocked", "failed", "failure", "cancelled", "timeout"})
_PROFILE = re.compile(r"[a-z0-9][a-z0-9_-]{0,63}")   # Hermes' own rule for a profile name (hermes_constants)
_PLUGIN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,95}")
_LEFTOVER = re.compile(r"\.install-[A-Za-z0-9_-]{1,64}")
_SHA = re.compile(r"[0-9a-f]{40}")
_WORD = re.compile(r"[a-zà-ú0-9]{4,}")
_HOOK_NAMES = re.compile(
    r"(?:pre|post|on|transform|subagent|kanban_task)_[a-z_]{2,60}"
    r"|api_request_error|gateway_platform_event|agent_loop_stopped"
)


class ScanTimeout(Exception):
    """The scan ran past its deadline; nothing it found is used."""


# ── reading, safely ──────────────────────────────────────────────────────────────────────────────────────────────
def _read_up_to(handle: int, size: int) -> bytes:
    chunks, left = [], size
    while left > 0:
        chunk = os.read(handle, min(left, 1 << 20))
        if not chunk:
            break
        chunks.append(chunk)
        left -= len(chunk)
    return b"".join(chunks)


def read_bytes(path: Path, limit: int, *, part: str = "") -> bytes | None:
    """The one reader of a file the plugin did not write (a memory file, a SKILL.md, a manifest, Hermes' records):
    a regular file's bytes, or None. A link, a named pipe, a device or an unreadable file is never read (opening a
    pipe would block the pass for good, a device could stream for ever): the path is looked at without following a
    link, opened with O_NOFOLLOW and O_NONBLOCK, and checked again on the open file. A file larger than `limit` is
    refused; with `part="head"` its first `limit` bytes are read instead, with `part="tail"` its last ones from the
    first whole line."""
    flags = (os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0)
             | getattr(os, "O_BINARY", 0))
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            return None
        handle = os.open(path, flags)
    except (OSError, ValueError):
        return None
    try:
        info = os.fstat(handle)
        if not stat.S_ISREG(info.st_mode):
            return None
        if info.st_size > limit and part == "tail":
            os.lseek(handle, info.st_size - limit, os.SEEK_SET)
            data = _read_up_to(handle, limit)
            return data.split(b"\n", 1)[1] if b"\n" in data else b""
        if info.st_size > limit and part != "head":
            return None
        data = _read_up_to(handle, limit + 1)
        if len(data) > limit:   # it grew while it was read
            return data[:limit] if part == "head" else None
        return data
    except (OSError, MemoryError, OverflowError):
        return None
    finally:
        os.close(handle)


def read_text(path: Path, limit: int, *, part: str = "") -> str | None:
    """read_bytes as text (UTF-8, a byte order mark left out, an invalid byte replaced)."""
    data = read_bytes(path, limit, part=part)
    if data is None:
        return None
    try:
        return data.decode("utf-8-sig", errors="replace")
    except MemoryError:
        return None


class _Recent:
    """A bounded map read and written from several threads. `cap` counts entries, or what `weight` gives each value.
    `touched` counts the entries a lookup found or a write added: after a whole scan, `trim(touched during it)` keeps
    only what that scan used, so the map holds the Hermes as it is now, never every Hermes the process looked at.

    When full, `keep_first` leaves what is there and caches nothing more (a scan reads in the same order every time, so
    the first `cap` entries keep being found); otherwise the least recently used goes first."""

    def __init__(self, cap: int, *, weight=None, keep_first: bool = False):
        import threading
        from collections import OrderedDict

        self.cap, self.weight, self.keep_first = cap, weight, keep_first
        self.touched, self.size, self.items, self.lock = 0, 0, OrderedDict(), threading.Lock()

    def _weigh(self, value) -> int:
        return self.weight(value) if self.weight is not None else 1

    def get(self, key):
        with self.lock:
            value = self.items.get(key)
            if value is not None:
                self.touched += 1
                self.items.move_to_end(key)
            return value

    def put(self, key, value) -> None:
        with self.lock:
            old = self.items.get(key)
            grown = self.size - (self._weigh(old) if old is not None else 0) + self._weigh(value)
            if self.keep_first and grown > self.cap:   # no room: this one is not cached (an older copy goes)
                if old is not None:
                    self.size -= self._weigh(self.items.pop(key))
                return
            self.items[key] = value
            self.items.move_to_end(key)
            self.size, self.touched = grown, self.touched + (old is None)
            while self.size > self.cap and self.items:
                self.size -= self._weigh(self.items.popitem(last=False)[1])

    def pop(self, key) -> None:
        with self.lock:
            old = self.items.pop(key, None)
            if old is not None:
                self.size -= self._weigh(old)

    def trim(self, keep: int) -> None:
        with self.lock:
            while len(self.items) > max(keep, 0):
                self.size -= self._weigh(self.items.popitem(last=False)[1])


_RACY_NS = 2_000_000_000   # a file or folder changed this recently may change again within its clock tick: never cached
_STAMP = struct.Struct("<QqqQ")


def _stamp(info: os.stat_result) -> bytes | None:
    """What tells a file's (or folder's) content changed without reading it: size, change times and inode, packed (32
    bytes, not a tuple of four ints). On POSIX ctime moves to the current time on every change and no program can set
    it (a copy or `touch -d` that sets mtime still gets a new one); Windows has only mtime. None when that time is in
    the last _RACY_NS (or ahead of the clock): a second change inside the same tick of the file system's clock would
    leave the same stamp."""
    changed = info.st_mtime_ns if os.name == "nt" else info.st_ctime_ns
    if time.time_ns() - changed < _RACY_NS:
        return None
    try:
        return _STAMP.pack(info.st_size, info.st_mtime_ns, info.st_ctime_ns, getattr(info, "st_ino", 0) & (2 ** 64 - 1))
    except (struct.error, OverflowError, TypeError):
        return None


def _is_dir(path: Path) -> bool:
    """A real folder (not a link to one)."""
    try:
        return stat.S_ISDIR(os.lstat(path).st_mode)
    except (OSError, ValueError):
        return False


def _is_plugin_dir(path: Path) -> bool:
    """A plugin's folder as Hermes loads it: a real folder or a link to one (a development checkout)."""
    try:
        return stat.S_ISDIR(os.stat(path).st_mode)
    except (OSError, ValueError):
        return False


_UNSAFE = re.compile(r"[\x00-\x1f\x7f`]")


def safe_name(name: str) -> bool:
    """A folder name that can be stored, shown and put in a command: valid UTF-8, no control character, no backtick."""
    try:
        name.encode("utf-8")
    except UnicodeEncodeError:   # a name that is not UTF-8 on disk (os.scandir keeps it as surrogates)
        return False
    return not _UNSAFE.search(name)


def _entries(folder: Path, limit: int) -> list[os.DirEntry]:
    try:
        with os.scandir(folder) as found:
            items = []
            for entry in found:
                if not safe_name(entry.name):
                    continue
                items.append(entry)
                if len(items) >= limit:
                    break
    except OSError:
        return []
    return sorted(items, key=lambda entry: entry.name)


# ── profiles and the lead ────────────────────────────────────────────────────────────────────────────────────────
# hermes_constants._HERMES_HOME_MARKERS and _PROFILE_IDENTITY_MARKERS (a folder under profiles/ is a profile only with
# one of these) without .env and auth.json: the plugin never touches a credential file, not even to see it is there
# (catalog rule 11), so a profile that holds nothing but credentials is not seen as one
_HOME_MARKERS = ("config.yaml", "state.db")
_IDENTITY_MARKERS = ("config.yaml", "SOUL.md", "profile.yaml", "state.db")


def credential_file(name: str) -> bool:
    """A file name of a credential store (.env, *.env, auth.json): never opened, looked at or measured."""
    folded = name.casefold()
    return folded in (".env", "auth.json") or folded.endswith(".env")


_TOMBSTONES = ".deleted"   # profiles/.deleted/<name>: `hermes profile delete` marked the profile gone


def _real_profiles_folder(folder: Path) -> bool:
    """Hermes' _is_hermes_profiles_root: `folder` is <home>/profiles of a real Hermes home (one named .hermes, one
    with Hermes' own files, or a profiles folder with tombstones), not any folder that happens to be named so."""
    root = folder.parent
    if root.name == ".hermes":
        return True
    try:
        return _is_dir(folder / _TOMBSTONES) or any(os.path.exists(root / marker) for marker in _HOME_MARKERS)
    except (OSError, ValueError):
        return False


def home_parts(home: Path) -> tuple[Path, str]:
    """(root, profile name) of a Hermes home, the way Hermes reads them (hermes_constants.named_profile_home and
    hermes_cli.profiles.profile_root_for_env_home):
    - `<root>/profiles/<name>` as written, before links are followed: a profile folder that links elsewhere is still
      profile <name> of <root>, and `hermes --profile <name>` with HERMES_HOME so spelled finds it;
    - a default home (`~/.hermes`) is a root and the default profile, wherever it links to;
    - any other path is followed to where it leads, and is a named profile only under the profiles folder of a real
      Hermes home: a link to /srv/profiles/alice never makes /srv a root whose other folders are profiles."""
    plain = Path(os.path.abspath(home))
    if plain.parent.name == "profiles" and not plain.name.startswith("."):
        return plain.parent.parent, plain.name
    if plain.name == ".hermes":
        return plain, "default"
    try:
        real = plain.resolve()
    except (OSError, RuntimeError, ValueError):
        return plain, "default"
    if real != plain and real.parent.name == "profiles" and not real.name.startswith(".") \
            and _real_profiles_folder(real.parent):
        return real.parent.parent, real.name
    return plain, "default"


def root_of(home: Path) -> Path:
    """The root of the Hermes a home belongs to (home_parts), spelled as given: links are not followed in it, so the
    homes of its profiles, and the HERMES_HOME the plugin gives Hermes' commands, keep the spelling Hermes reads."""
    return home_parts(home)[0]


def deleted_profile(folder: Path) -> bool:
    """Whether `hermes profile delete` marked this profile folder gone (a tombstone in profiles/.deleted/), even while
    the folder is still there."""
    try:
        return os.path.lexists(Path(folder).parent / _TOMBSTONES / Path(folder).name)
    except (OSError, ValueError):
        return True


def is_profile(folder: Path) -> bool:
    """A named profile as Hermes lists one (hermes_cli.profiles._iter_named_profile_dirs): a real folder (here never
    a link) that holds one of Hermes' identity files and has no tombstone. What cron or a log rotation leaves under
    profiles/, or a profile `hermes profile delete` marked gone, is not one."""
    folder = Path(folder)
    if not _is_dir(folder) or deleted_profile(folder):
        return False
    try:
        return any(os.path.isfile(folder / marker) or os.path.islink(folder / marker) for marker in _IDENTITY_MARKERS)
    except (OSError, ValueError):
        return False


def profiles(root: Path) -> list[tuple[str, Path]]:
    """(name, home) of every profile of this Hermes: the default one (the root) first, then the ones Hermes itself
    lists (is_profile), by name. A profile folder that is a link, a folder named `default`, or one whose name is not
    a profile name, is not one."""
    found = [("default", Path(root))]
    for entry in _entries(Path(root, "profiles"), PROFILE_MAX * 4):
        if len(found) > PROFILE_MAX:
            break
        if entry.name != "default" and _PROFILE.fullmatch(entry.name) and is_profile(Path(entry.path)):
            found.append((entry.name, Path(entry.path)))
    return found


_OFF_WORDS = ("false", "off", "no", "0")


def fleet_managed(home: Path, *, read_config=None) -> bool:
    """Whether the profile that looks after the whole Hermes may install this plugin, update it or move a folder to
    the trash in this profile by itself (the Mode auto). A profile opts out with
    `hermes -p <profile> config set plugins.entries.hermes-atlas-evolution.settings.fleet_managed false`, or with
    {"evolution": {"fleet_managed": false}} in its evolution/settings.json (which can only narrow it). Both are read
    with the plugin's safe readers. A config.yaml that cannot be read now (missing, invalid while it is edited, too
    large) counts as not managed: an opt-out it may hold is never missed; an unreadable settings.json narrows nothing."""
    def off(value) -> bool:
        return value is False or (isinstance(value, str) and value.strip().lower() in _OFF_WORDS) \
            or (type(value) is int and value == 0)

    config = (read_config or _read_config)(Path(home))
    if not isinstance(config, dict):
        return False
    section = config.get("plugins")
    entries = section.get("entries") if isinstance(section, dict) else None
    entry = entries.get(PLUGIN_ID) if isinstance(entries, dict) else None
    settings = entry.get("settings") if isinstance(entry, dict) else None
    if isinstance(settings, dict) and off(settings.get("fleet_managed")):
        return False
    text = read_text(Path(home) / "evolution" / "settings.json", 65_536)
    try:
        own = json.loads(text) if text else {}
    except (ValueError, RecursionError):
        own = {}
    own = own.get("evolution") if isinstance(own, dict) else None
    return not (isinstance(own, dict) and off(own.get("fleet_managed")))


def _read_config(home: Path):
    """A profile's config.yaml, read-only with yaml.safe_load (Hermes' own loader may migrate and write the file);
    None when it cannot be read or PyYAML is missing (the standalone runner)."""
    text = read_text(Path(home) / "config.yaml", 8 * 1024 * 1024)
    if text is None:
        return None
    try:
        import yaml
    except ImportError:
        from . import yaml_lite

        try:
            data = yaml_lite.safe_load(text) if text.strip() else {}
        except (ValueError, RecursionError, MemoryError):
            return None
        return data if isinstance(data, dict) else None
    try:
        data = yaml.load(text, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)) if text.strip() else {}
    except (yaml.YAMLError, ValueError, RecursionError, MemoryError):
        return None
    return data if isinstance(data, dict) else None


def _plugin_lists(config) -> tuple[list | None, list]:
    plugins = config.get("plugins") if isinstance(config, dict) else None
    if not isinstance(plugins, dict):
        return None, []
    enabled = plugins.get("enabled")
    disabled = plugins.get("disabled")
    return ([str(item) for item in enabled] if isinstance(enabled, list) else None,
            [str(item) for item in disabled] if isinstance(disabled, list) else [])


def has_plugin(home: Path, config) -> bool:
    enabled, disabled = _plugin_lists(config)
    return _is_plugin_dir(Path(home) / "plugins" / PLUGIN_ID) and enabled is not None \
        and PLUGIN_ID in enabled and PLUGIN_ID not in disabled


def _last_pass(home: Path) -> float:
    """When this profile's plugin last finished a pass (its own database, read-only), 0 when never."""
    path = Path(home) / "evolution" / "evolution.sqlite3"
    if not path.is_file():
        return 0.0
    import sqlite3
    from urllib.parse import quote

    try:
        source = sqlite3.connect(f"file:{quote(str(path))}?mode=ro", uri=True, timeout=1)
        try:
            row = source.execute("SELECT value FROM cursor WHERE key='loop_status'").fetchone()
        finally:
            source.close()
        found = json.loads(row[0]) if row else {}
        return float(found.get("at") or 0) if isinstance(found, dict) else 0.0
    except (sqlite3.Error, ValueError, TypeError, OSError):
        return 0.0


_LEAD_MEMO: dict = {}
_READ_CONFIG = _read_config   # the memo is used only with Hermes' own reader (a test's reader is never memoized)


def lead(root: Path, *, read_config=None, now: float | None = None) -> str | None:
    """The profile that looks after the whole Hermes: of the profiles with the plugin on, the default one when it ran a
    pass in the last two days, else the first one (by name) that did, else the default one or the first one. A profile
    nobody uses never keeps the others waiting, and the choice does not move between passes."""
    read_config = read_config or _read_config
    now = time.time() if now is None else now
    found = profiles(root)
    stamps = []
    for _name, home in found:
        try:
            info = os.stat(Path(home) / "config.yaml")
            stamps.append((info.st_mtime_ns, info.st_size))
        except OSError:
            stamps.append(None)
    key = (str(root), tuple(stamps), int(now // 3600))
    memo = read_config is _READ_CONFIG
    if memo and key in _LEAD_MEMO:
        return _LEAD_MEMO[key]
    candidates = [(name, home) for name, home in found if has_plugin(home, read_config(home))]
    leader = None
    for name, home in candidates:
        if now - _last_pass(home) < LEAD_PASS_SECONDS:
            leader = name
            break
    if leader is None and candidates:
        leader = candidates[0][0]
    if memo:
        if len(_LEAD_MEMO) > 32:
            _LEAD_MEMO.clear()
        _LEAD_MEMO[key] = leader
    return leader


def lead_home(home: Path, *, read_config=None) -> Path | None:
    """The home of the profile that looks after the whole Hermes, None when no profile has the plugin on."""
    root = root_of(home)
    leader = lead(root, read_config=read_config)
    for name, folder in profiles(root):
        if name == leader:
            return Path(folder)
    return None


# ── shared state of the whole Hermes (what was undone, where the plugin has been) ───────────────────────────────
def _state_path(root: Path) -> Path:
    return Path(root) / "evolution" / "fleet-state.json"


def state(root: Path) -> dict:
    """{"seen": [profiles where the plugin was ever found], "skip": [situations the owner undid]}. Kept in the
    default profile's data folder of the plugin, so a change of lead keeps it."""
    text = read_text(_state_path(root), 1_000_000)
    try:
        data = json.loads(text) if text else {}
    except ValueError:
        data = {}
    data = data if isinstance(data, dict) else {}
    return {"seen": sorted({str(item) for item in data.get("seen") or () if isinstance(item, str)}),
            "skip": sorted({str(item) for item in data.get("skip") or () if isinstance(item, str)})}


def remember(root: Path, *, seen=(), skip=()) -> None:
    """Add to the shared state (written whole, owner-only, never through a link)."""
    folder = Path(root) / "evolution"
    if folder.is_symlink() or (folder.exists() and not _is_dir(folder)):
        return
    with _locked(folder):
        _remember(root, folder, seen, skip)


def exclusive_lock(lock_path: Path, *, wait_s: float):
    """An exclusive lock on the file `lock_path` across processes, the way Hermes takes its own (flock on POSIX,
    msvcrt.locking of its first byte on Windows), never through a link. It is waited for `wait_s` at most: past it,
    TimeoutError (a process stuck while it holds the lock must not hang every pass and every menu). OSError when the
    lock file cannot be opened. Where the system has neither (no known platform), nothing is locked."""
    import contextlib

    try:
        import fcntl
    except ImportError:
        fcntl = None
    try:
        import msvcrt
    except ImportError:
        msvcrt = None

    @contextlib.contextmanager
    def held():
        handle = os.open(lock_path, os.O_RDWR | os.O_CREAT | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_BINARY", 0),
                         0o600)
        locked = False
        try:
            give_up = time.monotonic() + wait_s
            while fcntl is not None or msvcrt is not None:
                try:
                    if fcntl is not None:
                        fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    else:
                        os.lseek(handle, 0, os.SEEK_SET)
                        msvcrt.locking(handle, msvcrt.LK_NBLCK, 1)
                    locked = True
                    break
                except OSError:
                    if time.monotonic() >= give_up:
                        raise TimeoutError(str(lock_path)) from None
                    time.sleep(0.1)
            yield
        finally:
            if locked:
                with contextlib.suppress(OSError):
                    if fcntl is not None:
                        fcntl.flock(handle, fcntl.LOCK_UN)
                    else:
                        os.lseek(handle, 0, os.SEEK_SET)
                        msvcrt.locking(handle, msvcrt.LK_UNLCK, 1)
            os.close(handle)
    return held()


def _locked(folder: Path):
    """An exclusive lock on the shared state across processes (exclusive_lock: POSIX and Windows); when the lock file
    cannot be made at all, the write goes on unlocked, as before."""
    import contextlib

    @contextlib.contextmanager
    def held():
        try:
            folder.mkdir(mode=0o700, exist_ok=True)
            lock = exclusive_lock(folder / ".fleet-state.lock", wait_s=LOCK_WAIT_SECONDS)
            lock.__enter__()
        except TimeoutError:
            raise TimeoutError(f"The shared state of this Hermes ({folder / '.fleet-state.lock'}) stayed locked by "
                               f"another process for {LOCK_WAIT_SECONDS} s; nothing was written. Try again; if it "
                               "lasts, look for a stuck `hermes` process.") from None
        except OSError:
            yield
            return
        try:
            yield
        finally:
            lock.__exit__(None, None, None)
    return held()


def _ordered(values, limit: int) -> list[str]:
    """The strings of `values` once each, in their order (oldest first), keeping the newest `limit`."""
    seen: dict[str, None] = {}
    for item in values or ():
        if isinstance(item, str):
            seen.pop(item, None)
            seen[item] = None
    return list(seen)[-limit:]


def _raw_state(root: Path) -> dict:
    """The shared state as written, oldest entry first (state() sorts it for its readers)."""
    text = read_text(_state_path(root), 1_000_000)
    try:
        data = json.loads(text) if text else {}
    except ValueError:
        data = {}
    data = data if isinstance(data, dict) else {}
    return {"seen": _ordered(data.get("seen"), 1000), "skip": _ordered(data.get("skip"), 5000)}


def forget_skip(root: Path, code: str) -> None:
    """Take a situation out of the shared skip list (the owner took back the "no" that put it there)."""
    folder = Path(root) / "evolution"
    if folder.is_symlink() or not _is_dir(folder):
        return
    with _locked(folder):
        _remember(root, folder, (), (), drop={str(code)})


def _remember(root: Path, folder: Path, seen, skip, drop=frozenset()) -> None:
    current = _raw_state(root)
    # added at the end, and past the limit the oldest go first: a new entry is never the one dropped (a sorted list
    # cut at its limit dropped whatever sorted last, often what was just added)
    merged = {"seen": _ordered([*current["seen"], *[str(item) for item in seen]], 1000),
              "skip": [item for item in _ordered([*current["skip"], *[str(item) for item in skip]], 5000)
                       if item not in drop]}
    if merged == current:
        return
    try:
        folder.mkdir(mode=0o700, exist_ok=True)
        temporary = folder / f".fleet-state.{os.getpid()}.tmp"
        handle = os.open(temporary, os.O_WRONLY | os.O_CREAT | os.O_TRUNC | getattr(os, "O_NOFOLLOW", 0), 0o600)
        with os.fdopen(handle, "w", encoding="utf-8") as stream:
            json.dump(merged, stream)
        os.replace(temporary, _state_path(root))
    except OSError:
        pass


# ── plugins ──────────────────────────────────────────────────────────────────────────────────────────────────────
def manifest(folder: Path) -> dict | None:
    """name, version, kind, description, requires_plugins and the hooks and tools a plugin.yaml (or plugin.yml)
    declares. A small reader: no PyYAML, which the standalone runner may not have."""
    text = None
    for name in ("plugin.yaml", "plugin.yml"):
        text = read_text(Path(folder) / name, 65_536)
        if text is not None:
            break
    if text is None:
        return None
    found: dict = {"name": Path(folder).name, "version": "", "kind": "", "description": "", "provides_hooks": [],
                   "provides_tools": [], "requires_plugins": []}
    current, folded = None, []
    for raw in text.replace("\r\n", "\n").split("\n"):
        line = raw.replace("\t", "    ")
        if line and not line.startswith((" ", "#", "-")):
            if current == "description" and folded:
                found["description"] = " ".join(folded)[:400]
            key, _, value = line.partition(":")
            current, folded = key.strip().strip("'\""), []
            value = value.split(" #", 1)[0].strip()
            if current in ("name", "version", "kind") and value:
                found[current] = value.strip("'\"")[:96]
            elif current == "description" and value and value not in (">-", ">", "|", "|-", ">+", "|+"):
                found["description"] = value.strip("'\"")[:400]
                current = None
            elif current in ("provides_hooks", "provides_tools", "requires_plugins") and value.startswith("["):
                found[current] = [item.strip().strip("'\"")[:96] for item in value.strip("[]").split(",") if item.strip()]
        elif current == "description" and line.strip():
            folded.append(line.strip())
        elif current in ("provides_hooks", "provides_tools", "requires_plugins") and line.strip().startswith("- "):
            item = line.strip()[2:].strip()
            if current == "requires_plugins" and item.startswith("id:"):
                item = item[3:].strip()
            found[current].append(item.strip("'\"")[:96])
        elif current == "requires_plugins" and line.strip().startswith("id:") and found[current] == []:
            found[current].append(line.strip()[3:].strip().strip("'\"")[:96])
    if current == "description" and folded:
        found["description"] = " ".join(folded)[:400]
    if not _PLUGIN.fullmatch(found["name"]):
        found["name"] = Path(folder).name
    return found


def git_origin(folder: Path) -> tuple[str, str]:
    """(origin URL, HEAD commit) of a plugin's git checkout, read from its .git files; ("", "") when not one."""
    git = Path(folder) / ".git"
    if not _is_dir(git):
        return "", ""
    repo = sha = ""
    config = read_text(git / "config", 65_536) or ""
    section = re.search(r'\[remote "origin"\]([^\[]*)', config)
    url = re.search(r"^\s*url\s*=\s*(\S+)", section.group(1), re.M) if section else None
    repo = url.group(1)[:300] if url else ""
    head = (read_text(git / "HEAD", 4096) or "").strip()
    if head.startswith("ref: "):
        ref = head[5:].strip()
        if re.fullmatch(r"refs/[A-Za-z0-9._/-]{1,200}", ref) and ".." not in ref:
            sha = (read_text(git / ref, 4096) or "").strip()
            if not _SHA.fullmatch(sha):
                packed = read_text(git / "packed-refs", 1_000_000) or ""
                match = re.search(rf"^([0-9a-f]{{40}}) {re.escape(ref)}$", packed, re.M)
                sha = match.group(1) if match else ""
    else:
        sha = head
    return repo, sha if _SHA.fullmatch(sha or "") else ""


def install_record(home: Path, name: str, folder: str) -> dict:
    """Hermes' install record of a plugin (`plugins/.install-metadata.json`, or the plugin folder's own), {} when
    none. `pinned`: the commit Hermes pinned the install to (an install made with `--ref`), "" when not pinned; a
    pinned plugin refuses `hermes plugins update` ("is pinned to <sha>")."""
    record: dict = {}
    text = read_text(Path(home) / "plugins" / ".install-metadata.json", 1_000_000)
    try:
        data = json.loads(text) if text else {}
    except (ValueError, RecursionError):
        data = {}
    if isinstance(data, dict):
        found = data.get(name) or data.get(folder)
        record = dict(found) if isinstance(found, dict) else {}
    own = read_text(Path(home) / "plugins" / folder / ".install-metadata.json", 65_536) if _PLUGIN.fullmatch(folder) else None
    try:
        local = json.loads(own) if own else {}
    except (ValueError, RecursionError):
        local = {}
    if isinstance(local, dict):
        record = {**local, **record}
    # A catalog install is on the catalog's reviewed pin, and `plugins update <name>` moves it to the next one: for the
    # plugin it is never "pinned" (only Hermes and a reviewed catalog change decide its commit).
    catalog = record.get("catalog")
    record["pinned"] = "" if isinstance(catalog, dict) and catalog.get("name") else (
        _pin_of(record) or _pin_of(local if isinstance(local, dict) else {}))
    return record


def _pin_of(record: dict) -> str:
    """The commit an install record pins to, whatever Hermes names the key; "" when it pins nothing."""
    if not isinstance(record, dict) or record.get("pinned") is False:
        return ""
    # Hermes' own record: {"pinned": true, "revision": "<sha>"} (the revision is there unpinned too: only with the flag)
    keys = ("revision",) if record.get("pinned") is True else ()
    for key in (*keys, "pinned", "pin", "pinned_ref", "pinned_sha", "ref", "commit"):
        value = record.get(key)
        if isinstance(value, str) and re.fullmatch(r"[0-9a-f]{7,40}", value.strip().lower()):
            return value.strip().lower()
    return "pinned" if record.get("pinned") is True else ""


def _size(folder: Path, limit: int = 4000) -> tuple[int, float]:
    """Bytes of a folder (bounded walk, links not followed) and its newest change."""
    total, newest, seen = 0, 0.0, 0
    stack = [Path(folder)]
    while stack and seen < limit:
        current = stack.pop()
        for entry in _entries(current, limit):
            seen += 1
            if credential_file(entry.name):   # a plugin's own .env: never looked at, not even its size
                continue
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            newest = max(newest, info.st_mtime)
            if stat.S_ISDIR(info.st_mode):
                stack.append(Path(entry.path))
            elif stat.S_ISREG(info.st_mode):
                total += info.st_size
    return total, newest


# ── reading a plugin's source ────────────────────────────────────────────────────────────────────────────────────
def _constants(tree) -> dict[str, set[str]]:
    """Module-level names bound to literal collections of strings (keys of a dict included)."""
    found: dict[str, set[str]] = {}
    for node in tree.body:
        targets, value = ([node.target], node.value) if isinstance(node, ast.AnnAssign) else (
            (node.targets, node.value) if isinstance(node, ast.Assign) else ((), None))
        strings = _literal_strings(value)
        if strings:
            for target in targets:
                if isinstance(target, ast.Name):
                    found[target.id] = strings
    return found


def _regex_constants(tree) -> dict[str, list]:
    """Module-level `NAME = re.compile("...", flags)` bound to safe literal regexes `[pattern, flags]`."""
    found: dict[str, list] = {}
    flag_map = {"I": int(re.IGNORECASE), "IGNORECASE": int(re.IGNORECASE),
                "M": int(re.MULTILINE), "MULTILINE": int(re.MULTILINE),
                "S": int(re.DOTALL), "DOTALL": int(re.DOTALL)}
    for node in tree.body:
        targets, value = ([node.target], node.value) if isinstance(node, ast.AnnAssign) else (
            (node.targets, node.value) if isinstance(node, ast.Assign) else ((), None))
        if not (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute) and value.func.attr == "compile"
                and isinstance(value.func.value, ast.Name) and value.func.value.id == "re" and value.args):
            continue
        pat = value.args[0]
        if not (isinstance(pat, ast.Constant) and isinstance(pat.value, str) and 0 < len(pat.value) <= 4096):
            continue
        flags = 0
        if len(value.args) >= 2:
            flag_node = value.args[1]
            attr = flag_node.attr if isinstance(flag_node, ast.Attribute) else (
                flag_node.id if isinstance(flag_node, ast.Name) else "")
            flags = flag_map.get(attr, 0)
        try:
            re.compile(pat.value, flags)
        except re.error:
            continue
        for target in targets:
            if isinstance(target, ast.Name):
                found[target.id] = [pat.value, flags]
    return found


def _literal_strings(value) -> set[str] | None:
    if isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in ("frozenset", "set", "tuple") \
            and value.args:
        value = value.args[0]
    items = value.keys if isinstance(value, ast.Dict) else value.elts if isinstance(value, (ast.Set, ast.List, ast.Tuple)) \
        else None
    if not items:
        return None
    strings = {item.value for item in items if isinstance(item, ast.Constant) and isinstance(item.value, str)}
    return strings if strings and len(strings) == len(items) else None


def _tool_vars_of(function) -> set[str]:
    """Names in `function` holding the tool's name (parameters in `_TOOLISH` and local string aliases of them)."""
    fn_args = getattr(function, "args", None)
    if fn_args is not None:
        params = {a.arg for a in (*fn_args.posonlyargs, *fn_args.args, *fn_args.kwonlyargs)}
        found = params & _TOOLISH
    else:
        found = set(_TOOLISH)
    for _ in range(2):
        for node in ast.walk(function):
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if _toolish(node.value, found):
                    for target in targets:
                        if isinstance(target, ast.Name):
                            found.add(target.id)
    return found


def _toolish(node, tool_vars: set[str] = _TOOLISH) -> bool:
    if isinstance(node, ast.Name) and node.id in tool_vars:
        return True
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("lower", "strip") \
                and _toolish(node.func.value, tool_vars):
            return True
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get" and node.args \
                and isinstance(node.args[0], ast.Constant) and node.args[0].value in _TOOLISH:
            return True
        if isinstance(node.func, ast.Name) and node.func.id == "str" and node.args \
                and _toolish(node.args[0], tool_vars):
            return True
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or) and node.values \
            and _toolish(node.values[0], tool_vars):
        return True
    return False


def _strings_of(node, constants) -> set[str] | None:
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return {node.value}
    if isinstance(node, ast.Name) and node.id in constants:
        return set(constants[node.id])
    return _literal_strings(node)


def _compare(node, constants, tool_vars: set[str] = _TOOLISH) -> tuple[bool, set[str]] | None:
    """(positive, names) of a test on the tool's name: positive when the test is true for exactly those names
    (`==`, `in`, `.get()`, or `a in S or b in S`), negative when it is true for every other name (`!=`, `not in`, or
    `a not in S and b not in S`); None when it is no such test. `not <test>` flips it."""
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
        inner = _compare(node.operand, constants, tool_vars)
        return None if inner is None else (not inner[0], inner[1])
    if isinstance(node, ast.BoolOp) and node.values:
        parts = [_compare(val, constants, tool_vars) for val in node.values]
        if all(part is not None for part in parts):
            if isinstance(node.op, ast.Or) and all(part[0] for part in parts):
                return True, set().union(*(part[1] for part in parts))
            if isinstance(node.op, ast.And) and all(not part[0] for part in parts):
                return False, set().union(*(part[1] for part in parts))
        return None
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        left, right, op = node.left, node.comparators[0], node.ops[0]
        if _toolish(right, tool_vars) and not _toolish(left, tool_vars):
            left, right = right, left
        if not _toolish(left, tool_vars):
            return None
        names = _strings_of(right, constants)
        if names is None:
            return None
        if isinstance(op, (ast.Eq, ast.In, ast.Is)):
            return True, names
        if isinstance(op, (ast.NotEq, ast.NotIn, ast.IsNot)):
            return False, names
    return None


def _exits(body, *, allow_tuple_none: bool = False) -> bool:
    """A branch that ends the callback with nothing changed: `return`, `return None` or `return False` (and in a
    tuple-returning helper, `return None, 0`). Returning a name (`return result`) is a change: Hermes keeps the first
    string any callback returns, even the original one."""
    if not body:
        return False
    last = body[-1]
    if not isinstance(last, ast.Return):
        return False
    if last.value is None or isinstance(last.value, ast.Constant) and last.value.value in (None, False):
        return True
    if allow_tuple_none and isinstance(last.value, ast.Tuple) and last.value.elts:
        first = last.value.elts[0]
        return isinstance(first, ast.Constant) and first.value in (None, False)
    return False


def _predicate_matcher(function, constants: dict[str, set[str]], regexes: dict[str, list]) -> dict | None:
    """When a boolean helper `fn(tool) -> bool` allows only exact names in `constants` and/or regexes in `regexes`
    (with optional veto sets/regexes), return a JSON-serializable matcher `{"tools": [...], "allow_re": [...],
    "veto_re": [...]}`; else None."""
    seed = set(_TOOLISH)
    fn_args = getattr(function, "args", None)
    if fn_args is not None:
        raw_params = [a.arg for a in (*fn_args.posonlyargs, *fn_args.args) if a.arg not in ("self", "cls")]
        if raw_params:
            seed.add(raw_params[0])
    tool_vars = set(seed)
    for _ in range(2):
        for node in ast.walk(function):
            if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
                targets = node.targets if isinstance(node, ast.Assign) else [node.target]
                if _toolish(node.value, tool_vars):
                    for target in targets:
                        if isinstance(target, ast.Name):
                            tool_vars.add(target.id)
    exact_allow: set[str] = set()
    allow_re: list[list] = []
    veto_re: list[list] = []

    def regex_hit(expr) -> list | None:
        if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Name) and expr.func.id == "bool" and expr.args:
            expr = expr.args[0]
        if isinstance(expr, ast.Call) and isinstance(expr.func, ast.Attribute) \
                and expr.func.attr in ("search", "match", "fullmatch") \
                and isinstance(expr.func.value, ast.Name) and expr.func.value.id in regexes \
                and expr.args and _toolish(expr.args[0], tool_vars):
            return regexes[expr.func.value.id]
        return None

    def flat_stmts(body) -> list:
        out = []
        for item in body:
            if isinstance(item, ast.If) and item.orelse:
                out.append(ast.If(test=item.test, body=item.body, orelse=[]))
                out.extend(flat_stmts(item.orelse))
            else:
                out.append(item)
        return out

    for stmt in flat_stmts(getattr(function, "body", ())):
        if isinstance(stmt, (ast.Assign, ast.AnnAssign, ast.Expr)):
            if isinstance(stmt, ast.Expr) and not (isinstance(stmt.value, ast.Constant) and isinstance(stmt.value.value, str)):
                return None   # side-effect call, not a docstring
            continue
        if isinstance(stmt, ast.If):
            if len(stmt.body) == 1 and isinstance(stmt.body[0], ast.Return) \
                    and isinstance(stmt.body[0].value, ast.Constant):
                ret_val = stmt.body[0].value.value
                if ret_val is True:
                    cmp = _compare(stmt.test, constants, tool_vars)
                    hit = regex_hit(stmt.test)
                    if cmp and cmp[0]:
                        exact_allow |= cmp[1]
                    elif hit:
                        allow_re.append(hit)
                    else:
                        return None
                elif ret_val is False:
                    tests = stmt.test.values if isinstance(stmt.test, ast.BoolOp) and isinstance(stmt.test.op, ast.And) \
                        else [stmt.test]
                    for part in tests:
                        hit = regex_hit(part)
                        if hit:
                            veto_re.append(hit)
            else:
                return None
        elif isinstance(stmt, ast.Return):
            if isinstance(stmt.value, ast.Constant) and stmt.value.value is False:
                continue
            hit = regex_hit(stmt.value)
            cmp = _compare(stmt.value, constants, tool_vars)
            if hit:
                allow_re.append(hit)
            elif cmp and cmp[0]:
                exact_allow |= cmp[1]
            else:
                return None
        else:
            return None
    if not exact_allow and not allow_re:
        return None
    return {"tools": sorted(exact_allow), "allow_re": allow_re, "veto_re": veto_re}


def _merge_matchers(items: list[dict]) -> dict:
    tools: set[str] = set()
    allow_re: list[list] = []
    veto_re: list[list] = []
    for item in items:
        tools.update(item.get("tools") or ())
        for pat in item.get("allow_re") or ():
            if pat not in allow_re:
                allow_re.append(pat)
        for pat in item.get("veto_re") or ():
            if pat not in veto_re:
                veto_re.append(pat)
    # Only keep veto regexes shared by every regex-allowing branch so union stays sound
    regex_branches = [item for item in items if item.get("allow_re")]
    if len(regex_branches) > 1:
        veto_re = [pat for pat in veto_re if all(pat in (b.get("veto_re") or ()) for b in regex_branches)]
    return {"tools": sorted(tools), "allow_re": allow_re, "veto_re": veto_re}


def _call_target(callee, functions: dict):
    if isinstance(callee, ast.Name) and callee.id in functions:
        return functions[callee.id]
    if isinstance(callee, ast.Attribute) and callee.attr in functions:
        return functions[callee.attr]
    return None


def _passes_tool_var(call_node: ast.Call, tool_vars: set[str]) -> bool:
    return any(_toolish(arg, tool_vars) for arg in call_node.args) or any(
        _toolish(kw.value, tool_vars) for kw in call_node.keywords)


def _delegated_helpers(function, functions: dict, tool_vars: set[str]) -> list:
    """When every non-None `return <var>` in `function` returns a local variable produced by a helper call receiving
    `tool_vars`, return those helper AST functions; otherwise `[]`."""
    assigned: dict[str, object] = {}
    for node in ast.walk(function):
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Call):
            target_fn = _call_target(node.value.func, functions)
            if target_fn is not None and _passes_tool_var(node.value, tool_vars):
                for tgt in node.targets:
                    if isinstance(tgt, ast.Name):
                        assigned[tgt.id] = target_fn
                    elif isinstance(tgt, ast.Tuple) and tgt.elts and isinstance(tgt.elts[0], ast.Name):
                        assigned[tgt.elts[0].id] = target_fn
    if not assigned:
        return []
    chosen = []
    for node in ast.walk(function):
        if isinstance(node, ast.Return):
            if node.value is None or (isinstance(node.value, ast.Constant) and node.value.value in (None, False)):
                continue
            if isinstance(node.value, ast.Name) and node.value.id in assigned:
                fn = assigned[node.value.id]
                if fn not in chosen:
                    chosen.append(fn)
            else:
                return []
    return chosen


def _scope_detail(function, functions, constants, regexes=None, depth: int = 0,
                  *, helper: bool = False) -> tuple[str, set[str], dict | None]:
    """(scope_kind, tool_names, optional_matcher) for a hook callback or helper."""
    regexes = regexes or {}
    tool_vars = _tool_vars_of(function)
    if depth < 2:
        delegated = _delegated_helpers(function, functions, tool_vars)
        if len(delegated) >= 2 or (len(delegated) == 1 and delegated[0] is not function):
            sub_details = [_scope_detail(fn, functions, constants, regexes, depth + 1, helper=True) for fn in delegated]
            if all(kind == "only" for kind, _, _ in sub_details):
                return "only", set().union(*(names for _, names, _ in sub_details)), None
            matchers = []
            for kind, names, sub_m in sub_details:
                if kind == "only":
                    matchers.append({"tools": sorted(names), "allow_re": [], "veto_re": []})
                elif sub_m is not None:
                    matchers.append(sub_m)
                else:
                    matchers = []
                    break
            if matchers:
                return "any", set(), _merge_matchers(matchers)
            if len(delegated) >= 2:   # union of several helpers where one acts on any tool acts on any tool
                return "any", set(), None
    only: set[str] = set()
    excluded: set[str] = set()
    predicates: list[dict] = []
    unknown = False
    has_value_returns = any(isinstance(n, ast.Return) and not _exits([n], allow_tuple_none=helper)
                            for n in ast.walk(function))
    for node in ast.walk(function):
        if isinstance(node, ast.If):
            tests = [node.test]
            joined = None
            if isinstance(node.test, ast.BoolOp):
                tests, joined = node.test.values, type(node.test.op)
            leaves = _exits(node.body, allow_tuple_none=helper)
            branch_returns = (not has_value_returns) or any(
                isinstance(n, ast.Return) and not _exits([n], allow_tuple_none=helper) for n in ast.walk(node)
            )
            for test in tests:
                found = _compare(test, constants, tool_vars)
                if found is not None:
                    positive, names = found
                    if leaves:   # a guard: the callback stops for these names
                        if joined is ast.And and len(tests) > 1:
                            unknown = True   # it stops only when another condition holds too
                        elif positive:
                            excluded |= names
                        else:
                            only |= names
                    elif not branch_returns:
                        continue   # preprocessing normalization (e.g. `if tool == "tool_call": tool = ...`), not a filter
                    elif joined is ast.Or and len(tests) > 1:
                        unknown = True   # it acts when another condition holds too
                    elif positive:
                        only |= names
                    else:
                        excluded |= names
                elif leaves and joined in (None, ast.Or) and isinstance(test, ast.UnaryOp) \
                        and isinstance(test.op, ast.Not) and isinstance(test.operand, ast.Call):
                    pred_fn = _call_target(test.operand.func, functions)
                    if pred_fn is not None and _passes_tool_var(test.operand, tool_vars):
                        matcher = _predicate_matcher(pred_fn, constants, regexes)
                        if matcher is not None:
                            predicates.append(matcher)
        elif isinstance(node, ast.Call):
            callee = node.func
            if isinstance(callee, ast.Attribute) and callee.attr == "get" and isinstance(callee.value, ast.Name) \
                    and callee.value.id in constants and node.args and _toolish(node.args[0], tool_vars):
                only |= constants[callee.value.id]
            elif depth < 2 and ((isinstance(callee, ast.Name) and callee.id in functions)
                                or (isinstance(callee, ast.Attribute) and isinstance(callee.value, ast.Name)
                                    and callee.value.id in ("self", "cls") and callee.attr in functions)) \
                    and _passes_tool_var(node, tool_vars):
                target_fn = _call_target(callee, functions)
                kind, names, sub_m = _scope_detail(target_fn, functions, constants, regexes, depth + 1, helper=True)
                if kind == "only":
                    only |= names
                elif kind == "except":
                    excluded |= names
                elif sub_m is not None:
                    predicates.append(sub_m)
    if unknown or (only and excluded):
        return "any", set(), None
    if only:
        return "only", only, None
    if predicates:
        return "any", set(), _merge_matchers(predicates)
    if excluded:
        return "except", excluded, None
    return "any", set(), None


def _scope(function, functions, constants, depth: int = 0) -> tuple[str, set[str]]:
    """Which tools a hook callback can change: ("only", names), ("except", names) or ("any", set())."""
    kind, names, _matcher = _scope_detail(function, functions, constants, None, depth)
    return kind, names


def _status_expr(node, status_vars: set[str]) -> bool:
    if isinstance(node, ast.Name) and node.id in status_vars:
        return True
    if isinstance(node, ast.Call):
        if isinstance(node.func, ast.Attribute) and node.func.attr in ("lower", "strip") \
                and _status_expr(node.func.value, status_vars):
            return True
        if isinstance(node.func, ast.Attribute) and node.func.attr == "get" and node.args \
                and isinstance(node.args[0], ast.Constant) and node.args[0].value == "status":
            return True
        if isinstance(node.func, ast.Name) and node.func.id == "str" and node.args \
                and _status_expr(node.args[0], status_vars):
            return True
    if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.Or) and node.values \
            and _status_expr(node.values[0], status_vars):
        return True
    return False


def _outcomes(function, functions, constants, depth: int = 0, *, helper: bool = False) -> str:
    """Whether a transform callback acts only on `"ok"` results, only on `"error"` results, or `"any"`."""
    status_vars = set(_STATUSISH)
    json_vars: set[str] = set()
    for node in ast.walk(function):
        if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value is not None:
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if _status_expr(node.value, status_vars):
                for tgt in targets:
                    if isinstance(tgt, ast.Name):
                        status_vars.add(tgt.id)
            if isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute) \
                    and node.value.func.attr == "loads" and isinstance(node.value.func.value, ast.Name) \
                    and node.value.func.value.id == "json":
                for tgt in targets:
                    if isinstance(tgt, ast.Name):
                        json_vars.add(tgt.id)
    narrowed: set[str] = set()
    for node in ast.walk(function):
        if not isinstance(node, ast.If) or not _exits(node.body, allow_tuple_none=helper):
            continue
        tests: list = []
        if isinstance(node.test, ast.BoolOp) and isinstance(node.test.op, ast.Or):
            tests = list(node.test.values)
        elif isinstance(node.test, ast.BoolOp) and isinstance(node.test.op, ast.And):
            parts = node.test.values
            # `if status and str(status).lower() not in STATUS_SUCESSO: return None`
            rest = [p for p in parts if not (isinstance(p, ast.Name) and p.id in status_vars)]
            if len(rest) == 1 and len(rest) < len(parts):
                tests = rest
            # `if isinstance(parsed, dict) and "error" in parsed and len(parsed) <= 2: return None`
            for p in parts:
                if isinstance(p, ast.Compare) and len(p.ops) == 1 and isinstance(p.ops[0], ast.In) \
                        and isinstance(p.left, ast.Constant) and p.left.value == "error" \
                        and isinstance(p.comparators[0], ast.Name) and p.comparators[0].id in json_vars:
                    narrowed.add("ok")
        else:
            tests = [node.test]
        for test in tests:
            # Status comparison (`status not in OK_SET`, `payload.get("status") not in ("error", "blocked")`)
            neg = False
            cur = test
            if isinstance(cur, ast.UnaryOp) and isinstance(cur.op, ast.Not):
                neg, cur = True, cur.operand
            if isinstance(cur, ast.Compare) and len(cur.ops) == 1:
                left, right, op = cur.left, cur.comparators[0], cur.ops[0]
                if _status_expr(left, status_vars):
                    vals = {s.lower() for s in (_strings_of(right, constants) or set())}
                    if vals:
                        pos = isinstance(op, (ast.Eq, ast.In, ast.Is))
                        if neg:
                            pos = not pos
                        if not pos and vals <= _OK_STATUSES:   # exits when not ok -> acts only on ok
                            narrowed.add("ok")
                        elif pos and vals <= _ERR_STATUSES:    # exits when error -> acts only on ok
                            narrowed.add("ok")
                        elif not pos and vals <= _ERR_STATUSES:  # exits when not error -> acts only on error
                            narrowed.add("error")
                        elif pos and vals <= _OK_STATUSES:     # exits when ok -> acts only on error
                            narrowed.add("error")
                # `payload.get("success") is not True` / `!= True` -> acts only on ok
                if isinstance(left, ast.Call) and isinstance(left.func, ast.Attribute) and left.func.attr == "get" \
                        and isinstance(left.func.value, ast.Name) and left.func.value.id in json_vars \
                        and left.args and isinstance(left.args[0], ast.Constant) and left.args[0].value == "success" \
                        and isinstance(right, ast.Constant) and right.value is True \
                        and isinstance(op, (ast.IsNot, ast.NotEq)) and not neg:
                    narrowed.add("ok")
                # `"error" in parsed` -> acts only on ok
                if isinstance(op, ast.In) and not neg and isinstance(left, ast.Constant) and left.value == "error" \
                        and isinstance(right, ast.Name) and right.id in json_vars:
                    narrowed.add("ok")
            # `if parsed.get("error"): return None`
            if not neg and isinstance(cur, ast.Call) and isinstance(cur.func, ast.Attribute) \
                    and cur.func.attr == "get" and isinstance(cur.func.value, ast.Name) \
                    and cur.func.value.id in json_vars and cur.args \
                    and isinstance(cur.args[0], ast.Constant) and cur.args[0].value == "error":
                narrowed.add("ok")
    if narrowed == {"ok"}:
        return "ok"
    if narrowed == {"error"}:
        return "error"
    if depth < 2 and not narrowed:
        delegated = _delegated_helpers(function, functions, _tool_vars_of(function))
        if delegated:
            sub = {_outcomes(fn, functions, constants, depth + 1, helper=True) for fn in delegated}
            if sub == {"ok"}:
                return "ok"
            if sub == {"error"}:
                return "error"
    return "any"


def _params(function) -> set[str]:
    arguments = getattr(function, "args", None)
    if arguments is None:
        return set()
    names = [item.arg for item in (*arguments.posonlyargs, *arguments.args, *arguments.kwonlyargs)]
    if names and names[0] in ("self", "cls"):
        names = names[1:]
    found = {name for name in names if name in _ARGSISH}
    if len(names) >= 2 and not found:
        found.add(names[1])   # (tool_name, args, ...) is Hermes' calling convention
    return found


def _rewrites_command(function) -> bool:
    """Whether a pre_tool_call callback changes the tool's `command` argument: it writes `<args>["command"]` (or
    `<args>.update(command=...)`) on its own args parameter, or returns {"action": "modify", "args": {"command": ...}}.
    Writing a `command` key of any other dictionary (a log record) does not count."""
    params = _params(function)
    for node in ast.walk(function):
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, (ast.AugAssign, ast.AnnAssign)) else []
        for target in targets:
            if isinstance(target, ast.Subscript) and isinstance(target.value, ast.Name) and target.value.id in params \
                    and isinstance(target.slice, ast.Constant) and target.slice.value == "command":
                return True
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr == "update" \
                and isinstance(node.func.value, ast.Name) and node.func.value.id in params:
            if any(keyword.arg == "command" for keyword in node.keywords) or any(
                    isinstance(item, ast.Dict) and any(isinstance(key, ast.Constant) and key.value == "command"
                                                      for key in item.keys) for item in node.args):
                return True
        if isinstance(node, ast.Return) and isinstance(node.value, ast.Dict):
            pairs = {key.value: value for key, value in zip(node.value.keys, node.value.values)
                     if isinstance(key, ast.Constant) and isinstance(key.value, str)}
            action, arguments = pairs.get("action"), pairs.get("args")
            if isinstance(action, ast.Constant) and action.value == "modify" and isinstance(arguments, ast.Dict) \
                    and any(isinstance(key, ast.Constant) and key.value == "command" for key in arguments.keys):
                return True
    return False


def _python_files(folder: Path) -> list[Path]:
    found = []
    for entry in _entries(folder, 2000):
        if entry.name.startswith((".", "__pycache__")) or credential_file(entry.name):
            continue
        path = Path(entry.path)
        try:
            info = entry.stat(follow_symlinks=False)
        except OSError:
            continue
        if stat.S_ISREG(info.st_mode) and entry.name.endswith(".py"):
            found.append(path)
        elif stat.S_ISDIR(info.st_mode) and entry.name not in ("tests", "test", "node_modules", "venv", ".venv"):
            for inner in _entries(path, 2000):
                if inner.name.startswith((".", "__pycache__")) or credential_file(inner.name):
                    continue
                try:
                    kind = inner.stat(follow_symlinks=False).st_mode
                except OSError:
                    continue
                if stat.S_ISREG(kind) and inner.name.endswith(".py"):
                    found.append(Path(inner.path))
                elif stat.S_ISDIR(kind) and inner.name not in ("tests", "test", "node_modules", "venv"):
                    for deeper in _entries(Path(inner.path), 500):   # hooks/result_transforms.py and the like
                        try:
                            if deeper.name.endswith(".py") and stat.S_ISREG(deeper.stat(follow_symlinks=False).st_mode):
                                found.append(Path(deeper.path))
                        except OSError:
                            continue
        if len(found) >= SOURCE_FILES_MAX:
            break
    return found[:SOURCE_FILES_MAX]


def _resolve_callback(node, functions, depth: int = 0):
    """The AST function or lambda registered for a hook, unwrapping wrapper calls such as `measured("hook", fn)` while
    leaving zero-argument factory calls (`make()`) unresolved."""
    if isinstance(node, ast.Lambda):
        return node
    if isinstance(node, ast.Name):
        return functions.get(node.id)
    if isinstance(node, ast.Attribute):
        return functions.get(node.attr)
    if depth < 2 and isinstance(node, ast.Call):
        for arg in (*reversed(node.args), *(kw.value for kw in reversed(node.keywords))):
            found = _resolve_callback(arg, functions, depth + 1)
            if found is not None:
                return found
    return None


def code_hooks(folder: Path, budget: dict | None = None) -> dict | None:
    """What a plugin's Python source registers, without running it:
    {hook: {"scope": "only" | "except" | "any", "tools": [...], "rewrites": bool}}. `ctx.register_hook("hook", f)`
    and helpers called with ("hook", f) are both read; `f` is looked up in every file of the plugin (an imported
    function too). None when the scan's source budget is spent: nothing is concluded from this plugin's code."""
    budget = budget if budget is not None else {"left": SOURCE_SCAN_BYTES}
    files, fresh, read, skipped = [], {}, 0, False
    for path in _python_files(folder):
        stamp, known = _source_digest(path)
        if known is None:
            text = read_text(path, SOURCE_FILE_BYTES)
            if text is None:
                skipped = True   # too large or not a regular file: what it registers is unknown
                continue
            known = _remember_source(path, stamp, text)
            fresh[path] = text
        read += known[1]
        if read > SOURCE_READ_BYTES:
            skipped = True
            break
        files.append((path, path.relative_to(folder).as_posix(), known[0]))
    # the key is the content (each file's digest), never the folder: the same copy in every profile is one entry
    key = hashlib.sha256(repr((skipped, [(name, digest) for _path, name, digest in files])).encode(
        "utf-8", "surrogatepass")).hexdigest()
    memo = budget.setdefault("memo", {})
    if key in memo:   # the same plugin in another profile: read once, and no budget spent again
        return _hooks_copy(memo[key])
    if budget["left"] <= 0:
        return None
    parsed = _HOOKS.get(key)
    if parsed is not None:   # read by an earlier scan: its budget is spent as then, so warm and cold agree
        result, used = parsed
        budget["left"] -= used
        memo[key] = result
        return _hooks_copy(result)
    texts, changed = [], False
    for path, name, _digest in files:
        text = fresh.get(path)
        if text is None:
            text = read_text(path, SOURCE_FILE_BYTES)
            if text is None:   # gone or grown since its stamp was read: this answer is not the key's
                skipped = changed = True
                continue
        texts.append((name, text))
    # Parse only what matters: the files that register hooks, then the files that define the functions they register
    # (and the module-level constants beside them). Text search first; `ast` only on those files.
    registering = [(name, text) for name, text in texts if "hook" in text and "register" in text]
    joined_reg = "\n".join(text for _name, text in registering)
    wanted = set(re.findall(r"_?(?:register\w*hook\w*)\s*\([^)]*?[\"'](?:pre|post|on|transform)_[a-z_]+[\"']\s*,\s*"
                            r"(?:[\w.]+\.)?(\w+)", joined_reg))
    # Wrapper calls like `measured("transform_tool_result", plugin.with_lesson)` pass the real callback after the name.
    wanted.update(re.findall(r"_?(?:register\w*hook\w*)\s*\([^;\n]*?[\"'](?:pre|post|on|transform)_[a-z_]+[\"'][^;\n]*?,\s*"
                             r"\w[\w.]*\([^)\n]*?,\s*(?:[\w.]+\.)?(\w+)\s*\)", joined_reg))
    chosen = {name for name, _text in registering}
    for name, text in texts:
        if name not in chosen and any(re.search(rf"^\s*(?:async\s+)?def\s+{re.escape(function)}\s*\(", text, re.M)
                                      for function in wanted):
            chosen.add(name)
    trees, used = [], 0
    for name, text in texts:
        if name not in chosen:
            continue
        used += len(text)
        if used > SOURCE_PLUGIN_BYTES:
            skipped = True
            break
        try:
            trees.append(ast.parse(text))
        except Exception:   # SyntaxError, RecursionError, MemoryError (deep nesting): skip the file, never fail
            skipped = True
            continue
    budget["left"] -= used
    functions, constants, regexes = {}, {}, {}
    for tree in trees:
        constants.update(_constants(tree))
        regexes.update(_regex_constants(tree))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                functions.setdefault(node.name, node)
    hooks: dict = {}
    for tree in trees:
        for node in ast.walk(tree):
            if not isinstance(node, ast.Call):
                continue
            name = node.func.attr if isinstance(node.func, ast.Attribute) else node.func.id if isinstance(node.func, ast.Name) else ""
            if "hook" not in name.lower():
                continue
            hook = None
            callback = None
            for index, argument in enumerate(node.args[:-1]):
                if isinstance(argument, ast.Constant) and isinstance(argument.value, str) \
                        and _HOOK_NAMES.fullmatch(argument.value):
                    hook = argument.value
                    callback = node.args[index + 1]
                    break
            if hook is None and node.keywords:
                kw_map = {kw.arg: kw.value for kw in node.keywords if kw.arg}
                hook_node = kw_map.get("hook") or kw_map.get("hook_name") or kw_map.get("name") or (
                    node.args[0] if node.args else None
                )
                cb_node = kw_map.get("callback") or kw_map.get("handler") or kw_map.get("fn")
                if isinstance(hook_node, ast.Constant) and isinstance(hook_node.value, str) \
                        and _HOOK_NAMES.fullmatch(hook_node.value) and cb_node is not None:
                    hook, callback = hook_node.value, cb_node
            if hook is None or callback is None:
                continue
            function = _resolve_callback(callback, functions)
            entry = hooks.setdefault(hook, {"scopes": [], "matchers": [], "outcomes": [], "rewrites": False})
            if function is None:
                entry["scopes"].append(("unknown", set()))   # registered with a callback the source does not show
                entry["outcomes"].append("any")
                continue
            try:
                s_kind, s_names, s_matcher = _scope_detail(function, functions, constants, regexes)
                entry["scopes"].append((s_kind, s_names))
                if s_matcher is not None:
                    entry["matchers"].append(s_matcher)
                entry["outcomes"].append(_outcomes(function, functions, constants) if hook in FIRST_WINS else "any")
                entry["rewrites"] = entry["rewrites"] or (hook == "pre_tool_call" and _rewrites_command(function))
            except RecursionError:
                entry["scopes"].append(("unknown", set()))
                entry["outcomes"].append("any")
    result = {}
    for hook, entry in hooks.items():
        kinds = {kind for kind, _names in entry["scopes"]}
        if "unknown" in kinds:
            scope, tools = "unknown", set()
        elif kinds == {"only"}:
            scope, tools = "only", set().union(*(names for _kind, names in entry["scopes"]))
        elif kinds == {"except"} and len(entry["scopes"]) == 1:
            scope, tools = "except", entry["scopes"][0][1]
        else:
            scope, tools = "any", set()
        hook_info: dict = {"scope": scope, "tools": sorted(tools), "rewrites": entry["rewrites"]}
        outcomes_set = set(entry["outcomes"])
        if outcomes_set in ({"ok"}, {"error"}):
            hook_info["outcomes"] = next(iter(outcomes_set))
        if scope == "any" and entry["matchers"] and len(entry["matchers"]) == len(entry["scopes"]):
            hook_info["matcher"] = _merge_matchers(entry["matchers"])
        result[hook] = hook_info
    if skipped and not result:
        result = {"_unread": {"scope": "unknown", "tools": [], "rewrites": False}}
    memo[key] = result
    if not changed:
        _HOOKS.put(key, (result, used))
    return _hooks_copy(result)


# a plugin's source, read once per process and not again while it is the same: .py path -> (stamp, digest, length),
# and content key -> (code_hooks result, bytes parsed). One entry per distinct copy, not per profile.
_SOURCES = _Recent(20_000, keep_first=True)
_HOOKS = _Recent(PLUGIN_MAX * 4)


def _source_digest(path: Path) -> tuple[bytes | None, tuple[str, int] | None]:
    """(stamp, (digest, length)) of a plugin's .py file, the second from _SOURCES while the stamp is the same, else
    None: the file must be read. The stamp is taken before any read, so a change during it is seen next time."""
    try:
        info = os.lstat(path)
    except (OSError, ValueError):
        return None, None
    stamp = _stamp(info) if stat.S_ISREG(info.st_mode) and info.st_size <= SOURCE_FILE_BYTES else None
    cached = _SOURCES.get(os.fspath(path))
    if cached is None or stamp is None or cached[0] != stamp:
        return stamp, None
    return stamp, (cached[1], cached[2])


def _remember_source(path: Path, stamp: bytes | None, text: str) -> tuple[str, int]:
    digest = hashlib.sha256(text.encode("utf-8", "surrogatepass")).hexdigest()
    if stamp is None:
        _SOURCES.pop(os.fspath(path))
    else:
        _SOURCES.put(os.fspath(path), (stamp, digest, len(text)))
    return digest, len(text)


def _hooks_copy(result: dict) -> dict:
    """A remembered result handed out: the caller's to keep, the memo's never changed through it."""
    copied = {}
    for hook, entry in result.items():
        item = {**entry, "tools": list(entry.get("tools") or ())}
        if isinstance(entry.get("matcher"), dict):
            m = entry["matcher"]
            item["matcher"] = {"tools": list(m.get("tools") or ()),
                               "allow_re": [list(p) for p in m.get("allow_re") or ()],
                               "veto_re": [list(p) for p in m.get("veto_re") or ()]}
        copied[hook] = item
    return copied


def _matches_predicate(tool_name: str, matcher: dict) -> bool:
    """Whether `tool_name` can pass a predicate `matcher` (`tools`, `allow_re`, `veto_re`)."""
    folded = (tool_name or "").strip().lower()
    if not folded:
        return False
    exact = {str(t).lower() for t in matcher.get("tools") or ()}
    if folded in exact:
        return True
    base = folded.split("__")[-1] if "__" in folded else folded
    for pat, flags in matcher.get("veto_re") or ():
        try:
            if re.search(pat, base, int(flags)) and base not in exact:
                return False
        except re.error:
            pass
    for pat, flags in matcher.get("allow_re") or ():
        try:
            if re.search(pat, base, int(flags)):
                return True
        except re.error:
            return True
    return False


def overlap(first: dict | None, later: dict | None) -> tuple[str, list[str]]:
    """Whether two transform callbacks can change the same tool call: ("none", []), ("tools", names) or ("any", [])."""
    if not first or not later or "unknown" in (first.get("scope"), later.get("scope")):
        return "unknown", []
    # Disjoint outcomes (`ok` vs `error`): one runs only on succeeding calls and the other only on failing/blocked ones
    if {first.get("outcomes", "any"), later.get("outcomes", "any")} == {"ok", "error"}:
        return "none", []
    a, b = first.get("scope"), later.get("scope")
    x, y = set(first.get("tools") or ()), set(later.get("tools") or ())
    ma, mb = first.get("matcher"), later.get("matcher")
    if a == "only" and b == "only":
        shared = x & y
    elif a == "only" and b == "except":
        shared = x - y
    elif a == "except" and b == "only":
        shared = y - x
    elif a == "only":
        shared = {t for t in x if _matches_predicate(t, mb)} if isinstance(mb, dict) else x
    elif b == "only":
        shared = {t for t in y if _matches_predicate(t, ma)} if isinstance(ma, dict) else y
    else:
        return "any", []
    return ("tools", sorted(shared)) if shared else ("none", [])


def load_order(items: list[dict]) -> list[dict]:
    """Hermes 0.23.1's load order of enabled plugins (plugins_manifest.resolve_plugin_load_order): waves of
    requires_plugins, alphabetical by manifest name within each; a cycle falls back to alphabetical for all."""
    import graphlib

    by_name = {item["name"]: item for item in items}
    sorter = graphlib.TopologicalSorter({name: {dep for dep in item.get("requires") or () if dep in by_name and dep != name}
                                         for name, item in by_name.items()})
    try:
        sorter.prepare()
        order = []
        while sorter.is_active():
            ready = sorted(sorter.get_ready())
            order.extend(ready)
            sorter.done(*ready)
    except graphlib.CycleError:
        order = sorted(by_name)
    return [by_name[name] for name in order]


def _apply_known_transforms(hooks: dict | None, meta: dict, folder_name: str, known_plugins: dict) -> dict | None:
    """Refine `transform_tool_result` scope from verified `knowledge/plugins.json` metadata when static AST analysis
    left the scope broad (`any` or `unknown` without a predicate matcher)."""
    if hooks is None:
        return None
    note = known_plugins.get(meta["name"]) or known_plugins.get(folder_name)
    transforms = note.get("transforms") if isinstance(note, dict) else None
    if not (isinstance(transforms, list) and transforms):
        return hooks
    existing = hooks.get("transform_tool_result")
    has_transform = isinstance(existing, dict) or "transform_tool_result" in (meta.get("provides_hooks") or ())
    if not has_transform:
        return hooks
    if isinstance(existing, dict) and existing.get("scope") in ("only", "except"):
        return hooks
    if isinstance(existing, dict) and isinstance(existing.get("matcher"), dict):
        return hooks
    refined = {"scope": "only", "tools": sorted({str(t) for t in transforms if isinstance(t, str) and t}),
               "rewrites": False}
    if isinstance(existing, dict) and existing.get("outcomes") in ("ok", "error"):
        refined["outcomes"] = existing["outcomes"]
    hooks = dict(hooks)
    hooks["transform_tool_result"] = refined
    return hooks


def _plugins_of(home: Path, enabled, disabled, bundled: Path | None, *, now: float, budget: dict) -> tuple[list, list]:
    """The plugins a profile has (its own folder, and the bundled ones it enables) and leftover install folders."""
    from .ecosystem import knowledge

    known_plugins = (knowledge().get("plugins") or {})
    found, leftovers = [], []
    sources = [("profile", Path(home) / "plugins")]
    if bundled is not None:
        sources.append(("bundled", Path(bundled)))
    for origin, base in sources:
        if origin == "profile" and not _is_dir(base):
            continue
        for entry in _entries(base, PLUGIN_MAX * 3):
            if credential_file(entry.name):   # a credential file beside the plugins: never looked at
                continue
            path = Path(entry.path)
            if origin == "profile" and _LEFTOVER.fullmatch(entry.name):
                if not _is_dir(path):
                    continue
                size, newest = _size(path, 2000)
                try:
                    newest = max(newest, os.lstat(path).st_mtime)
                except OSError:
                    pass
                if now - newest > LEFTOVER_DAYS * 86_400:
                    leftovers.append({"folder": entry.name, "bytes": size, "age_days": round((now - newest) / 86_400)})
                continue
            if entry.name.startswith((".", "_")) or not _PLUGIN.fullmatch(entry.name):
                continue
            linked = entry.is_symlink()
            if not (linked and origin == "profile" and path.is_dir()) and not _is_dir(path):
                continue
            meta = manifest(path)
            if meta is None:
                continue
            keys = {entry.name, meta["name"]}
            if keys & set(disabled):
                state = "disabled"
            elif enabled is not None and keys & set(enabled):
                state = "enabled"
            else:
                state = "not_loaded"
            if origin == "bundled" and state != "enabled":
                continue   # bundled plugins the profile does not turn on are part of Hermes, not of the profile
            repo, sha = git_origin(path) if origin == "profile" and not linked else ("", "")
            size, newest = _size(path) if origin == "profile" and not linked else (0, 0.0)
            record = install_record(home, meta["name"], entry.name) if origin == "profile" else {}
            hooks = _apply_known_transforms(code_hooks(path, budget), meta, entry.name, known_plugins) \
                if state == "enabled" else {}
            found.append({"folder": entry.name, "name": meta["name"], "version": meta["version"], "kind": meta["kind"],
                          "description": meta["description"], "declared_hooks": meta["provides_hooks"],
                          "requires": meta["requires_plugins"], "origin": origin, "state": state, "repo": repo,
                          "sha": sha, "bytes": size, "changed": newest, "linked": linked,
                          "source": str(record.get("source") or "")[:300], "allow_removed": record.get("allow_removed") is True,
                          "pinned": str(record.get("pinned") or "")[:40],
                          "hooks": hooks})
            if len(found) >= PLUGIN_MAX:
                break
    return found, leftovers


# ── skills ───────────────────────────────────────────────────────────────────────────────────────────────────────
def _front(text: str) -> tuple[str, str, str]:
    """(name, description, body) of a SKILL.md."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return "", "", text
    stop = next((index for index, line in enumerate(lines[1:80], 1) if line.strip() == "---"), None)
    if stop is None:
        return "", "", text
    name = description = ""
    for line in lines[1:stop]:
        if line.startswith("name:"):
            name = line.split(":", 1)[1].strip().strip("'\"")[:96]
        elif line.startswith("description:"):
            description = line.split(":", 1)[1].strip().strip("'\"")[:400]
    return name, description, "\n".join(lines[stop + 1:])


def _iso(value) -> float | None:
    if not isinstance(value, str) or not value:
        return None
    try:
        from datetime import datetime

        stamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if stamp.tzinfo is None:
            from datetime import timezone

            stamp = stamp.replace(tzinfo=timezone.utc)
        return stamp.timestamp()
    except (ValueError, OverflowError, OSError):
        return None


def _bundled(base: Path) -> set[str]:
    """The skills Hermes ships and keeps in every profile (`skills/.bundled_manifest`, `name:hash` lines): Hermes'
    own, re-synced on update, so never the owner's to archive, merge or share."""
    text = read_text(base / ".bundled_manifest", 512 * 1024) or ""
    return {line.split(":", 1)[0].strip() for line in text.splitlines() if line.strip()}


_SKIP_FOLDERS = frozenset(("node_modules", "venv", "__pycache__", "dist", "build"))
_DIR, _FILE, _OTHER = 1, 2, 0
_NOTHING: tuple = ((), b"")
_LEAF: tuple = (("SKILL.md",), bytes((_FILE,)))
# skills/ of a profile -> {folder under it: (stamp, names, kinds)} as its last walk listed them, _FOLDERS_KEPT folders
# at most in all (past that, a profile's tree is listed each time). A folder whose stamp
# is the same lists the same entries (adding, removing or renaming one changes its mtime), so an unchanged tree is
# walked with one lstat per folder and no listing; each walk keeps only the folders it went through.
_TREES = _Recent(_FOLDERS_KEPT, weight=len, keep_first=True)


def _listing(folder: str, key: str, before: dict, after: dict, limit: int) -> tuple[tuple, bytes]:
    """(names, kinds) of a real folder's entries as _entries gives them (safe names, the first `limit`, by name),
    from `before` while the folder's stamp is the same; what can be kept goes to `after`. A link or anything but a
    folder lists nothing."""
    try:
        info = os.lstat(folder)
    except (OSError, ValueError):
        return _NOTHING
    if not stat.S_ISDIR(info.st_mode):
        return _NOTHING
    stamp = _stamp(info)
    cached = before.get(key)
    if cached is not None and stamp is not None and cached[0] == stamp:
        after[key] = cached
        return cached[1], cached[2]
    items, intern = [], sys.intern
    try:
        with os.scandir(folder) as found:
            for entry in found:
                if not safe_name(entry.name):
                    continue
                try:   # the type of the entry itself (d_type where the system gives it): a link is neither; what
                    # the walk skips by name (hidden, a credential file) is never looked at
                    kind = _OTHER if entry.name.startswith(".") or credential_file(entry.name) else (
                        _DIR if entry.is_dir(follow_symlinks=False) else
                        _FILE if entry.is_file(follow_symlinks=False) else _OTHER)
                except OSError:
                    kind = _OTHER
                items.append((intern(entry.name), kind))
                if len(items) >= limit:
                    break
    except OSError:
        return _NOTHING
    items.sort()
    names, kinds = tuple(name for name, _kind in items), bytes(kind for _name, kind in items)
    if (names, kinds) == _LEAF:   # most folders of a skills tree: one shared listing, not one each
        names, kinds = _LEAF
    if stamp is not None:
        after[key] = (stamp, names, kinds)
    return names, kinds


def _path_order(path: str) -> list[str]:
    """The order of Path objects (by parts, case-folded where the system ignores case), for plain strings."""
    return os.path.normcase(path).split(os.sep)


def _skill_paths(base: str) -> list[str]:
    """_skill_files as plain strings (no Path built per entry), in the same order."""
    found, seen = [], 0
    before, after = _TREES.get(base) or {}, {}
    stack = [(base, "", 0)]
    join = os.path.join
    while stack and seen < SKILL_WALK_MAX and len(found) < SKILL_MAX:
        folder, key, depth = stack.pop()
        names, kinds = _listing(folder, key, before, after, 5000)
        for name, kind in zip(names, kinds):
            seen += 1
            if name.startswith("."):
                continue
            if kind == _DIR and depth < 5 and name not in _SKIP_FOLDERS:
                stack.append((join(folder, name), f"{key}/{name}" if key else name, depth + 1))
            elif kind == _FILE and name == "SKILL.md" and depth > 0:
                found.append(join(folder, name))
    _TREES.put(base, after)
    found.sort(key=_path_order)
    return found


def _skill_files(base: Path) -> list[Path]:
    """SKILL.md files under skills/, at most 5 folders deep, hidden folders (.archive, .hub) and links left out."""
    return [Path(path) for path in _skill_paths(os.fspath(base))]


# SKILL.md path -> (stamp, name, description, sha, body sha), at most SKILLS_KEPT (about 0.7 KB each). When full it
# keeps the skills it has and caches no more: a scan reads in the same order each time, so the first SKILLS_KEPT stay
# found (an LRU, or a cache cleared when full as up to 0.12.0, read in a cycle larger than itself keeps nothing).
# A whole scan trims it to what it read.
_SKILL_CACHE = _Recent(SKILLS_KEPT, keep_first=True)


def _skill_text(path: Path | str) -> tuple[str, str, str, str] | None:
    """(name, description, sha, body sha) of a SKILL.md, from the cache while its stamp is the same."""
    key = os.fspath(path)
    try:
        info = os.lstat(key)
    except (OSError, ValueError):
        return None
    stamp = _stamp(info)
    cached = _SKILL_CACHE.get(key)
    if cached is not None and stamp is not None and cached[0] == stamp:
        return cached[1:]
    text = read_text(key, 256 * 1024)
    if text is None:
        _SKILL_CACHE.pop(key)
        return None
    name, description, body = _front(text)
    parsed = (name, description, hashlib.sha256(text.encode()).hexdigest()[:16],
              hashlib.sha256(body.strip().encode()).hexdigest()[:16])
    if stamp is None:
        _SKILL_CACHE.pop(key)
    else:
        _SKILL_CACHE.put(key, (stamp, *parsed))
    return parsed


def _hub_installed(base: Path) -> set[str]:
    """Skills installed from the Hermes Skills Hub (`skills/.hub/lock.json`), kept as reference libraries by choice."""
    raw = read_text(base / ".hub" / "lock.json", 2 * 1024 * 1024)
    if not raw:
        return set()
    try:
        data = json.loads(raw)
    except ValueError:
        return set()
    items = data.get("installed") if isinstance(data, dict) else None
    if isinstance(items, dict):
        return {str(k) for k in items} | {
            str(v.get("name")) for v in items.values() if isinstance(v, dict) and v.get("name")
        }
    if isinstance(items, list):
        return {str(v.get("name") or v.get("slug") or "") for v in items if isinstance(v, dict)} - {""}
    return set()


def _skills_of(home: Path) -> list[dict]:
    base = Path(home) / "skills"
    if not _is_dir(base):
        return []
    bundled = _bundled(base)
    hub = _hub_installed(base)
    usage_path = base / ".usage.json"
    usage_unreadable = False
    usage: dict = {}
    if os.path.lexists(usage_path):
        raw_usage = read_text(usage_path, 8 * 1024 * 1024)
        if raw_usage is None:
            usage_unreadable = True
        else:
            try:
                parsed_usage = json.loads(raw_usage or "{}")
                if isinstance(parsed_usage, dict):
                    usage = parsed_usage
                else:
                    usage_unreadable = True
            except ValueError:
                usage_unreadable = True
    found = []
    root = os.fspath(base)
    cut, dirname, basename = len(root) + 1, os.path.dirname, os.path.basename
    for path in _skill_paths(root):
        parsed = _skill_text(path)
        if parsed is None:
            continue
        name, description, sha, body_sha = parsed
        parent = dirname(path)
        folder = basename(parent)
        relative = parent[cut:] if os.sep == "/" else parent[cut:].replace(os.sep, "/")
        skill_name = name or folder
        record = None
        for candidate_key in (skill_name, folder, relative):
            if candidate_key and isinstance(usage.get(candidate_key), dict):
                record = usage[candidate_key]
                break
        record = record or {}
        activity = [ts for ts in (_iso(record.get("last_used_at")), _iso(record.get("last_viewed_at")),
                                  _iso(record.get("last_patched_at"))) if ts is not None]
        is_hub = record.get("created_by") == "installed" or skill_name in hub or folder in hub or relative in hub
        found.append({"folder": folder, "path": relative, "name": skill_name,
                      "description": description, "sha": sha, "body_sha": body_sha,
                      "last_used": max(activity) if activity else None, "created": _iso(record.get("created_at")),
                      "uses": record.get("use_count") if type(record.get("use_count")) is int else 0,
                      "pinned": record.get("pinned") is True, "locked": record.get("locked") is True,
                      "installed": is_hub, "usage_unreadable": usage_unreadable,
                      "bundled": folder in bundled or skill_name in bundled or skill_name == "plan",
                      "state": record.get("state") if isinstance(record.get("state"), str) else "active"})
    return found


# ── the scan ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _own_transform(home: Path, config) -> bool:
    """Whether this plugin's own transform hook returns text in that profile (tool_hints on, lessons not off), read
    as the plugin there would read it: its settings in config.yaml over its settings.json."""
    try:
        from .cli import effective_settings
        from .evolve import options

        opts = options(effective_settings(home, config if isinstance(config, dict) else {}),
                       config if isinstance(config, dict) else {}, strict=False)
        return bool(opts["tool_hints"] and opts["lessons"] != "off")
    except Exception:
        return False


def _created(home: Path) -> float | None:
    """When a profile folder was made, as near as the system tells (Hermes records no creation date): its birth time
    where the file system keeps one (macOS, Windows, BSD), else the oldest change time (ctime) of the folder and of
    what lies directly in it (a credential file left out, never looked at). A copy keeps a file's modification time
    (`hermes profile create --clone` copies config.yaml, .env and SOUL.md) but never its change time, so a profile made
    minutes ago never looks old. None when the folder cannot be read."""
    try:
        info = os.lstat(home)
    except (OSError, ValueError):
        return None
    birth = getattr(info, "st_birthtime", None)
    if isinstance(birth, (int, float)) and birth > 0:
        return float(birth)
    oldest = info.st_ctime
    for entry in _entries(Path(home), 2000):
        if credential_file(entry.name):
            continue
        try:
            oldest = min(oldest, entry.stat(follow_symlinks=False).st_ctime)
        except OSError:
            continue
    return float(oldest)


def _evolution_turns(home: Path, *, now: float, days: int) -> int:
    """Turns or tool-call days recorded in `evolution.sqlite3` for subagent-only worker profiles (such as `profile_routes`
    targets) whose turns run under the parent's `state.db` instead of creating local `state.db` session rows."""
    db_path = Path(home) / "evolution" / "evolution.sqlite3"
    if not db_path.is_file():
        return 0
    import sqlite3

    from .experience import day_offset

    since_day = day_offset(now, days - 1)
    conn = None
    try:
        conn = sqlite3.connect(db_path.resolve().as_uri() + "?mode=ro", uri=True, timeout=0.2)
        turns = int(conn.execute("SELECT COALESCE(SUM(turns), 0) FROM turn_daily WHERE day >= ?", (since_day,)).fetchone()[0] or 0)
        if turns > 0:
            return turns
        calls = int(conn.execute("SELECT COALESCE(SUM(calls), 0) FROM tool_daily WHERE day >= ?", (since_day,)).fetchone()[0] or 0)
        return 1 if calls > 0 else 0
    except Exception:
        return 0
    finally:
        if conn is not None:
            try:
                conn.close()
            except Exception:
                pass


def scan_profile(name: str, home: Path, *, now: float, read_config, bundled: Path | None, sessions,
                 budget: dict | None = None) -> dict:
    config = read_config(home)
    enabled, disabled = _plugin_lists(config)
    plugins, leftovers = _plugins_of(home, enabled, disabled, bundled, now=now,
                                     budget=budget if budget is not None else {"left": SOURCE_SCAN_BYTES})
    section = config.get("plugins") if isinstance(config, dict) else None
    entries = section.get("entries") if isinstance(section, dict) else None
    entries = entries if isinstance(entries, dict) else {}
    sess_7d = sessions(home, since=now - 7 * 86_400) or 0
    sess_30d = sessions(home, since=now - IDLE_PROFILE_DAYS * 86_400) or 0
    if sess_7d == 0:
        sess_7d = _evolution_turns(home, now=now, days=7)
    if sess_30d == 0:
        sess_30d = max(sess_7d, _evolution_turns(home, now=now, days=IDLE_PROFILE_DAYS))
    return {"profile": name, "home": str(home),
            # a profile Hermes never configured has no config.yaml: nothing is proposed or run for it
            "config_read": isinstance(config, dict) and (Path(home) / "config.yaml").is_file(),
            "sessions_7d": sess_7d,
            "sessions_30d": sess_30d,
            "created": _created(home),
            "plugins": plugins, "leftovers": leftovers, "skills": _skills_of(home),
            "self": has_plugin(home, config),
            "self_installed": _is_plugin_dir(Path(home) / "plugins" / PLUGIN_ID),
            # the plugin's data folder outlives `hermes plugins remove`: the plugin was there and the owner removed it
            "self_data": os.path.lexists(Path(home) / "evolution" / "evolution.sqlite3"),
            "self_disabled": PLUGIN_ID in disabled,
            "self_configured": isinstance(entries, dict) and PLUGIN_ID in entries,
            "own_transform": _own_transform(home, config) if has_plugin(home, config) else False}


def scan(root: Path, *, now: float | None = None, read_config=None, bundled: Path | None = None,
         sessions=None, deadline: float | None = None, only: str | None = None) -> dict:
    """Every profile of the Hermes at `root` (or only the profile `only`): its plugins, leftover installs, skills
    and use. Read only. ScanTimeout past `deadline` (time.monotonic)."""
    from .ecosystem import hermes_source

    now = time.time() if now is None else now
    read_config = read_config or _read_config
    if bundled is None:
        source = hermes_source()
        bundled = source / "plugins" if source is not None else None
    if sessions is None:
        from .status import _sessions as sessions
    rows, budget = [], {"left": SOURCE_SCAN_BYTES}
    caches = (_TREES, _SKILL_CACHE, _SOURCES, _HOOKS)
    started = [cache.touched for cache in caches]
    for name, home in profiles(root):
        if only is not None and name != only:
            continue
        if deadline is not None and time.monotonic() > deadline:
            raise ScanTimeout(name)
        rows.append(scan_profile(name, home, now=now, read_config=read_config, bundled=bundled, sessions=sessions,
                                 budget=budget))
    if only is None:   # the whole Hermes was read: what it did not use (a skill, a plugin gone since) is let go
        for cache, mark in zip(caches, started):
            cache.trim(cache.touched - mark)
    return {"at": now, "root": str(root), "profiles": rows, "complete": budget["left"] > 0}


# ── findings ─────────────────────────────────────────────────────────────────────────────────────────────────────
def _words(text: str) -> set[str]:
    return set(_WORD.findall(text.casefold()))


def similar_pairs(word_sets: list[set[str]], bodies: list[str] | None = None,
                  threshold: float | None = None) -> list[tuple[int, int]]:
    """(i, j) with i < j for every two word sets whose Jaccard similarity is at least `threshold` (SIMILAR), leaving
    out pairs with the same body. Each set becomes an int bitmask over the words seen, so a pair costs an AND, an OR
    and a popcount instead of two set operations: the same pairs, several times faster on a few hundred skills."""
    threshold = SIMILAR if threshold is None else threshold
    positions: dict[str, int] = {}
    masks, sizes = [], []
    for words in word_sets:
        mask = 0
        for word in words:
            mask |= 1 << positions.setdefault(word, len(positions))
        masks.append(mask)
        sizes.append(len(words))
    # By size, smallest first: a set this size can only reach the threshold with sets up to size / threshold, so the
    # inner loop stops there instead of looking at every later set.
    order = sorted((index for index in range(len(masks)) if sizes[index]), key=sizes.__getitem__)
    found = []
    for position, left in enumerate(order):
        a, size_a = masks[left], sizes[left]
        widest = size_a / threshold
        for right in order[position + 1:]:
            size_b = sizes[right]
            if size_b > widest:
                break
            shared = (a & masks[right]).bit_count()
            if shared and shared >= threshold * (size_a + size_b - shared) \
                    and not (bodies is not None and bodies[left] == bodies[right]):
                found.append((left, right) if left < right else (right, left))
    found.sort()
    return found



def _finding(kind: str, profile: str, subject: str, *, risk: str, evidence: dict, command: str = "", key: str = "") -> dict:
    return {"code": (f"env:{kind}:{profile}:{subject}" + (f":{key}" if key else ""))[:240], "kind": kind, "risk": risk,
            "subject": f"{profile}/{subject}" if subject else profile, "evidence": {"profile": profile, **evidence},
            "command": command}


def _cmd(profile: str, args: str) -> str:
    return f"hermes -p {profile} {args}"   # always the profile by name: a pinned active profile never changes it


def _q(name: str) -> str:
    import shlex

    return shlex.quote(name)   # a skill folder may hold spaces or shell characters: safe to paste


def _protected(item: dict, notes: dict) -> bool:
    note = notes.get(item["name"]) or notes.get(item["folder"]) or {}
    return item["name"] == PLUGIN_ID or isinstance(note, dict) and note.get("protect") is True


def _semver_key(text: str) -> tuple[tuple[int, ...], int, tuple[tuple[int, int | str], ...]] | None:
    """SemVer 2.0 comparison key: `(numeric_core, is_release, prerelease_parts)`. A final release (`is_release=1`)
    sorts above any prerelease of the same core (`1.0.0 > 1.0.0-rc.1`), and build metadata (`+...`) is ignored."""
    cleaned = str(text or "").strip().lstrip("vV").split("+", 1)[0]
    if not cleaned:
        return None
    core_str, sep, pre_str = cleaned.partition("-")
    core_parts = core_str.split(".")
    if not core_parts or not all(part.isdigit() for part in core_parts):
        return None
    core = tuple(int(part) for part in (core_parts + ["0", "0", "0"])[:4])
    if not sep:
        return core, 1, ()
    pre = tuple((0, int(p)) if p.isdigit() else (1, p) for p in pre_str.split("."))
    return core, 0, pre


def _newer(candidate: str, current: str) -> bool:
    cand_key, curr_key = _semver_key(candidate), _semver_key(current)
    if cand_key is None or curr_key is None:
        return False
    return cand_key > curr_key


def _self_install(source: list | None) -> str:
    """`plugins install …` for this plugin in another profile: the code the lead runs (fleet_update.source: its catalog
    name, or this repository at its commit), else the catalog name."""
    if source and len(source) == 3:
        return f"plugins install {source[0]} --enable {source[1]} {source[2]}"
    return f"plugins install {(source or [PLUGIN_ID])[0]} --enable"


def profile_findings(row: dict, catalog: dict, known: dict, *, now: float, fleet: dict | None = None,
                     self_sha: str = "", self_source: list | None = None) -> list[dict]:
    """The situations of one profile. `self_source`: fleet_update.source() of the lead."""
    from .ecosystem import obsolete, removed_reason

    notes = known.get("plugins") or {}
    fleet = fleet or {"seen": [], "skip": []}
    profile, found = row["profile"], []
    on = load_order([item for item in row["plugins"] if item["state"] == "enabled"])
    # On Hermes' kill list: Hermes already refuses to load it (unless it was installed with --allow-removed); the
    # removal is the owner's.
    for item in row["plugins"]:
        if item["origin"] != "profile":
            continue
        reason = removed_reason(item, catalog, home=Path(row["home"]))
        if reason:
            found.append(_finding("plugin_removed", profile, item["name"], risk="high",
                                  evidence={"reason": reason, "state": item["state"], "allowed": item["allow_removed"],
                                            "folder": item["folder"]},
                                  command=_cmd(profile, f"plugins remove {item['name']}")))
    removed_names = {item["subject"].split("/", 1)[1] for item in found}
    for item in row["plugins"]:
        if item["origin"] != "profile" or item["name"] in removed_names:
            continue   # a plugin on the kill list is said once, as such
        note = obsolete(item, known)
        if note:
            found.append(_finding("plugin_obsolete", profile, item["name"],
                                  risk="low" if note.get("state") == "unmaintained" else "medium",
                                  evidence={"state": note.get("state"), "basis": note.get("basis"),
                                            "replacement": note.get("superseded_by") or [], "loaded": item["state"]},
                                  command=_cmd(profile, f"plugins remove {item['name']}")))
    # Transform hooks: Hermes keeps the first result of each call, in its load order; a conflict is two plugins that
    # can change the same tool's result.
    for hook in FIRST_WINS:
        users = []
        for item in on:
            hooks = item["hooks"]
            if hooks is None:
                continue   # not read (the scan's source budget): nothing is concluded
            if hook in hooks or hook in item["declared_hooks"] or "_unread" in hooks:
                if item["name"] == PLUGIN_ID and not row.get("own_transform"):
                    continue   # its transform returns nothing here (tool_hints off)
                users.append(item)
        for index, first in enumerate(users):
            for later in users[index + 1:]:
                verdict, shared = overlap(first["hooks"].get(hook) or first["hooks"].get("_unread"),
                                          later["hooks"].get(hook) or later["hooks"].get("_unread"))
                if verdict == "none":
                    continue   # different tools: both changes apply
                evidence = {"hook": hook, "first": first["name"], "later": later["name"], "tools": shared,
                            "first_scope": (first["hooks"].get(hook) or {}).get("scope", "any"),
                            "first_tools": (first["hooks"].get(hook) or {}).get("tools", []),
                            "later_scope": (later["hooks"].get(hook) or {}).get("scope", "any"),
                            "later_tools": (later["hooks"].get(hook) or {}).get("tools", [])}
                key = f"{hook}:{first['name']}:{later['name']}"
                if verdict == "unknown":
                    found.append(_finding("plugin_transform_unclear", profile, later["name"], key=key, risk="low",
                                          evidence=evidence, command=_cmd(profile, "plugins list")))
                elif PLUGIN_ID in (first["name"], later["name"]):
                    other = later if first["name"] == PLUGIN_ID else first
                    found.append(_finding("plugin_hints_overlap", profile, other["name"], key=key, risk="medium",
                                          evidence={**evidence, "other": other["name"]},
                                          command=_cmd(profile, f"config set plugins.entries.{PLUGIN_ID}.settings.tool_hints false")))
                elif _protected(first, notes) and _protected(later, notes):
                    found.append(_finding("plugin_transform_protected", profile, later["name"], key=key, risk="medium",
                                          evidence=evidence, command=_cmd(profile, "plugins list")))
                else:
                    off = first if _protected(later, notes) else later
                    found.append(_finding("plugin_transform_overlap", profile, off["name"], key=key,
                                          risk="high" if _protected(later, notes) else "medium",
                                          evidence={**evidence, "off": off["name"],
                                                    "protected": _protected(later, notes)},
                                          command=_cmd(profile, f"plugins disable {off['name']}")))
    # Two plugins doing one job: rewriting the terminal's commands, or a role only one should fill.
    rewriters = [item for item in on if item["hooks"] and (item["hooks"].get("pre_tool_call") or {}).get("rewrites")
                 and ((item["hooks"]["pre_tool_call"].get("scope") == "only" and "terminal" in item["hooks"]["pre_tool_call"]["tools"])
                      or item["hooks"]["pre_tool_call"].get("scope") != "only")]
    groups = [("terminal_rewrite", rewriters)]
    roles: dict[str, list] = {}
    for item in on:
        note = notes.get(item["name"]) or notes.get(item["folder"])
        if isinstance(note, dict) and note.get("exclusive") and isinstance(note.get("role"), str) \
                and note["role"] != "terminal_rewrite":
            roles.setdefault(note["role"], []).append(item)
    groups += sorted(roles.items())
    for role, items in groups:
        if len(items) < 2:
            continue
        keep = next((item for item in items if _protected(item, notes)), items[0])
        for item in items:
            if item is keep or _protected(item, notes):
                continue
            found.append(_finding("plugin_duplicate", profile, item["name"], risk="medium",
                                  evidence={"role": role, "keep": keep["name"], "plugins": [entry["name"] for entry in items]},
                                  command=_cmd(profile, f"plugins disable {item['name']}")))
    # Installed and never loaded: disk and confusion for nothing.
    idle = [item for item in row["plugins"] if item["origin"] == "profile" and item["state"] != "enabled"
            and item["name"] != PLUGIN_ID and now - (item["changed"] or now) > IDLE_PLUGIN_DAYS * 86_400]
    if idle:
        found.append(_finding("plugin_unused", profile, "", risk="low",
                              evidence={"plugins": [{"name": item["name"], "state": item["state"],
                                                     "mb": round(item["bytes"] / 2**20, 1)} for item in idle][:30],
                                        "count": len(idle), "mb": round(sum(item["bytes"] for item in idle) / 2**20, 1),
                                        "commands": [_cmd(profile, f"plugins remove {item['name']}") for item in idle][:30]},
                              command=_cmd(profile, f"plugins remove {idle[0]['name']}")))
    for item in row["leftovers"]:
        found.append(_finding("plugin_leftover", profile, item["folder"], risk="low",
                              evidence={"mb": round(item["bytes"] / 2**20, 1), "age_days": item["age_days"]}))
    # This plugin where the profile is used: installed by the Mode auto only where it never was (never found there,
    # not turned off, never configured); anywhere else the owner decided, and it is only said.
    if not row["self"] and row["sessions_7d"] > 0 and row["config_read"]:
        decided = row["self_disabled"] or row["self_installed"] or row["self_configured"] or row.get("self_data", True) \
            or profile in fleet["seen"]
        if decided:
            found.append(_finding("self_off", profile, PLUGIN_ID, risk="low",
                                  evidence={"sessions_7d": row["sessions_7d"], "disabled": row["self_disabled"],
                                            "installed": row["self_installed"]},
                                  command=_cmd(profile, f"plugins enable {PLUGIN_ID}" if row["self_installed"]
                                               else _self_install(self_source))))
        else:
            # the code the lead runs: its catalog name (the reviewed pin) or this repository at the lead's commit
            found.append(_finding("self_missing", profile, PLUGIN_ID, risk="low",
                                  evidence={"sessions_7d": row["sessions_7d"]},
                                  command=_cmd(profile, _self_install(self_source))))
    # unused for 30 days only when it is at least that old: a profile made minutes ago has had no session yet (a row
    # stored by an older version has no date: as before); a date that cannot be read says nothing
    created = row.get("created", 0)
    if row["sessions_30d"] == 0 and profile != "default" and row["config_read"] \
            and created is not None and now - created >= IDLE_PROFILE_DAYS * 86_400:
        found.append(_finding("profile_idle", profile, "", risk="low",
                              evidence={"days": IDLE_PROFILE_DAYS, "plugins": len(on), "skills": len(row["skills"])},
                              command="hermes profile list"))
    # Skills (Hermes' bundled ones left out): unused, the same text twice, near twins.
    skills = [item for item in row["skills"] if item["state"] == "active" and not item.get("bundled")]
    unused = [item for item in skills if not (item["pinned"] or item["locked"] or item.get("installed")
                                              or item.get("usage_unreadable"))
              and now - (item["last_used"] or item["created"] or now) > UNUSED_SKILL_DAYS * 86_400]
    if unused:
        unused.sort(key=lambda item: item["last_used"] or item["created"] or 0)
        found.append(_finding("skills_unused", profile, "", risk="low",
                              evidence={"count": len(unused), "days": UNUSED_SKILL_DAYS, "total": len(skills),
                                        "skills": [item["folder"] for item in unused][:40]},
                              command=_cmd(profile, f"curator archive {_q(unused[0]['name'] or unused[0]['folder'])}")))
    by_text: dict[str, list] = {}
    for item in skills:
        by_text.setdefault(item["body_sha"], []).append(item)
    for group in by_text.values():
        if len(group) > 1:
            group.sort(key=lambda item: (-(item["uses"] or 0), item["folder"]))
            found.append(_finding("skills_duplicate", profile, group[1]["folder"], risk="low",
                                  evidence={"keep": group[0]["folder"], "copies": [item["folder"] for item in group],
                                            "used": bool(group[0]["uses"])},
                                  command=_cmd(profile, f"curator archive {_q(group[1]['name'] or group[1]['folder'])}")))
    ordered = sorted(skills, key=lambda item: item["folder"])[:400]
    pairs = similar_pairs([_words(item["description"] or item["name"]) for item in ordered],
                          [item["body_sha"] for item in ordered])
    pairs = [(ordered[left]["folder"], ordered[right]["folder"]) for left, right in pairs]
    if pairs:
        found.append(_finding("skills_similar", profile, "", risk="low",
                              evidence={"pairs": [list(pair) for pair in pairs[:15]], "count": len(pairs)},
                              command=_cmd(profile, "curator run --consolidate --dry-run")))
    return found


SELF_URL = f"https://github.com/{REPOSITORY}.git"


def _bring_current(profile: str, pinned: bool, sha: str = "") -> str:
    """The command that brings this plugin's copy in `profile` to current code. Hermes keeps a pin when a plugin is
    installed again without --ref (it reinstalls the pinned commit) and `plugins update` refuses a pinned copy, so a
    pin moves with `--ref <commit>`: the lead's own commit when known (the code the owner runs there, never one the
    plugin picks), else `hermes evolution update`, which does the same from the profile it runs in."""
    if pinned:
        if _SHA.fullmatch(sha or ""):
            return _cmd(profile, f"plugins install {SELF_URL} --force --ref {sha}")
        return f"hermes evolution update --profiles {profile}"
    return _cmd(profile, f"plugins update {PLUGIN_ID}")


def _update_command(name: str, item: dict) -> str:
    if name == PLUGIN_ID and item.get("pinned"):
        return _bring_current(item["profile"], True)   # `plugins update` refuses a pinned install ("is pinned to")
    return _cmd(item["profile"], f"plugins update {name}")


def _self_drift(reading: dict, self_sha: str, *, already=()) -> list[dict]:
    """Profiles whose copy of this plugin is pinned to a commit, or runs another commit than the lead's (the same
    version string can hide different code): one finding, with the reinstall command for each."""
    rows, lead_version = [], ""
    for row in reading.get("profiles") or ():
        for item in row.get("plugins") or ():
            if item.get("origin") != "profile" or item.get("linked") or PLUGIN_ID not in (item.get("name"), item.get("folder")):
                continue
            if self_sha and item.get("sha") == self_sha:
                lead_version = lead_version or str(item.get("version") or "")
            same_commit = bool(self_sha and item.get("sha") == self_sha
                               and (not item.get("pinned") or item.get("pinned") == self_sha))
            reason = "" if same_commit else ("pinned" if item.get("pinned") else (
                "self_skew" if self_sha and item.get("sha") and item["sha"] != self_sha else ""))
            if reason and row["profile"] not in already:
                rows.append({"profile": row["profile"], "installed": item.get("version") or "?", "reason": reason,
                             "pinned": item.get("pinned") or "", "sha": (item.get("sha") or "")[:12]})
    if not rows:
        return []
    reasons = sorted({item["reason"] for item in rows})
    commands = [_bring_current(item["profile"], item["reason"] == "pinned", self_sha) for item in rows]
    return [_finding("plugin_update", "all", PLUGIN_ID, risk="medium" if "pinned" in reasons else "low", key="drift",
                     evidence={"catalog": lead_version or "?", "tier": "lead", "reason": reasons[0] if len(reasons) == 1
                               else "pinned", "reasons": reasons, "lead_sha": self_sha[:12], "profiles": rows[:20],
                               "count": len(rows), "commands": commands[:20]},
                     command=commands[0])]


def findings(reading: dict, catalog: dict, known: dict, *, now: float | None = None, fleet: dict | None = None,
             self_sha: str = "", self_source: list | None = None) -> list[dict]:
    """The situations of the playbook found in a scan, most important first."""
    from .ecosystem import lookup

    now = time.time() if now is None else now
    found: list[dict] = []
    copies: dict[str, set[str]] = {}
    updates: dict[str, dict] = {}
    for row in reading.get("profiles") or ():
        found += profile_findings(row, catalog, known, now=now, fleet=fleet, self_sha=self_sha, self_source=self_source)
        for item in row["skills"]:
            if item["state"] == "active" and not item.get("bundled"):
                copies.setdefault(item["sha"], set()).add(row["profile"])
        for item in row["plugins"]:
            if item["state"] != "enabled" or item["origin"] != "profile" or item.get("linked"):
                continue
            if "+" in str(item.get("version") or ""):   # local patched build (PEP 440 +local): never overwrite from catalog
                continue
            entry = lookup(item, catalog)
            if entry and entry["version"] and item["version"] and entry["version"] != item["version"] \
                    and _newer(entry["version"], item["version"]):
                group = updates.setdefault(item["name"], {"catalog": entry["version"], "tier": entry["tier"], "profiles": []})
                group["profiles"].append({"profile": row["profile"], "installed": item["version"],
                                          **({"pinned": item["pinned"]} if item.get("pinned") else {})})
    for name, group in sorted(updates.items()):
        names = [item["profile"] for item in group["profiles"]]
        commands = [_update_command(name, item) for item in group["profiles"]]
        found.append(_finding("plugin_update", "all", name, risk="low",
                              evidence={**group, "count": len(names), "commands": commands[:20]},
                              command=commands[0]))
    found += _self_drift(reading, self_sha, already={item["profile"] for item in (updates.get(PLUGIN_ID) or {}).get("profiles") or ()})
    shared = sum(1 for where in copies.values() if len(where) >= 3)
    if shared:
        found.append(_finding("skills_shared", "all", "", risk="low",
                              evidence={"skills": shared, "profiles": len(reading.get("profiles") or ())},
                              command="hermes config get skills.external_dirs"))
    order = {"high": 0, "medium": 1, "low": 2}
    return sorted(found, key=lambda item: (order.get(item["risk"], 3), item["kind"], item["subject"]))


def summary(reading: dict) -> dict:
    """Counts for the status page and the menu."""
    rows = reading.get("profiles") or ()
    return {"profiles": len(rows), "used_7d": sum(1 for row in rows if row["sessions_7d"] > 0),
            "with_plugin": sum(1 for row in rows if row["self"]),
            "plugins_on": sum(1 for row in rows for item in row["plugins"] if item["state"] == "enabled"),
            "plugins_idle": sum(1 for row in rows for item in row["plugins"] if item["origin"] == "profile"
                                and item["state"] != "enabled"),
            "skills": sum(len(row["skills"]) for row in rows)}


# ── the pass that looks after the whole Hermes ───────────────────────────────────────────────────────────────────
SCAN_EVERY_SECONDS = 6 * 3600


def _compact(row: dict) -> dict:
    return {"profile": row["profile"], "sessions_7d": row["sessions_7d"], "self": row["self"],
            "plugins_on": sum(1 for item in row["plugins"] if item["state"] == "enabled"),
            "plugins_idle": sum(1 for item in row["plugins"] if item["origin"] == "profile" and item["state"] != "enabled"),
            "skills": len(row["skills"]), "leftovers": len(row["leftovers"])}


def stored(conn) -> dict | None:
    row = conn.execute("SELECT value FROM cursor WHERE key='environment'").fetchone()
    try:
        found = json.loads(row[0]) if row else None
    except ValueError:
        return None
    if not isinstance(found, dict):
        return None
    try:
        found["at"] = float(found.get("at") or 0)
        if not 0 <= found["at"] < 4_102_444_800:   # before 2100
            found["at"] = 0.0
    except (TypeError, ValueError, OverflowError):
        found["at"] = 0.0
    return found


def self_sha(home: Path) -> str:
    """The commit the lead's own copy of the plugin runs, so a profile it installs runs the same code. Only from a
    checkout of the published repository: a fork's or a local commit is not on GitHub, and installing it would fail."""
    from .ecosystem import normalize_repo

    repo, sha = git_origin(Path(home) / "plugins" / PLUGIN_ID)
    return sha if normalize_repo(repo) == normalize_repo(f"https://github.com/{REPOSITORY}") else ""


def refresh(home: Path, *, now: float, force: bool = False, read_config=None, deadline: float | None = None) -> dict | None:
    """The whole Hermes, read by the lead profile at most every SCAN_EVERY_SECONDS (or now with `force`), kept in its
    database with Hermes' catalog and the knowledge base. None in any other profile: one profile does it for all."""
    from .admin import profile_name
    from .ecosystem import knowledge, load_catalog, sync
    from .experience import experience

    root = root_of(home)
    leader = lead(root, read_config=read_config, now=now)
    if leader is None or profile_name(home) != leader:
        return None
    with experience(home) as conn:
        cached = stored(conn)
    if not force and cached and 0 <= now - float(cached.get("at") or 0) < SCAN_EVERY_SECONDS:
        return cached
    if deadline is not None and deadline - time.monotonic() < 60:
        return cached
    try:
        reading = scan(root, now=now, read_config=read_config,
                       deadline=None if deadline is None else deadline - 30)
    except ScanTimeout:
        return cached
    seen = [row["profile"] for row in reading["profiles"]
            if row["self"] or row["self_installed"] or row["self_disabled"] or row["self_configured"]]
    remember(root, seen=seen)
    catalog = load_catalog([Path(row["home"]) for row in reading["profiles"]])
    known = knowledge()
    from .fleet_update import source

    found = findings(reading, catalog, known, now=now, fleet=state(root), self_sha=self_sha(home),
                     self_source=source(home))
    doctor_seen = _doctor(home, reading, found, now=now, deadline=deadline, force=force)
    tiers: dict[str, int] = {}
    for entry in catalog["entries"].values():
        tiers[entry["tier"]] = tiers.get(entry["tier"], 0) + 1
    keep = {"at": now, "lead": leader, "summary": summary(reading), "profiles": [_compact(row) for row in reading["profiles"]],
            "catalog": {"source": catalog["source"], "generated_at": catalog["generated_at"],
                        "plugins": len(catalog["entries"]), "tiers": tiers, "removed": len(catalog["removed"])},
            "complete": reading.get("complete", True), "findings": found, "doctor": doctor_seen}
    with experience(home) as conn:
        sync(conn, catalog, known)
        conn.execute("INSERT OR REPLACE INTO cursor(key, value) VALUES ('environment', ?)", (json.dumps(keep),))
    return keep


def _doctor(home: Path, reading: dict, found: list, *, now: float, deadline: float | None, force: bool) -> dict:
    """Hermes' own doctor checks of the profiles in use (doctor.py), once a day each: their problems join `found`,
    and their counts per profile are returned."""
    from . import doctor

    rows = [row for row in reading["profiles"] if row["config_read"]]
    try:
        runs = doctor.collect(home, rows, now=now, deadline=deadline, force=force)
    except Exception:   # the doctor is an addition: the look at the plugins and skills stands without it
        return {}
    homes = {row["profile"]: Path(row["home"]) for row in rows}
    seen = {}
    machine: dict[tuple, dict] = {}   # a problem of the whole machine is said once, with every profile that saw it
    leader = lead(root_of(home), now=now)
    for profile, item in sorted(doctor.current(runs, now=now).items(), key=lambda pair: (pair[0] != leader, pair[0])):
        result = item.get("result") if isinstance(item, dict) else None
        if not isinstance(result, dict) or profile not in homes:
            continue
        for finding in doctor.findings(profile, homes[profile], result):
            if not finding["evidence"].get("host"):
                found.append(finding)
                continue
            shared = (finding["kind"], finding["subject"].split("/", 1)[1])
            if shared in machine:
                machine[shared]["evidence"].setdefault("profiles", [machine[shared]["evidence"]["profile"]]).append(profile)
            else:
                machine[shared] = finding
                found.append(finding)
        seen[profile] = {"at": item.get("at"), **doctor.summary(result)}
    order = {"high": 0, "medium": 1, "low": 2}
    found.sort(key=lambda item: (order.get(item["risk"], 3), item["kind"], item["subject"]))
    return seen


def forget(home: Path, code: str) -> None:
    """Take a finding out of the stored look (a change found stale on disk), so the next pass does not reopen it
    from a cached look before the next real one."""
    from .experience import experience

    parts = str(code).split(":")
    with experience(home) as conn:
        if len(parts) >= 3 and parts[1].startswith("doctor_"):
            from .doctor import forget as forget_run

            forget_run(conn, parts[2])   # the stored checks of that profile are stale too: run again at the next look
        found = stored(conn)
        if not found or not isinstance(found.get("findings"), list):
            return
        found["findings"] = [item for item in found["findings"] if item.get("code") != code]
        conn.execute("INSERT OR REPLACE INTO cursor(key, value) VALUES ('environment', ?)", (json.dumps(found),))


def verify(home: Path, proposal: dict, *, now: float | None = None, read_config=None) -> dict | None:
    """The situation behind a proposal, read again from disk now: the fresh finding with the same code in the
    target profile, or None when it is not there any more. Nothing stored (the proposal, the cached scan, another
    profile's catalog copy) is trusted for a change."""
    from .ecosystem import knowledge

    now = time.time() if now is None else now
    if str(proposal.get("kind") or "").startswith("doctor_"):
        from .doctor import verify as doctor_verify

        return doctor_verify(home, proposal)
    subject = str(proposal.get("subject") or "")
    profile = subject.split("/", 1)[0] if "/" in subject else subject
    if not _PROFILE.fullmatch(profile or ""):
        return None
    root = root_of(home)
    reading = scan(root, now=now, read_config=read_config, only=profile)
    if not reading["profiles"]:
        return None
    row = reading["profiles"][0]
    # the kill list is read per profile by removed_reason; the catalog's entries matter only for update advice
    from .fleet_update import source

    fresh = profile_findings(row, {"entries": {}, "removed": []}, knowledge(), now=now, fleet=state(root),
                             self_sha=self_sha(home), self_source=source(home))
    return next((item for item in fresh if item["code"] == proposal.get("code")), None)



def profile_mode(home: Path, *, read_config=None) -> str | None:
    """The mode the plugin in that profile uses (its settings in config.yaml over its settings.json), None when the
    plugin is not on there."""
    read_config = read_config or _read_config
    config = read_config(home)
    if not has_plugin(home, config):
        return None
    try:
        from .cli import effective_settings
        from .evolve import options

        return options(effective_settings(Path(home), config), config, strict=False)["mode"]
    except Exception:
        return "manual"


def publish(home: Path, found: dict | None, *, now: float) -> None:
    """Turn a look at every profile into the lead's proposals now (the learning pass does it too): new situations open,
    situations no longer there expire. Used after a look asked for by hand."""
    from . import proposals
    from .experience import experience

    items = list((found or {}).get("findings") or ())
    fresh = {item["code"] for item in items}
    with experience(home) as conn:
        for item in items:
            proposals._upsert(conn, set(), item["code"], item["kind"], item["risk"], item["subject"], item["evidence"],
                              item["command"], now)
        gone = [row[0] for row in conn.execute("SELECT code FROM proposal WHERE status='open' AND code LIKE 'env:%'")
                if row[0] not in fresh]
        conn.executemany("UPDATE proposal SET status='expired', updated=? WHERE code=? AND status='open'",
                         [(now, code) for code in gone])


def still_open(conn, found: dict | None) -> list[dict]:
    """The findings of a look that are still to do: not applied, rejected, dismissed or expired since."""
    closed = {row[0] for row in conn.execute("SELECT code FROM proposal WHERE code LIKE 'env:%' AND status NOT IN "
                                              "('open', 'approved')")}
    return [item for item in (found or {}).get("findings") or () if item.get("code") not in closed]
