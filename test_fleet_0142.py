"""0.14.2: live multi-profile VPS audit regressions and release upgrades.

- SQLite `PRAGMA busy_timeout` honors each caller's `timeout` (35 ms on hook observers, 250 ms on prompt readers,
  5,000 ms default on normal commands), and `database(..., readonly=True)` opens `mode=ro` once the schema is ready.
- `playbook_section` reuses cached rendering across TTL expiry when `(COUNT(*), MAX(updated))` of active lessons is
  unchanged, and `selfcost.summary` weights `p50_ms` by call volume so 1-call cold CLI runs never distort gateway stats
  or trigger false `self_slow` alerts.
- `environment.code_hooks` unwraps wrapper calls (`measured("transform_tool_result", plugin.with_lesson)`) and follows
  `self.<helper>(tool_name)` inside `_scope`, eliminating false `plugin_transform_unclear` findings on the plugin's own
  hook while keeping zero-argument factories (`make()`) as `unknown`.
- `evolution_index` credits active read lessons (`verdict IS NULL`) that cut failure rates by half or more over >=3 days
  (half weight, capped at 85 until formal `effective`), and `not_found` lesson templates read naturally across tools.
- `evolve.digest_schedule_spec` staggers weekly cron minutes across named profiles while keeping `default` at `0 8 * * 1`.
- `drift` surfaces `drift_plugin_provenance` from `pm_*-plugin-check-*.json` without storing raw paths, clears once
  repaired on disk, and honors explicit `install` paths in `latest_config_version`.
- `fleet` distinguishes `config_unread` from `off`, and CLI/report/panel polish adds `-p <profile>` to named-profile
  Hermes commands, fixes Portuguese plurals/translations, separates bundled plugin counts, and upgrades the web panel.
"""

import json
import os
import sqlite3
import sys
import tempfile
import time
import types
import unittest
from pathlib import Path
from unittest.mock import patch

from hermes_atlas_evolution import (cli, decisions, drift, ecosystem, environment, evolution_index, evolve, explain,
                                    fleet, hints, integration, lessons, operations, radar, report, selfcost, status)
from hermes_atlas_evolution.experience import experience
from hermes_atlas_evolution.operations import close_observers, database

from test_dashboard import load_api
from test_environment_085 import FILES_ONLY, NOW, WEB_ONLY, Fleet, plugin
from test_plugin_loop import PluginBase

os.environ.setdefault("ATLAS_EVOLUTION_NO_HERMES", "1")
REPO = Path(__file__).resolve().parent.parent
DAY = 86_400


