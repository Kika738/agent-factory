import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from subprocess import CompletedProcess

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from cisco_skill_scan import _run_scan, changed_packages, discover_targets, scan_repository, stage_targets


class CiscoSkillScanTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def test_discovers_only_supported_skills_and_agent_profiles(self):
        skill = self.root / "plugins" / "example" / "skills" / "review" / "SKILL.md"
        agent = self.root / "applications" / "demo" / ".github" / "agents" / "reviewer.agent.md"
        unrelated = self.root / "plugins" / "example" / "README.md"
        for path in (skill, agent, unrelated):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("content", encoding="utf-8")

        targets = discover_targets(self.root)

        self.assertEqual(targets.skills, (skill,))
        self.assertEqual(targets.agents, (agent,))

    def test_stages_skills_with_resources_and_agents_as_lenient_skill_files(self):
        skill_dir = self.root / "plugins" / "example" / "skills" / "review"
        skill_file = skill_dir / "SKILL.md"
        resource = skill_dir / "scripts" / "check.py"
        agent_file = self.root / "plugins" / "example" / "com.github.copilot" / "agents" / "reviewer.agent.md"
        for path, content in (
            (skill_file, "---\nname: review\n---\nReview the changes."),
            (resource, "print('check')"),
            (agent_file, "---\nname: Reviewer\n---\nReview the code."),
        ):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content, encoding="utf-8")
        staging = self.root / "staging"
        staging.mkdir()

        skills_root, agents_root, mapping = stage_targets(self.root, staging)

        staged_skill = skills_root / skill_file.parent.relative_to(self.root) / "SKILL.md"
        self.assertTrue(staged_skill.is_file())
        self.assertTrue((staged_skill.parent / "scripts" / "check.py").is_file())
        staged_agent = next(agents_root.rglob("SKILL.md"))
        self.assertEqual(staged_agent.read_text(encoding="utf-8"), agent_file.read_text(encoding="utf-8"))
        self.assertEqual(staged_agent.parent.parent, agents_root)
        staged_agent_path = staged_agent.relative_to(staging).as_posix()
        self.assertEqual(mapping[staged_agent_path], agent_file.relative_to(self.root).as_posix())

    def test_scans_only_changed_packages_and_combines_results(self):
        skill = self.root / "plugins" / "changed" / "skills" / "review" / "SKILL.md"
        agent = self.root / "plugins" / "changed" / "agents" / "reviewer.agent.md"
        unrelated = self.root / "plugins" / "unchanged" / "agents" / "old.agent.md"
        for path in (skill, agent, unrelated):
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text("---\nname: scan-test\n---\nReview content.", encoding="utf-8")

        with patch(
            "cisco_skill_scan.subprocess.run",
            return_value=CompletedProcess(
                args=[],
                returncode=0,
                stdout="plugins/changed/file.txt\nREADME.md\n",
                stderr="",
            ),
        ):
            packages = changed_packages(self.root, "base-sha")
        with patch(
            "cisco_skill_scan.subprocess.run",
            return_value=CompletedProcess(
                args=[],
                returncode=0,
                stdout="plugins/changed/file.txt\nREADME.md\n",
                stderr="",
            ),
        ), patch(
            "cisco_skill_scan._run_scan",
            side_effect=[
                CompletedProcess(args=[], returncode=1, stdout="HIGH finding", stderr=""),
                CompletedProcess(args=[], returncode=0, stdout="No high findings", stderr=""),
            ],
        ) as run_scan:
            exit_code, report = scan_repository(self.root, base="base-sha")

        self.assertEqual(packages, ("plugins/changed",))
        self.assertEqual(exit_code, 1)
        self.assertEqual(run_scan.call_count, 2)
        self.assertIn("HIGH finding", report)
        self.assertIn("No high findings", report)
        self.assertIn("plugins/changed/agents/reviewer.agent.md", report)
        self.assertNotIn("plugins/unchanged/agents/old.agent.md", report)

    def test_scans_only_explicitly_selected_package(self):
        for package in ("selected", "other"):
            skill = self.root / "plugins" / package / "skills" / "review" / "SKILL.md"
            skill.parent.mkdir(parents=True, exist_ok=True)
            skill.write_text("test", encoding="utf-8")
        staged = []
        def capture_scan(scanner, target_root, lenient, root, use_llm_judge=False):
            staged.extend(path.relative_to(target_root).as_posix() for path in target_root.rglob("SKILL.md"))
            return CompletedProcess(args=[], returncode=0, stdout="scan complete", stderr="")
        with patch("cisco_skill_scan._run_scan", side_effect=capture_scan) as run_scan:
            code, _ = scan_repository(self.root, package_roots=("plugins/selected",))
        self.assertEqual(code, 0)
        self.assertEqual(run_scan.call_count, 1)
        self.assertEqual(staged, ["plugins/selected/skills/review/SKILL.md"])

    def test_cisco_subprocess_does_not_inherit_model_api_key(self):
        with patch.dict(os.environ, {"CAPGEMINI_API_KEY": "test-key"}), \
             patch("cisco_skill_scan.subprocess.run", return_value=CompletedProcess(
                 args=[], returncode=0, stdout="", stderr=""
             )) as run:
            _run_scan("scanner", self.root, False, self.root)
        self.assertNotIn("CAPGEMINI_API_KEY", run.call_args.kwargs["env"])
        self.assertNotIn("--adjudicate", run.call_args.args[0])

    def test_llm_judge_enables_cisco_adjudication(self):
        with patch("cisco_skill_scan.subprocess.run", return_value=CompletedProcess(
            args=[], returncode=0, stdout="", stderr=""
        )) as run:
            _run_scan("scanner", self.root, False, self.root, use_llm_judge=True)
        self.assertIn("--adjudicate", run.call_args.args[0])

    def test_llm_judge_requires_model_and_api_key(self):
        with patch.dict(os.environ, {}, clear=True):
            code, report = scan_repository(self.root, use_llm_judge=True)
        self.assertEqual(code, 2)
        self.assertIn("SKILL_SCANNER_LLM_API_KEY", report)

    def test_reports_failed_adjudication_without_litellm_banner(self):
        skill = self.root / "plugins" / "demo" / "skills" / "review" / "SKILL.md"
        skill.parent.mkdir(parents=True)
        skill.write_text("test", encoding="utf-8")
        result = CompletedProcess(
            args=[],
            returncode=1,
            stdout=(
                "Give Feedback / Get Help: https://github.com/BerriAI/litellm/issues/new\n"
                "LiteLLM.Info: If you need to debug this error, use `litellm.turn_on_debug()'.\n"
                "# Agent Skills Security Scan Report\n- **High:** 1\n"
            ),
            stderr="Adjudication is not producing verdicts (Error code: 403 - Access denied).",
        )
        environment = {"SKILL_SCANNER_LLM_API_KEY": "key", "SKILL_SCANNER_LLM_MODEL": "model"}
        with patch.dict(os.environ, environment), patch("cisco_skill_scan._run_scan", return_value=result):
            code, report = scan_repository(self.root, package_roots=("plugins/demo",), use_llm_judge=True)
        self.assertEqual(code, 1)
        self.assertNotIn("LiteLLM.Info", report)
        self.assertNotIn("Give Feedback", report)
        self.assertIn("Adjudication LLM sans verdict", report)
        self.assertIn("Error code: 403", report)
        self.assertIn("- **High:** 1", report)


if __name__ == "__main__":
    unittest.main()
