import io
import json
import os
import shutil
import sys
import tempfile
import unittest
import urllib.error
from email.utils import formatdate
from pathlib import Path
from unittest.mock import patch

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import agent_supervision as supervision


class SupervisionTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        shutil.copyfile(ROOT / "quality-gate.yaml", self.root / "quality-gate.yaml")
        self.package = self.root / "plugins" / "fixture"
        self.package.mkdir(parents=True)
        (self.package / "plugin.json").write_text(json.dumps({
            "name": "fixture",
            "description": "A test package for reviewing fictional documents.",
            "author": {"name": "Example Team"},
            "version": "1.0.0",
        }), encoding="utf-8")
        (self.package / "README.md").write_text("A synthetic review fixture.", encoding="utf-8")
        (self.package / "CHANGELOG.md").write_text("Initial release.", encoding="utf-8")

    def test_orchestrates_reviews_with_static_context_and_records_skipped_files(self):
        (self.package / "image.bin").write_bytes(b"\x00\xff")
        review = {"resume": "Examen effectué.", "constats": []}
        report = {"statut": "incomplet"}
        with patch.object(supervision.cisco_skill_scan, "scan_repository",
                          return_value=(0, "Rapport Cisco fictif")) as scanner, \
             patch.object(supervision, "invoke_model", return_value=review) as model:
            supervision.supervise(self.root, "plugins/fixture", "model-test", "key-test", report)

        self.assertEqual(report["statut"], "termine_revue_humaine_requise")
        self.assertEqual(report["fichiers_non_analyses"], ["plugins/fixture/image.bin"])
        scanner.assert_called_once_with(self.root, package_roots=("plugins/fixture",))
        self.assertEqual(model.call_count, 4)
        for call in model.call_args_list[:3]:
            context = call.args[4]
            self.assertEqual(context["analyse_statique"]["cisco"]["rapport"], "Rapport Cisco fictif")
            self.assertTrue(context["fichiers"])
            self.assertIn("tools", context["regles"])
        orchestrator_context = model.call_args_list[3].args[4]
        self.assertEqual(set(orchestrator_context["agents"]), {"securite", "conformite", "qualite"})
        self.assertIn("analyse_statique", orchestrator_context)
        self.assertNotIn("fichiers", orchestrator_context)
        self.assertNotIn("regles", orchestrator_context)
        self.assertNotIn("fichiers", report)

    def test_continues_to_api_when_static_gate_flags_sensitive_data(self):
        (self.package / "example.txt").write_text("access_token=AbCdEfGhIjKlMnOp123456789", encoding="utf-8")
        review = {"resume": "Examen avec alerte statique.", "constats": []}
        report = {"statut": "incomplet"}
        with patch.object(supervision.cisco_skill_scan, "scan_repository", return_value=(0, "ok")), \
             patch.object(supervision, "invoke_model", return_value=review) as model:
            supervision.supervise(self.root, "plugins/fixture", "model-test", "key-test", report)
        self.assertEqual(model.call_count, 4)
        self.assertEqual(report["statut"], "termine_revue_humaine_requise")
        self.assertTrue(any(f["criterion"] == "secrets" for f in report["analyse_statique"]["agent_quality_gate"]))

    def test_explicit_trusted_rules_override_package_checkout_rules(self):
        trusted = self.root / "trusted.yaml"
        config = yaml.safe_load((self.root / "quality-gate.yaml").read_text(encoding="utf-8"))
        config["secrets"]["internal_domains"] = ["example.invalid"]
        trusted.write_text(yaml.safe_dump(config), encoding="utf-8")
        config["secrets"]["internal_domains"] = []
        (self.root / "quality-gate.yaml").write_text(yaml.safe_dump(config), encoding="utf-8")
        (self.package / "README.md").write_text("Reference: api.example.invalid", encoding="utf-8")
        report = {"statut": "incomplet"}
        review = {"resume": "Règles de confiance appliquées.", "constats": []}
        with patch.object(supervision.cisco_skill_scan, "scan_repository", return_value=(0, "ok")), \
             patch.object(supervision, "invoke_model", return_value=review) as model:
            supervision.supervise(
                self.root, "plugins/fixture", "model-test", "key-test", report, config_path=trusted
            )
        self.assertEqual(model.call_count, 4)
        self.assertTrue(any(
            f["criterion"] == "secrets" and "example.invalid" in f["message"]
            for f in report["analyse_statique"]["agent_quality_gate"]
        ))
        self.assertEqual(model.call_args_list[0].args[4]["regles"]["secrets"]["internal_domains"], ["example.invalid"])

    def test_scanner_error_and_invalid_package_stop_before_api(self):
        report = {"statut": "incomplet"}
        with patch.object(supervision.cisco_skill_scan, "scan_repository", return_value=(2, "scanner absent")), \
             patch.object(supervision, "invoke_model") as model:
            with self.assertRaisesRegex(supervision.SupervisionError, "Cisco"):
                supervision.supervise(self.root, "plugins/fixture", "model-test", "key-test", report)
        model.assert_not_called()
        with self.assertRaises(supervision.SupervisionError):
            supervision.select_package(self.root, "plugins/../outside")

    def test_scanner_finding_is_preserved_even_if_agents_find_nothing(self):
        report = {"statut": "incomplet"}
        review = {"resume": "Aucun constat supplémentaire.", "constats": []}
        with patch.object(supervision.cisco_skill_scan, "scan_repository",
                          return_value=(1, "HIGH: finding fictif")), \
             patch.object(supervision, "invoke_model", return_value=review):
            supervision.supervise(self.root, "plugins/fixture", "model-test", "key-test", report)
        self.assertEqual(report["analyse_statique"]["cisco"]["etat"], "constats_ou_erreur_a_verifier")
        self.assertIn("HIGH", report["analyse_statique"]["cisco"]["rapport"])

    def test_api_request_and_invalid_response(self):
        review = {"resume": "Un résultat fictif.", "constats": []}
        response = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(review)}}]}
        with patch("agent_supervision.urllib.request.build_opener") as build:
            build.return_value.open.return_value = io.BytesIO(json.dumps(response).encode())
            actual = supervision.invoke_model("fake-model", "fake-key", "securite", "Review", {"test": 1})
            request = build.return_value.open.call_args.args[0]
            self.assertEqual(actual, review)
            self.assertEqual(request.full_url, supervision.API_URL)
            self.assertEqual(request.get_header("Authorization"), "Bearer fake-key")
            payload = json.loads(request.data)
            self.assertEqual(payload["model"], "fake-model")
            self.assertNotIn("fake-key", request.data.decode())
            fenced = f"```json\n{json.dumps(review)}\n```"
            response["choices"][0]["message"]["content"] = fenced
            build.return_value.open.return_value = io.BytesIO(json.dumps(response).encode())
            self.assertEqual(supervision.invoke_model("fake-model", "fake-key", "securite", "Review", {}), review)
            response["choices"][0]["message"]["content"] = '{"resume":"x","constats":[{}]}'
            build.return_value.open.return_value = io.BytesIO(json.dumps(response).encode())
            with self.assertRaisesRegex(supervision.SupervisionError, "sévérité"):
                supervision.invoke_model("fake-model", "fake-key", "securite", "Review", {})

    def test_api_failure_reports_status_without_echoing_credentials(self):
        error = urllib.error.HTTPError(supervision.API_URL, 401, "fake-key", {}, None)
        with patch("agent_supervision.urllib.request.build_opener") as build:
            build.return_value.open.side_effect = error
            with self.assertRaises(supervision.SupervisionError) as raised:
                supervision.invoke_model("fake-model", "fake-key", "securite", "Review", {})
        self.assertIn("HTTP 401", str(raised.exception))
        self.assertNotIn("fake-key", str(raised.exception))

    def test_api_retries_on_http_429_before_succeeding(self):
        review = {"resume": "Réponse après attente.", "constats": []}
        response = {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(review)}}]}
        rate_limit = urllib.error.HTTPError(supervision.API_URL, 429, "Too Many Requests", {"Retry-After": "2"}, None)
        with patch("agent_supervision.urllib.request.build_opener") as build, \
             patch("agent_supervision.time.sleep") as sleep:
            build.return_value.open.side_effect = [rate_limit, io.BytesIO(json.dumps(response).encode())]
            actual = supervision.invoke_model("fake-model", "fake-key", "orchestrateur", "Review", {})
        self.assertEqual(actual, review)
        sleep.assert_called_once_with(2)

    def test_api_does_not_retry_before_http_date_when_delay_exceeds_budget(self):
        error = urllib.error.HTTPError(
            supervision.API_URL, 429, "Too Many Requests", {"Retry-After": formatdate(1090, usegmt=True)}, None,
        )
        with patch("agent_supervision.urllib.request.build_opener") as build, \
             patch("agent_supervision.time.time", return_value=1000), \
             patch("agent_supervision.time.sleep") as sleep:
            build.return_value.open.side_effect = error
            with self.assertRaisesRegex(supervision.SupervisionError, "HTTP 429.*relancez plus tard"):
                supervision.invoke_model("fake-model", "fake-key", "orchestrateur", "Review", {})
        build.return_value.open.assert_called_once()
        sleep.assert_not_called()

    def test_cli_writes_completed_report(self):
        target = self.root / "report.json"
        review = {"resume": "Avis fictif.", "constats": []}
        with patch.dict(os.environ, {"CAPGEMINI_MODEL": "model-test", "CAPGEMINI_API_KEY": "key-test"}), \
             patch.object(supervision.cisco_skill_scan, "scan_repository", return_value=(0, "ok")), \
             patch.object(supervision, "invoke_model", return_value=review):
            result = supervision.main([
                "--root", str(self.root), "--entry", "plugins/fixture",
                "--report", str(target), "--autoriser-envoi",
            ])
        self.assertEqual(result, 0)
        report = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(report["statut"], "termine_revue_humaine_requise")
        self.assertEqual(len(report["agents"]), 3)
        self.assertIn("analyse_statique", report)
        self.assertNotIn("key-test", target.read_text(encoding="utf-8"))

    def test_cli_writes_incomplete_report_on_api_failure(self):
        target = self.root / "report.json"
        with patch.dict(os.environ, {"CAPGEMINI_MODEL": "model-test", "CAPGEMINI_API_KEY": "key-test"}), \
             patch.object(supervision.cisco_skill_scan, "scan_repository", return_value=(0, "ok")), \
             patch.object(supervision, "invoke_model", side_effect=supervision.SupervisionError("API indisponible")):
            result = supervision.main([
                "--root", str(self.root), "--entry", "plugins/fixture",
                "--report", str(target), "--autoriser-envoi",
            ])
        self.assertEqual(result, 1)
        report = json.loads(target.read_text(encoding="utf-8"))
        self.assertEqual(report["statut"], "incomplet")
        self.assertEqual(report["erreur"], "API indisponible")
        self.assertIn("analyse_statique", report)
        self.assertNotIn("key-test", target.read_text(encoding="utf-8"))

    def test_cli_requires_consent_and_refuses_report_inside_package(self):
        with patch.dict(os.environ, {"CAPGEMINI_MODEL": "model-test", "CAPGEMINI_API_KEY": "key-test"}), \
             patch.object(supervision, "invoke_model") as model, \
             patch("sys.stderr", new_callable=io.StringIO):
            with self.assertRaises(SystemExit):
                supervision.main(["--root", str(self.root), "--entry", "plugins/fixture",
                                  "--report", str(self.root / "report.json")])
            with self.assertRaises(SystemExit):
                supervision.main(["--root", str(self.root), "--entry", "plugins/fixture",
                                  "--report", str(self.package / "report.json"), "--autoriser-envoi"])
        model.assert_not_called()
        self.assertFalse((self.package / "report.json").exists())


if __name__ == "__main__":
    unittest.main()