class BusyTimeoutAndReadonlyTest(PluginBase):
    def test_busy_timeout_matches_each_callers_budget_and_readonly_opens_ro(self):
        with database(self.home) as conn:
            self.assertEqual(conn.execute("PRAGMA busy_timeout").fetchone()[0], 5000)
        with database(self.home, observer=True) as obs:
            self.assertEqual(obs.execute("PRAGMA busy_timeout").fetchone()[0],
                             int(round(operations.OBSERVER_BUSY_SECONDS * 1000)))
        with database(self.home, timeout=0.25, readonly=True) as ro:
            self.assertEqual(ro.execute("PRAGMA busy_timeout").fetchone()[0], 250)
            with self.assertRaises(sqlite3.OperationalError):
                ro.execute("INSERT OR REPLACE INTO cursor VALUES ('ro_test', '1')")

    def test_playbook_section_skips_rerender_after_ttl_when_active_lessons_are_unchanged(self):
        self.settings(evolution={"lessons": "auto", "language": "pt"})
        with experience(self.home) as conn:
            lessons.add_custom(conn, "Sempre valide o esquema JSON antes de salvar.", tool="terminal",
                               origin="operator", now=NOW, active=True)
        context = self.plugin()
        inst = context.hooks["on_kanban_dispatch_tick"][0].__self__
        first = inst.playbook_section({"session_id": "s1", "platform": "cli"})
        self.assertIn("esquema JSON", first)
        # Expire the in-memory TTL without modifying active lessons: playbook() should not run again.
        key = ("pt", False)
        _, text, shown, rev = inst._playbook[key]
        inst._playbook[key] = (time.monotonic() - integration.PLAYBOOK_TTL_SECONDS - 5, text, shown, rev)
        with patch.object(lessons, "playbook", wraps=lessons.playbook) as spy:
            second = inst.playbook_section({"session_id": "s2", "platform": "cli"})
            self.assertEqual(spy.call_count, 0)
        self.assertEqual(second, first)
        # Adding a new active lesson changes (COUNT(*), MAX(updated)) and triggers a fresh render after TTL.
        with experience(self.home) as conn:
            lessons.add_custom(conn, "Confira o código de saída de cada script.", tool="terminal",
                               origin="operator", now=NOW + 10, active=True)
        inst._playbook[key] = (time.monotonic() - integration.PLAYBOOK_TTL_SECONDS - 5, text, shown, rev)
        third = inst.playbook_section({"session_id": "s3", "platform": "cli"})
        self.assertIn("código de saída", third)

    def test_runtime_cooperative_deferral_yields_transform_and_delivers_on_pre_llm_call(self):
        # Explicit success envelopes are never decorated by hints.attach
        self.assertIsNone(hints.attach('{"success": true, "data": "ok"}', "Never attach to success."))

        self.settings(evolution={"lessons": "auto", "language": "pt"})
        # Enable both hermes-atlas-evolution (tool_hints=True) and a later plugin `zzz-redactor` that transforms errors
        cfg = types.ModuleType("hermes_cli.config")
        cfg.load_config_readonly = lambda: {
            "plugins": {
                "enabled": ["hermes-atlas-evolution", "zzz-redactor"],
                "entries": {"hermes-atlas-evolution": {"settings": {"tool_hints": True}}},
            }
        }
        sys.modules["hermes_cli.config"] = cfg
        sys.modules["hermes_cli"].config = cfg
        plugin(self.home, "hermes-atlas-evolution", code="""
def with_lesson(**payload):
    if payload.get("status") not in ("error", "blocked"):
        return None
    return "lesson"
def register(ctx):
    ctx.register_hook("transform_tool_result", with_lesson)
""", hooks=["transform_tool_result"])
        plugin(self.home, "zzz-redactor", code="""
def redact(tool_name="", result=None, status="", **_):
    if tool_name != "terminal":
        return None
    if status not in ("error", "blocked"):
        return None
    return "redacted"
def register(ctx):
    ctx.register_hook("transform_tool_result", redact)
""", hooks=["transform_tool_result"])
        from hermes_atlas_evolution import signals

        sig = signals.classify("terminal", "error", "No such file or directory",
                               '{"error": "No such file or directory"}', {"command": "cat /nope"})["signature"]
        with experience(self.home) as conn:
            conn.execute("""INSERT INTO lesson(signature, tool, klass, hint, origin, status, created, updated, activated)
                VALUES (?, 'terminal', 'not_found', 'file', 'derived', 'active', 1, 1, 1)""", (sig,))

        context = self.plugin()
        context.fire("pre_llm_call", session_id="coop-1", turn_id="t1", platform="cli", user_message="rode")
        fail_payload = {
            "tool_name": "terminal", "args": {"command": "cat /nope"},
            "result": '{"error": "No such file or directory"}', "error_message": "No such file or directory",
            "status": "error", "session_id": "coop-1", "turn_id": "t1", "tool_call_id": "call-1",
        }
        context.fire("post_tool_call", **fail_payload)
        # Yields transform_tool_result (returns None) so `zzz-redactor` gets its transform without conflict!
        self.assertIsNone(context.fire("transform_tool_result", **fail_payload))
        # And delivers the deferred hint additively on the next `pre_llm_call` turn!
        injected = context.fire("pre_llm_call", session_id="coop-1", turn_id="t2", platform="cli", user_message="tente")
        self.assertIsInstance(injected, dict)
        self.assertIn("terminal", injected.get("context", ""))


class SelfCostWeightingTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.addCleanup(close_observers)
        self.home = Path(folder.name)

    def test_one_shot_cold_cli_does_not_mask_warm_gateway_or_trigger_self_slow(self):
        with experience(self.home) as conn:
            conn.execute("INSERT INTO cursor VALUES ('self_cost:100', ?)", (json.dumps({
                "at": NOW, "since": NOW - 3600, "kind": "gateway",
                "hooks": {"prompt_section": {"calls": 250, "mean_ms": 0.9, "p50_ms": 0.8, "p95_ms": 2.1,
                                             "max_ms": 6.0, "cpu_mean_ms": 0.4}},
            }),))
            conn.execute("INSERT INTO cursor VALUES ('self_cost:200', ?)", (json.dumps({
                "at": NOW, "since": NOW - 10, "kind": "cli",
                "hooks": {"prompt_section": {"calls": 1, "mean_ms": 79.0, "p50_ms": 79.0, "p95_ms": 79.0,
                                             "max_ms": 79.0, "cpu_mean_ms": 12.0}},
            }),))
            summary = selfcost.summary(conn, now=NOW)
        prompt = summary["hooks"]["prompt_section"]
        self.assertEqual(prompt["calls"], 251)
        self.assertLess(prompt["p50_ms"], 2.0)
        self.assertEqual(prompt["p95_ms"], 2.1)
        self.assertEqual(summary["slow"], [])

    def test_sustained_slow_gateway_still_triggers_self_slow(self):
        with experience(self.home) as conn:
            conn.execute("INSERT INTO cursor VALUES ('self_cost:100', ?)", (json.dumps({
                "at": NOW, "since": NOW - 3600, "kind": "gateway",
                "hooks": {"prompt_section": {"calls": 220, "mean_ms": 30.0, "p50_ms": 25.0, "p95_ms": 68.0,
                                             "max_ms": 95.0}},
            }),))
            summary = selfcost.summary(conn, now=NOW)
        self.assertEqual(summary["slow"], ["prompt_section"])


