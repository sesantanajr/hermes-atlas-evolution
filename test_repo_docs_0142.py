"""0.14.2 repository-wide sanity: version parity, trilingual READMEs/docs/changelogs, links, pure Markdown, installer."""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class RepoDocs0142Test(unittest.TestCase):
    def test_version_parity_across_manifest_init_and_changelogs(self):
        plugin_yaml = (ROOT / "plugin.yaml").read_text(encoding="utf-8")
        version = re.search(r'^version:\s*"([^"]+)"', plugin_yaml, re.M).group(1)
        manifest = json.loads((ROOT / "dashboard" / "manifest.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["version"], version)
        from hermes_atlas_evolution import __version__

        self.assertEqual(__version__, version)
        for name in ("CHANGELOG.md", "CHANGELOG.pt-BR.md", "CHANGELOG.es.md"):
            text = (ROOT / name).read_text(encoding="utf-8")
            heading = re.search(r"^## (\d+\.\d+\.\d+)\b", text, re.M)
            self.assertIsNotNone(heading, name)
            self.assertEqual(heading.group(1), version, name)

    def test_trilingual_readmes_are_pure_markdown_and_carry_screenshots_and_disclosure(self):
        for name, word in (("README.md", "Disclosure"), ("README.pt-BR.md", "Transparência"),
                           ("README.es.md", "Transparencia")):
            path = ROOT / name
            self.assertTrue(path.is_file(), name)
            text = path.read_text(encoding="utf-8")
            self.assertIn(word, text, name)
            self.assertIn("raw.githubusercontent.com/sesantanajr/hermes-atlas-evolution/", text, name)
            self.assertIsNone(re.search(r"<(?:div|span|img|details|summary|br|p|table|a)\b", text, re.I), name)

    def test_trilingual_docs_tree_is_synchronized_and_relative_links_resolve(self):
        expected = {
            "README.md",
            "getting-started.md",
            "evolution-loop.md",
            "maintenance.md",
            "hermes-integration.md",
            "upgrading.md",
            "troubleshooting.md",
        }
        for locale in ("en-US", "pt-BR", "es"):
            folder = ROOT / "docs" / locale
            self.assertTrue(folder.is_dir(), locale)
            found = {item.name for item in folder.glob("*.md")}
            self.assertEqual(found, expected, locale)

        md_files = [
            ROOT / "README.md",
            ROOT / "README.pt-BR.md",
            ROOT / "README.es.md",
            ROOT / "CONTRIBUTING.md",
            ROOT / "SECURITY.md",
            *(ROOT / "docs").rglob("*.md"),
        ]
        link_re = re.compile(r"!?\[[^\]]*\]\(([^)#\s]+)(?:#[^)]*)?\)")
        for doc in md_files:
            text = doc.read_text(encoding="utf-8")
            for target in link_re.findall(text):
                if target.startswith(("http://", "https://", "mailto:")):
                    continue
                resolved = (doc.parent / target).resolve()
                self.assertTrue(resolved.exists(), f"{doc.relative_to(ROOT)} -> missing {target}")

    @unittest.skipUnless(os.name == "posix" and shutil.which("sh"), "POSIX sh")
    def test_installer_supports_version_and_trilingual_help(self):
        plugin_yaml = (ROOT / "plugin.yaml").read_text(encoding="utf-8")
        version = re.search(r'^version:\s*"([^"]+)"', plugin_yaml, re.M).group(1)
        ver = subprocess.run(["sh", str(ROOT / "install.sh"), "--version"], capture_output=True, text=True, check=True)
        self.assertIn(f"hermes-atlas-evolution {version}", ver.stdout)
        es_help = subprocess.run(
            ["sh", str(ROOT / "install.sh"), "--help"],
            env={**os.environ, "LC_ALL": "es_ES.UTF-8"},
            capture_output=True,
            text=True,
            check=True,
        )
        self.assertIn("todos los perfiles de este Hermes", es_help.stdout)


if __name__ == "__main__":
    unittest.main()
