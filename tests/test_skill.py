"""Structural checks for the skill package and plugin manifests (stdlib unittest)."""

from __future__ import annotations

import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILL_DIR = os.path.join(ROOT, "skills", "thought42")


def frontmatter(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        text = fh.read()
    m = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not m:
        raise AssertionError("SKILL.md has no YAML frontmatter")
    data: dict = {}
    for line in m.group(1).splitlines():
        top = re.match(r"^([a-z_-]+):\s*(.*)$", line)
        if top:
            data[top.group(1)] = top.group(2).strip().strip('"')
    return data


class SkillPackageTests(unittest.TestCase):
    def setUp(self):
        self.skill_md = os.path.join(SKILL_DIR, "SKILL.md")
        with open(self.skill_md, encoding="utf-8") as fh:
            self.text = fh.read()
        self.meta = frontmatter(self.skill_md)

    def test_name_matches_folder_and_spec(self):
        self.assertEqual(self.meta["name"], "thought42")
        self.assertRegex(self.meta["name"], r"^[a-z0-9]+(-[a-z0-9]+)*$")

    def test_description_is_a_strong_trigger(self):
        desc = self.meta["description"]
        self.assertLessEqual(len(desc), 1024, "Agent Skills spec caps description at 1024 chars")
        self.assertTrue(desc.startswith("Use "), "lead with the trigger so short skill indexes keep it")
        for word in ("research", "sources", "citations", "compar"):
            self.assertIn(word, desc.lower())

    def test_body_is_compact(self):
        self.assertLess(len(self.text.splitlines()), 500, "keep SKILL.md under 500 lines; move detail to references/")

    def test_every_referenced_file_exists(self):
        refs = set(re.findall(r"`((?:references|scripts)/[A-Za-z0-9_.-]+)`", self.text))
        self.assertTrue(refs)
        for rel in sorted(refs):
            self.assertTrue(os.path.isfile(os.path.join(SKILL_DIR, rel)), f"missing {rel}")
        for sub in ("references", "scripts"):
            for name in os.listdir(os.path.join(SKILL_DIR, sub)):
                if name.startswith(("_", ".")) or name == "t42_classify.py":
                    continue
                self.assertIn(f"{sub}/{name}", self.text, f"{sub}/{name} is not mentioned in SKILL.md")

    def test_scripts_are_executable_and_stdlib(self):
        allowed = {
            "argparse",
            "datetime",
            "json",
            "os",
            "re",
            "sys",
            "collections",
            "urllib",
            "__future__",
        }
        for name in os.listdir(os.path.join(SKILL_DIR, "scripts")):
            path = os.path.join(SKILL_DIR, "scripts", name)
            if name.endswith((".py", ".sh")):
                self.assertTrue(os.access(path, os.X_OK), f"{name} is not executable")
            if name.endswith(".py"):
                with open(path, encoding="utf-8") as fh:
                    src = fh.read()
                mods = re.findall(r"^\s*(?:from|import)\s+([A-Za-z_][\w]*)", src, re.M)
                for mod in mods:
                    self.assertIn(mod, allowed, f"{name} imports non-stdlib or unexpected module {mod}")

    def test_no_em_dashes_in_published_text(self):
        for base, _dirs, files in os.walk(ROOT):
            if "/.git" in base:
                continue
            for name in files:
                if name.endswith((".md", ".json", ".py", ".sh", ".yml", ".svg")):
                    with open(os.path.join(base, name), encoding="utf-8") as fh:
                        self.assertNotIn("\u2014", fh.read(), f"em dash in {name}")


class ManifestTests(unittest.TestCase):
    def test_marketplace_points_at_the_skill(self):
        with open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
            mk = json.load(fh)
        plugin = mk["plugins"][0]
        self.assertEqual(plugin["name"], "thought42")
        src = os.path.normpath(os.path.join(ROOT, plugin["source"]))
        for skill in plugin["skills"]:
            self.assertTrue(os.path.isfile(os.path.join(src, skill, "SKILL.md")))

    def test_plugin_json_matches(self):
        with open(os.path.join(ROOT, ".claude-plugin", "plugin.json"), encoding="utf-8") as fh:
            pj = json.load(fh)
        with open(os.path.join(ROOT, ".claude-plugin", "marketplace.json"), encoding="utf-8") as fh:
            mk = json.load(fh)
        self.assertEqual(pj["version"], mk["plugins"][0]["version"])
        self.assertEqual(pj["license"], "MIT")


if __name__ == "__main__":
    unittest.main()