class WrappedHookAndHelperScopeTest(Fleet):
    def test_own_repository_transform_hook_is_unwrapped_not_unknown(self):
        found = environment.code_hooks(REPO)
        self.assertIn("transform_tool_result", found)
        self.assertEqual(found["transform_tool_result"]["scope"], "any")
        self.assertEqual(found["transform_tool_result"]["outcomes"], "error")
        self.assertNotEqual(found["transform_tool_result"]["scope"], "unknown")

    def test_wrapped_class_method_and_self_helper_resolve_scope_cleanly(self):
        wrapped_class = """
class Handler:
    def _targets(self, tool_name):
        if tool_name != "web_search":
            return None
        return True

    def transform(self, tool_name="", result=None, **_):
        if not self._targets(tool_name):
            return None
        return result

def wrap(name, fn):
    return fn

def register(ctx):
    handler = Handler()
    ctx.register_hook("transform_tool_result", wrap("transform_tool_result", handler.transform))
"""
        folder = plugin(self.root, "wrapped-web", code=wrapped_class, hooks=["transform_tool_result"])
        hooks = environment.code_hooks(folder)
        self.assertEqual(hooks["transform_tool_result"],
                         {"scope": "only", "tools": ["web_search"], "rewrites": False})

    def test_own_plugin_with_tool_hints_produces_hints_overlap_never_transform_unclear(self):
        home = self.profile("work", enabled=["hermes-atlas-evolution", "atlas-jev-research", "security-guidance"],
                            tool_hints=True)
        own_code = """
class Plugin:
    def with_lesson(self, **payload):
        if payload.get("status") not in ("error", "blocked"):
            return None
        return "lesson"

def register(ctx):
    plugin_inst = Plugin()
    measured = lambda name, fn: fn
    ctx.register_hook("transform_tool_result", measured("transform_tool_result", plugin_inst.with_lesson))
"""
        plugin(home, "hermes-atlas-evolution", code=own_code, hooks=["transform_tool_result"])
        plugin(home, "atlas-jev-research", code=WEB_ONLY, hooks=["transform_tool_result"])
        plugin(self.bundled, "security-guidance", code=FILES_ONLY, hooks=["transform_tool_result"])
        found = self.findings()
        kinds = [item["kind"] for item in found if item["kind"].startswith("plugin_")]
        self.assertNotIn("plugin_transform_unclear", kinds)
        self.assertIn("plugin_hints_overlap", kinds)

    def test_disjoint_ok_vs_error_transforms_and_predicate_matchers_never_conflict(self):
        home = self.profile("work", enabled=["hermes-atlas-evolution", "atlas-jev-research", "atlas-token-cache",
                                             "security-guidance"], tool_hints=True)
        own_err = """
class Plugin:
    def with_lesson(self, **payload):
        if payload.get("status") not in ("error", "blocked"):
            return None
        return "lesson"

def register(ctx):
    p = Plugin()
    wrap = lambda n, f: f
    ctx.register_hook("transform_tool_result", wrap("transform_tool_result", p.with_lesson))
"""
        jev_ok = """
import json
def rerank(tool_name="", result=None, **_):
    if tool_name != "web_search":
        return None
    payload = json.loads(result)
    if not isinstance(payload, dict) or payload.get("success") is not True:
        return None
    return result
def register(ctx):
    ctx.register_hook("transform_tool_result", rerank)
"""
        sec_ok = """
import json
_TARGET_TOOLS = {"write_file": 1, "patch": 1, "skill_manage": 1}
def warn(tool_name="", result=None, **_):
    if _TARGET_TOOLS.get(tool_name) is None:
        return None
    parsed = json.loads(result)
    if isinstance(parsed, dict) and "error" in parsed and len(parsed) <= 2:
        return None
    return result + " warn"
def register(ctx):
    ctx.register_hook("transform_tool_result", warn)
"""
        cache_ok = """
import re
STATUS_SUCESSO = frozenset({"ok", "success"})
FERRAMENTAS_RUIDO = frozenset({"terminal", "execute_code"})
LEITURA_EXATA = frozenset({"read_file", "web_search"})
VERBOS_LEITURA = re.compile(r"(^|_)(search|read|get)(_|$)")
VETO_EFEITO = re.compile(r"(write|patch|edit|delete|terminal|execute)")

def _somente_leitura(nome):
    nome = (nome or "").strip().lower()
    if not nome:
        return False
    if nome in LEITURA_EXATA:
        return True
    base = nome.split("__")[-1] if "__" in nome else nome
    if VETO_EFEITO.search(base) and base not in LEITURA_EXATA:
        return False
    return bool(VERBOS_LEITURA.search(base))

class Dedup:
    def avaliar(self, *, ferramenta="", resultado=None, status=""):
        if status and str(status).lower() not in STATUS_SUCESSO:
            return None
        if not _somente_leitura(ferramenta):
            return None
        return "cached"

def sanitizar(ferramenta, resultado, status=""):
    if (ferramenta or "").lower() not in FERRAMENTAS_RUIDO:
        return None, 0
    if status and str(status).lower() not in STATUS_SUCESSO:
        return None, 0
    return "clean", 5

def register(ctx):
    dedup = Dedup()
    def transformar(tool_name="", result=None, status="", **_):
        nome_ferramenta = str(tool_name or "")
        aviso = dedup.avaliar(ferramenta=nome_ferramenta, resultado=result, status=status)
        if aviso is not None:
            return aviso
        limpo, n = sanitizar(nome_ferramenta, result, status=status)
        if limpo is not None and n > 0:
            return limpo
        return None
    ctx.register_hook("transform_tool_result", transformar)
"""
        plugin(home, "hermes-atlas-evolution", code=own_err, hooks=["transform_tool_result"])
        plugin(home, "atlas-jev-research", code=jev_ok, hooks=["transform_tool_result"])
        plugin(home, "atlas-token-cache", code=cache_ok, hooks=["transform_tool_result"])
        plugin(self.bundled, "security-guidance", code=sec_ok, hooks=["transform_tool_result"])
        found = self.findings()
        # Zero conflicts for hermes-atlas-evolution (`error` vs `ok`) and zero false conflict on security-guidance!
        self.assertEqual([f for f in found if f["kind"] == "plugin_hints_overlap"], [])
        overlaps = [f for f in found if f["kind"] == "plugin_transform_overlap"]
        self.assertEqual(len(overlaps), 1)
        self.assertEqual((overlaps[0]["evidence"]["first"], overlaps[0]["evidence"]["later"],
                          overlaps[0]["evidence"]["tools"]),
                         ("atlas-jev-research", "atlas-token-cache", ["web_search"]))

        # radar.plugins also drops disjoint ok/error overlaps when source code is on disk
        rows = [{"name": n, "key": n, "source": "user", "enabled": True, "hooks": 1, "error": None}
                for n in ("hermes-atlas-evolution", "security-guidance")]
        fake_pm = types.SimpleNamespace(
            get_plugin_manager=lambda: types.SimpleNamespace(list_plugins=lambda: rows),
            get_bundled_plugins_dir=lambda: self.bundled,
        )
        with patch.dict(sys.modules, {"hermes_cli.plugins": fake_pm}):
            snap = radar.plugins(home, own_transform=True)
        self.assertEqual(snap["overlaps"], {})

    def test_pinned_at_lead_sha_and_local_plus_version_builds_do_not_loop(self):
        sha = "e" * 40
        lead_folder = self.root / "plugins" / "hermes-atlas-evolution"
        (lead_folder / ".git" / "refs" / "heads").mkdir(parents=True, exist_ok=True)
        (lead_folder / ".git" / "config").write_text('[remote "origin"]\n\turl = https://github.com/sesantanajr/hermes-atlas-evolution.git\n')
        (lead_folder / ".git" / "HEAD").write_text("ref: refs/heads/main\n")
        (lead_folder / ".git" / "refs" / "heads" / "main").write_text(sha + "\n")

        work = self.profile("work", enabled=["hermes-atlas-evolution", "skill-retrieval"])
        work_self = plugin(work, "hermes-atlas-evolution", version="0.14.2",
                           repo="https://github.com/sesantanajr/hermes-atlas-evolution.git")
        (work_self / ".git" / "refs" / "heads" / "main").write_text(sha + "\n")
        (work / "plugins" / ".install-metadata.json").write_text(json.dumps({
            "hermes-atlas-evolution": {"pinned": sha, "source": "https://github.com/sesantanajr/hermes-atlas-evolution.git"}
        }))
        plugin(work, "skill-retrieval", version="0.8.0+atlas.1", repo="https://github.com/x/skill-retrieval.git")

        other = self.profile("other", enabled=["skill-retrieval"])
        plugin(other, "skill-retrieval", version="0.8.0", repo="https://github.com/x/skill-retrieval.git")

        catalog = {"entries": {"skill-retrieval": {"name": "skill-retrieval", "tier": "community", "version": "0.9.0",
                                                   "repo": "https://github.com/x/skill-retrieval", "category": "tools"}},
                   "removed": []}
        found = environment.findings(self.scan(), catalog, ecosystem.knowledge(), now=NOW,
                                     self_sha=environment.self_sha(self.root))
        # Pinned at lead_sha: no self_drift / plugin_update on hermes-atlas-evolution!
        self.assertEqual([f for f in found if f["subject"] == "all/hermes-atlas-evolution"], [])
        # Local +atlas.1 build in `work` is preserved; unpatched `other` gets the catalog update
        sr_updates = [f for f in found if f["subject"] == "all/skill-retrieval"]
        self.assertEqual(len(sr_updates), 1)
        self.assertEqual([p["profile"] for p in sr_updates[0]["evidence"]["profiles"]], ["other"])


class EvolutionIndexLessonsTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.addCleanup(close_observers)
        self.home = Path(folder.name)

    def test_working_provisional_lessons_prevent_single_ineffective_from_zeroing_index(self):
        with experience(self.home) as conn:
            # 10 active lessons shown to the agent >=5 days ago with 0 failures after, awaiting 3.0 expected failures
            for idx in range(10):
                conn.execute("""INSERT INTO lesson(signature, tool, klass, hint, origin, status, created, updated,
                      activated, shown, verdict, rate_before, rate_after)
                    VALUES (?, 'terminal', 'not_found', '', 'derived', 'active', ?, ?, ?, 4, NULL, 0.02, 0.0)""",
                             (f"good-{idx}", NOW - 10 * DAY, NOW - DAY, NOW - 6 * DAY))
            # 1 ineffective lesson (e.g. locked skill in background review)
            conn.execute("""INSERT INTO lesson(signature, tool, klass, hint, origin, status, created, updated,
                  activated, shown, verdict, rate_before, rate_after)
                VALUES ('locked', 'skill_manage', 'locked_resource', '', 'derived', 'active', ?, ?, ?, 3,
                  'ineffective', 0.05, 0.05)""", (NOW - 10 * DAY, NOW - DAY, NOW - 8 * DAY))
            parts = evolution_index.parts(conn, now=NOW)
            self.assertEqual(parts["lessons"], 83)   # 100 * (0.5 * 10) / (5 + 1) = 83, never 0!
            # Without any ineffective lesson, provisional-only is capped at 85 until formal effective
            conn.execute("DELETE FROM lesson WHERE signature='locked'")
            self.assertEqual(evolution_index.parts(conn, now=NOW)["lessons"], 85)
            # Once a lesson earns formal effective, 100 is reachable
            conn.execute("UPDATE lesson SET verdict='effective' WHERE signature='good-0'")
            self.assertEqual(evolution_index.parts(conn, now=NOW)["lessons"], 100)

    def test_not_found_template_reads_naturally_for_command_and_search_tools(self):
        for lang, word in (("en", "verify the exact path, name or target exists"),
                           ("pt", "confira se o caminho, nome ou alvo exato existe")):
            rendered = lessons.render({"text": None, "klass": "not_found", "tool": "terminal", "hint": ""}, lang)
            self.assertIn("`terminal`", rendered)
            self.assertIn(word, rendered)


class DigestStaggerAndDriftProvenanceTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.addCleanup(close_observers)
        self.base = Path(folder.name).resolve()
        self.root = self.base / ".hermes"
        self.root.mkdir()
        (self.root / "config.yaml").write_text("model: x\n", encoding="utf-8")

    def test_digest_schedule_keeps_default_at_zero_and_staggers_named_profiles(self):
        default_spec = evolve.digest_schedule_spec(self.root, weekday=1, hour=8, lang="pt")
        self.assertEqual(default_spec["create_args"][default_spec["create_args"].index("create") + 1], "0 8 * * 1")
        minutes = set()
        for idx in range(10):
            prof = self.root / "profiles" / f"atlas-p{idx}"
            prof.mkdir(parents=True)
            spec = evolve.digest_schedule_spec(prof, weekday=1, hour=8, lang="pt")
            cron_expr = spec["create_args"][spec["create_args"].index("create") + 1]
            minute = int(cron_expr.split()[0])
            self.assertTrue(1 <= minute <= 55)
            minutes.add(minute)
        self.assertGreater(len(minutes), 5)
        explicit = evolve.digest_schedule_spec(self.root / "profiles" / "atlas-p0", weekday=1, hour=8, minute=15)
        self.assertEqual(explicit["create_args"][explicit["create_args"].index("create") + 1], "15 8 * * 1")

    def test_plugin_provenance_drift_is_surfaced_without_paths_and_clears_when_fixed(self):
        prof = self.root / "profiles" / "atlas-ai"
        (prof / "plugins" / "atlas-jev-research").mkdir(parents=True)
        (prof / "config.yaml").write_text("model: x\n", encoding="utf-8")
        (prof / "plugins" / "atlas-jev-research" / "plugin.yaml").write_text("name: atlas-jev-research\n", encoding="utf-8")
        receipts_dir = self.root / "logs" / "update_receipts"
        receipts_dir.mkdir(parents=True)
        secret_path = "/root/.codex/secret-worktree/hermes/atlas-jev-research"
        (receipts_dir / "pm_20261206T025945Z-plugin-check-1.json").write_text(json.dumps({
            "schema": 1, "kind": "plugin-check", "finished_at": "2026-12-06T02:59:45+00:00",
            "plugin_checks": [
                {"name": "atlas-jev-research", "class": "drift",
                 "reason": f"provenance drift — sidecar records '{secret_path}' but the dir has no .git"},
                {"name": "clean-plugin", "class": "git", "reason": ""},
            ],
        }), encoding="utf-8")
        reading = drift.check(self.root, now=NOW, install=None)
        self.assertIn("drift_plugin_provenance", reading["findings"])
        self.assertNotIn(secret_path, json.dumps(reading))
        text_pt = "\n".join(drift.lines(reading, "pt"))
        self.assertIn("Deriva de origem de plugin", text_pt)
        self.assertIn("`atlas-jev-research`", text_pt)
        # Once `.git` is restored on disk, the drift disappears immediately without waiting for a new receipt
        (prof / "plugins" / "atlas-jev-research" / ".git").mkdir()
        fixed = drift.check(self.root, now=NOW + 10, install=None)
        self.assertNotIn("drift_plugin_provenance", fixed["findings"])

    def test_latest_config_version_prefers_explicit_install_over_sys_modules(self):
        install = self.base / "custom-hermes"
        (install / "hermes_cli").mkdir(parents=True)
        (install / "hermes_cli" / "config_defaults.py").write_text('DEFAULT_CONFIG = {"_config_version": 55}\n')
        fake_mod = types.SimpleNamespace(DEFAULT_CONFIG={"_config_version": 99})
        with patch.dict(sys.modules, {"hermes_cli.config_defaults": fake_mod}):
            self.assertEqual(drift.latest_config_version(install), 55)
            self.assertEqual(drift.latest_config_version(None), 99)

    def test_read_hermes_config_falls_back_to_target_yaml_when_scope_switch_is_refused(self):
        try:
            import yaml  # noqa: F401
        except ImportError:
            self.skipTest("PyYAML not installed")
        other = self.root / "profiles" / "second"
        other.mkdir(parents=True)
        (other / "config.yaml").write_text("model: second-model\n", encoding="utf-8")
        fake_cfg = types.ModuleType("hermes_cli.config")
        fake_cfg.get_config_path = lambda: self.root / "config.yaml"   # stuck on host's own profile (ScopeSwitchRefused)
        fake_cfg.load_config_readonly = lambda: {"model": "wrong-host-model"}
        with patch.dict(sys.modules, {"hermes_cli.config": fake_cfg}):
            read = integration._read_hermes_config(other)
        self.assertEqual(read, {"model": "second-model"})


