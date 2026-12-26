import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class QualityGateTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.git('init', '--quiet', '--template=')

    def git(self, *args):
        return subprocess.run(
            ['git', '-c', 'user.name=Test', '-c', 'user.email=test@example.com',
             '-c', 'commit.gpgsign=false', *args],
            cwd=self.root, check=True, capture_output=True, text=True,
        ).stdout.strip()

    def commit(self, message):
        self.git('add', '.')
        self.git('commit', '--quiet', '-m', message)
        return self.git('rev-parse', 'HEAD')

    def write(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding='utf-8')

    def run_gate(self, base):
        return subprocess.run(
            [sys.executable, '-I', str(ROOT / 'scripts' / 'agent_quality_gate.py'),
             '--root', str(self.root), '--config', str(ROOT / 'quality-gate.yaml'),
             '--base', base],
            cwd=self.root, capture_output=True, text=True, encoding='utf-8',
        )

    def test_scans_only_changed_packages_and_blocks_private_data_without_echoing_it(self):
        self.write('agents/legacy/README.md', 'Old package without required metadata.')
        base = self.commit('Add legacy package')
        plugin = 'plugins/quality-fixture'
        description = 'Review changes for completeness and identify missing tests.'
        self.write(f'{plugin}/plugin.json', json.dumps({
            'name': 'quality-fixture', 'description': description, 'version': '1.0.0',
            'author': {'name': 'Platform Team'},
        }))
        self.write(f'{plugin}/agenthub.json', '{"status":"published","visibility":"private"}')
        self.write(f'{plugin}/CHANGELOG.md', '## 1.0.0\n\n- Initial release.\n')
        self.write(f'{plugin}/com.github.copilot/agents/quality-fixture.agent.md', f"""---
name: Quality Fixture
description: {description}
tools: [read, search]
---

## Role
You review pull requests and explain which changes require extra attention before they can be released.

## Scope
Read the affected files, locate the corresponding test cases, and list important gaps with references to the code.

## Limits
Do not modify the source files. Explain what you could not verify and ask the maintainer to review those areas.
""")
        self.write(f'{plugin}/source/contacts.txt', 'Documentation sample: contact@example.com\nhost.ftgroup\n')
        self.commit('Add quality fixture')
        result = self.run_gate(base)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn(plugin, result.stdout)
        self.assertNotIn('agents/legacy', result.stdout)
        self.assertIn('domaine interne', result.stdout)

        email = 'contributor@contact.invalid'
        self.write(f'{plugin}/source/contacts.txt', f'Contact: {email}\n')
        self.commit('Add synthetic contact')
        result = self.run_gate(base)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('contacts.txt:1', result.stdout)
        self.assertIn('Données perso.', result.stdout)
        self.assertNotIn(email, result.stdout)
