import json
import unittest
from pathlib import Path


class IntegrationMetadata(unittest.TestCase):
    def test_manifests_reference_packaged_skill(self):
        plugin = Path(__file__).resolve().parents[1] / "integrations/native"
        for client in ("codex", "claude"):
            manifest = json.loads((plugin / f".{client}-plugin/plugin.json").read_text())
            self.assertEqual(manifest["name"], "chef-system")
            self.assertEqual(manifest["version"], "0.4.0")
            skill = plugin / manifest.get("skills", "skills") / "chef-inspect/SKILL.md"
            self.assertTrue(skill.read_text().startswith("---\nname: chef-inspect\n"))
