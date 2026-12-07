import json
from pathlib import Path
import unittest


INTEGRATIONS = Path(__file__).resolve().parents[1] / "integrations"


class MarketplaceTest(unittest.TestCase):
    def test_catalog_resolves_matching_local_manifest(self):
        for client, catalog_path in (
            ("codex", ".agents/plugins/marketplace.json"),
            ("claude", ".claude-plugin/marketplace.json"),
        ):
            with self.subTest(client=client):
                catalog = json.loads((INTEGRATIONS / catalog_path).read_text(encoding="utf-8"))
                self.assertEqual(catalog["name"], "chef-local")
                entry, = catalog["plugins"]
                source = entry["source"] if client == "claude" else entry["source"]["path"]
                self.assertTrue(source.startswith("./"))
                plugin = (INTEGRATIONS / source).resolve()
                self.assertTrue(plugin.is_relative_to(INTEGRATIONS))
                manifest = json.loads((plugin / f".{client}-plugin/plugin.json").read_text(encoding="utf-8"))
                self.assertEqual(entry["name"], manifest["name"])
                self.assertEqual(manifest["version"], "0.4.0")

    def test_review_profiles_use_read_only_tools(self):
        codex_agent = (INTEGRATIONS / "codex-agent/chef-risk-reviewer.toml").read_text(encoding="utf-8")
        claude_agent = (INTEGRATIONS / "native/agents/chef-risk-reviewer.md").read_text(encoding="utf-8")
        self.assertIn('sandbox_mode = "read-only"', codex_agent)
        self.assertIn("\ntools: Read, Grep, Glob\n", claude_agent)
