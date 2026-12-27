import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import agent_supervision
import agent_supervision_pr


class SupervisionPRTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.base = Path(self.temporary.name)
        self.root = self.base / "checkout"
        self.root.mkdir()
        self.git("init", "--quiet", "--template=")
        (self.root / "README.md").write_text("Base", encoding="utf-8")
        old = self.root / "solutions" / "old" / "README.md"
        old.parent.mkdir(parents=True)
        old.write_text("Old", encoding="utf-8")
        self.base_sha = self.commit("base")

    def git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com",
             "-c", "commit.gpgsign=false", *args],
            cwd=self.root, capture_output=True, check=True, text=True,
        ).stdout.strip()

    def commit(self, message):
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", message)
        return self.git("rev-parse", "HEAD")

    def write_plugin(self, name, readme):
        path = self.root / "plugins" / name
        path.mkdir(parents=True)
        (path / "plugin.json").write_text(json.dumps({
            "name": name, "description": "A fictional package for testing review automation.",
            "author": {"name": "Example Team"}, "version": "1.0.0",
        }), encoding="utf-8")
        (path / "README.md").write_text(readme, encoding="utf-8")
        (path / "CHANGELOG.md").write_text("Initial release.", encoding="utf-8")

    def test_changed_packages_ignores_deletions_and_deduplicates(self):
        self.write_plugin("fixture", "Fictional package.")
        (self.root / "solutions" / "old" / "README.md").unlink()
        (self.root / "README.md").write_text("Changed", encoding="utf-8")
        self.commit("changes")
        self.assertEqual(agent_supervision_pr.changed_packages(self.root, self.base_sha), ["plugins/fixture"])
        with self.assertRaisesRegex(ValueError, "SHA"):
            agent_supervision_pr.changed_packages(self.root, "--invalid")

    def test_runs_packages_with_trusted_rules_and_preserves_partial_failure(self):
        self.write_plugin("blocked", "Reference: api.example.invalid")
        self.write_plugin("clean", "A fictional safe example.")
        untrusted_config = yaml.safe_load((ROOT / "quality-gate.yaml").read_text(encoding="utf-8"))
        untrusted_config["secrets"]["internal_domains"] = []
        (self.root / "quality-gate.yaml").write_text(yaml.safe_dump(untrusted_config), encoding="utf-8")
        trusted_config = dict(untrusted_config)
        trusted_config["secrets"] = dict(untrusted_config["secrets"], internal_domains=["example.invalid"])
        config_path = self.base / "trusted.yaml"
        config_path.write_text(yaml.safe_dump(trusted_config), encoding="utf-8")
        self.commit("new packages")

        report_dir = self.base / "reports"
        summary = self.base / "summary.md"
        review = {
            "resume": "Examen fictif.",
            "constats": [{
                "severite": "high", "description": "Description fictive",
                "preuve": "Preuve fictive", "recommandation": "Recommandation fictive",
            }],
        }
        with patch.dict(os.environ, {"CAPGEMINI_MODEL": "fake-model", "CAPGEMINI_API_KEY": "fake-key"}), \
             patch.object(agent_supervision.cisco_skill_scan, "scan_repository", return_value=(0, "ok")), \
             patch.object(agent_supervision, "invoke_model", side_effect=[
                 agent_supervision.SupervisionError("Erreur API simulée"),
                 review, review, review, review,
             ]) as model:
            result = agent_supervision_pr.main([
                "--root", str(self.root), "--base", self.base_sha, "--config", str(config_path),
                "--report-dir", str(report_dir), "--summary", str(summary),
            ])
        self.assertEqual(result, 1)
        self.assertEqual(model.call_count, 5)
        blocked = json.loads((report_dir / "package-0001.json").read_text(encoding="utf-8"))
        clean = json.loads((report_dir / "package-0002.json").read_text(encoding="utf-8"))
        self.assertEqual(blocked["statut"], "incomplet")
        self.assertTrue(any(f["criterion"] == "secrets" for f in blocked["analyse_statique"]["agent_quality_gate"]))
        self.assertEqual(clean["statut"], "termine_revue_humaine_requise")
        summary_text = summary.read_text(encoding="utf-8")
        self.assertIn("Supervisions incomplètes : **1**", summary_text)
        self.assertIn("plugins/blocked", summary_text)
        self.assertIn("plugins/clean", summary_text)
        self.assertIn("Erreur API simulée", summary_text)
        for label in ("Sécurité", "Conformité", "Qualité", "Orchestrateur"):
            self.assertIn(f"#### {label}", summary_text)
        for text in ("Examen fictif.", "high", "Description fictive", "Preuve fictive",
                     "Recommandation fictive", "analyse_statique", "agent_quality_gate", "cisco"):
            self.assertIn(text, summary_text)
        self.assertIn("Rapport JSON complet, analyses statiques comprises", summary_text)
        self.assertEqual(summary_text.count("Analyse non disponible."), 4)

    def test_untrusted_text_is_displayed_as_text_not_html(self):
        malicious = '</pre><img src="https://example.invalid/x">\n![link](https://example.invalid)'
        review = {
            "resume": malicious,
            "constats": [{
                "severite": "high", "description": malicious,
                "preuve": malicious, "recommandation": malicious,
            }],
        }
        rendered = agent_supervision_pr.render_report(
            'plugins/<script>alert("x")</script>',
            {"statut": "incomplet", "erreur": malicious, "agents": {"securite": review}},
        )
        self.assertNotIn("<script>", rendered)
        self.assertNotIn('<img src="https://example.invalid/x">', rendered)
        self.assertIn("&lt;script&gt;", rendered)
        self.assertIn("&lt;/pre&gt;&lt;img", rendered)
        self.assertIn("![link](https://example.invalid)", rendered)

    def test_oversized_summary_preserves_artifact_and_reports_omission(self):
        report_dir = self.base / "reports"
        summary = self.base / "summary.md"
        review = {"resume": "é" * 300_000, "constats": []}
        report = {"statut": "termine_revue_humaine_requise", "agents": {"securite": review}}

        def fake_supervision(argv):
            report_path = Path(argv[argv.index("--report") + 1])
            content = report if argv[argv.index("--entry") + 1] == "plugins/large" else {
                "statut": "termine_revue_humaine_requise",
                "agents": {"securite": {"resume": "Petit rapport.", "constats": []}},
            }
            report_path.write_text(json.dumps(content, ensure_ascii=False), encoding="utf-8")
            return 0

        with patch.object(agent_supervision_pr, "changed_packages", return_value=["plugins/large", "plugins/small"]), \
             patch.object(agent_supervision, "main", side_effect=fake_supervision):
            result = agent_supervision_pr.main([
                "--root", str(self.root), "--base", self.base_sha, "--config", str(self.base / "trusted.yaml"),
                "--report-dir", str(report_dir), "--summary", str(summary),
            ])
        self.assertEqual(result, 1)
        self.assertLessEqual(summary.stat().st_size, 1_048_576)
        self.assertIn("Résumé incomplet", summary.read_text(encoding="utf-8"))
        self.assertIn("Petit rapport.", summary.read_text(encoding="utf-8"))
        self.assertEqual(json.loads((report_dir / "package-0001.json").read_text(encoding="utf-8")), report)

    def test_summary_exactly_at_limit_is_not_omitted(self):
        def fake_supervision(argv):
            Path(argv[argv.index("--report") + 1]).write_text(
                json.dumps({"statut": "termine_revue_humaine_requise"}, ensure_ascii=False),
                encoding="utf-8",
            )
            return 0

        def run(suffix):
            return agent_supervision_pr.main([
                "--root", str(self.root), "--base", self.base_sha, "--config", str(self.base / "trusted.yaml"),
                "--report-dir", str(self.base / f"reports-{suffix}"),
                "--summary", str(self.base / f"summary-{suffix}.md"),
            ])

        with patch.object(agent_supervision_pr, "changed_packages", return_value=["plugins/small"]), \
             patch.object(agent_supervision, "main", side_effect=fake_supervision):
            self.assertEqual(run("first"), 0)
            exact_size = (self.base / "summary-first.md").stat().st_size
            with patch.object(agent_supervision_pr, "MAX_SUMMARY_BYTES", exact_size):
                self.assertEqual(run("exact"), 0)
        self.assertEqual((self.base / "summary-exact.md").stat().st_size, exact_size)
        self.assertNotIn("Résumé incomplet", (self.base / "summary-exact.md").read_text(encoding="utf-8"))

    def test_invalid_report_is_explicitly_reported(self):
        report_dir = self.base / "reports"
        summary = self.base / "summary.md"

        def fake_supervision(argv):
            Path(argv[argv.index("--report") + 1]).write_text("{", encoding="utf-8")
            return 1

        with patch.object(agent_supervision_pr, "changed_packages", return_value=["plugins/broken"]), \
             patch.object(agent_supervision, "main", side_effect=fake_supervision):
            result = agent_supervision_pr.main([
                "--root", str(self.root), "--base", self.base_sha, "--config", str(self.base / "trusted.yaml"),
                "--report-dir", str(report_dir), "--summary", str(summary),
            ])
        self.assertEqual(result, 1)
        self.assertIn("Rapport illisible ou invalide", summary.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