class FleetConfigUnreadAndPolish0142Test(Fleet):
    def test_fleet_marks_config_unread_instead_of_claiming_plugin_is_off(self):
        work = self.profile("work", enabled=["hermes-atlas-evolution"])
        plugin(work, "hermes-atlas-evolution")
        view = fleet.overview(self.root, now=NOW, read_config=lambda _home: None)
        self.assertIn("config_unread", view["attention"])
        md_pt = fleet.markdown(view, "pt")
        self.assertIn("config não lida", md_pt)
        self.assertNotIn("| work | desligado |", md_pt)
        self.assertIn("O config.yaml não foi lido", md_pt)

    def test_panel_cli_report_and_explain_polish(self):
        api = load_api()
        self.addCleanup(lambda: api._module("operations").close_observers())
        self.assertIn("fleet_managed", api.SETTINGS)
        self.assertIn("overlay_pins", api.SETTINGS)

        # Portuguese masked decision history uses "itens" / "item", never English "items"
        masked = decisions.masked([{"id": 1, "at": NOW, "actor": "terminal", "kind": "setting",
                                    "target": "owner_platforms", "action": "set",
                                    "before": {"value": []}, "after": {"value": ["telegram"]}, "undone": None}],
                                  lang="pt")
        self.assertEqual((masked[0]["before"]["value"], masked[0]["after"]["value"]), ("0 itens", "1 item"))

        # Named profile report pluralizes "1 erro em" and adds `-p work` to profile-scoped Hermes commands,
        # and separates user plugins from built-in bundled plugins
        work = self.profile("work", enabled=["hermes-atlas-evolution"])
        built = report.build(work, now=NOW, days=7, lang="pt")
        built["research"] = {"turns": 1, "p95_ms": 12_000, "slow_turns": 0, "limit_ms": 60_000,
                             "tool_errors": 1, "tool_calls": 140}
        built.setdefault("health", {})["plugins"] = {"enabled": 75, "user_enabled": 23, "errors": [],
                                                     "undeclared": [], "overlaps": {}}
        built["proposals"] = [{"id": 7, "code": "context_heavy", "kind": "context_weight", "risk": "low",
                               "subject": "context", "evidence": {"calls": 50}, "command": "hermes prompt-size"}]
        md = report.markdown(built, "pt")
        self.assertIn("1 turno · ", md)
        self.assertIn("1 erro em 140 chamadas", md)
        self.assertIn("23 ativos (+52 integrados)", md)
        self.assertIn("`hermes -p work prompt-size`", md)

        # radar.plugins records user_enabled when `source` is present
        rows = [{"name": "my-plugin", "key": "my-plugin", "source": "user", "enabled": True, "hooks": 0, "error": None},
                {"name": "core-prov", "key": "core-prov", "source": "bundled", "enabled": True, "hooks": 0, "error": None}]
        fake_plugins = types.SimpleNamespace(
            get_plugin_manager=lambda: types.SimpleNamespace(list_plugins=lambda: rows),
            get_bundled_plugins_dir=lambda: self.bundled,
        )
        with patch.dict(sys.modules, {"hermes_cli.plugins": fake_plugins}):
            snap = radar.plugins(work)
        self.assertEqual((snap["enabled"], snap["user_enabled"]), (2, 1))

        # Lead-profile skew explanation in Portuguese avoids raw "(lead)" and shows short commit SHAs
        drift_item = {
            "kind": "plugin_update", "risk": "medium", "subject": "all/hermes-atlas-evolution",
            "evidence": {"catalog": "0.14.2", "tier": "lead", "lead_sha": "451b905880ee", "count": 1,
                         "profiles": [{"profile": "work", "installed": "0.14.2", "sha": "ee4abf8832fb", "reason": "pinned"}],
                         "commands": ["hermes -p work plugins update hermes-atlas-evolution"]},
        }
        told_pt = explain.describe(drift_item, "pt")
        self.assertNotIn("(lead)", told_pt["what"])
        self.assertIn("`451b9058`", told_pt["what"])
        self.assertIn("`ee4abf88`", told_pt["what"])

        # Web bundle checks: overlay_pins field, italic parser, filter bars, and strict no-HTML safety
        bundle = (REPO / "dashboard" / "dist" / "index.js").read_text(encoding="utf-8")
        self.assertIn('field("overlay_pins"', bundle)
        self.assertIn("hae-filter-input", bundle)
        self.assertIn('h("em"', bundle)
        self.assertNotIn("for 0.14.0", bundle)
        self.assertNotIn("para a 0.14.0", bundle)

        # CLI profile command rewriting: bare profile_commands touches only evolution/config set,
        # while gateway=... also scopes skills/plugins/cron/curator/doctor/prompt-size
        self.assertEqual(cli.profile_commands("hermes skills list", "work"), "hermes skills list")
        self.assertEqual(cli.profile_commands("hermes skills list", "work", gateway="work"),
                         "hermes -p work skills list")
        self.assertIn("drift_plugin_provenance", status._FLEET_TEXT["pt"])
        self.assertIn("drift_plugin_provenance", status._FLEET_TEXT["en"])


if __name__ == "__main__":
    unittest.main()
