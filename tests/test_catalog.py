import json
import shutil
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path
from unittest.mock import patch

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from catalog_lib import ROOT, build, read_entries, generate
from audit_agent_governance import audit, main as governance_main


class ProjectFixture:
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for folder in ['schemas', 'frontend']:
            shutil.copytree(ROOT / folder, self.root / folder)
        for folder in ['solutions', 'applications', 'agents', 'plugins']:
            (self.root / folder).mkdir()
        (self.root / 'site.yaml').write_text('title: Test\nrepository_url: ""\n')

    def entry(self, id='example', kind='solutions', visibility=None):
        folder = self.root / kind / id
        profile = folder / '.github' / 'agents' / (id + '.agent.md')
        profile.parent.mkdir(parents=True)
        profile.write_text('---\nname: Example\ndescription: Test fixture\n---\n\n# Test\n')
        (folder / 'README.md').write_text('# Test fixture\n')
        meta = dict(id=id, name='Test', description='Test fixture', owner='Test', version='1.0.0',
                    technologies=['Python'],
                    agent_profile=f'.github/agents/{id}.agent.md')
        if visibility is not None:
            meta['visibility'] = visibility
        if kind != 'agents':
            meta['category'] = 'Test'
        if kind == 'applications':
            meta['gitlab_project_id'] = 42
        if kind == 'agents':
            meta['agent_type'] = 'Développement'
        filename = {'solutions': 'solution.yaml', 'applications': 'application.yaml',
                    'agents': 'agent.yaml'}[kind]
        path = folder / filename
        path.write_text(yaml.safe_dump(meta))
        return folder, path, meta

    def plugin(self, name='review-tools', visibility=None, status='published', with_agent=True):
        folder = self.root / 'plugins' / name
        folder.mkdir(parents=True)
        (folder / 'README.md').write_text('# Review tools\n')
        (folder / 'plugin.json').write_text(json.dumps({
            '$schema': 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
            'name': name, 'description': 'Tools for reviewing changes.', 'version': '1.2.0',
            'author': {'name': 'Platform team'},
        }))
        metadata = {'status': status, 'agents': []}
        if visibility is not None:
            metadata['visibility'] = visibility
        if with_agent:
            profile_path = 'com.github.copilot/agents/reviewer.agent.md'
            profile = folder / profile_path
            profile.parent.mkdir(parents=True)
            profile.write_text('---\nname: Change reviewer\ndescription: Reviews a change.\n---\n\nReview changes.\n')
            metadata['agents'].append({'profile': profile_path, 'agent_type': 'Architecture'})
        else:
            metadata['agent_type'] = 'Tests/QA'
        skill = folder / 'skills' / 'review-checklist'
        skill.mkdir(parents=True)
        (skill / 'SKILL.md').write_text(
            '---\nname: review-checklist\ndescription: A review checklist.\n---\n\nCheck the change.\n')
        (folder / 'agenthub.json').write_text(json.dumps(metadata))
        return folder



class ProjectTest(ProjectFixture, unittest.TestCase):
    def test_governance_audit_reports_published_plugins_only(self):
        complete = self.plugin('complete')
        metadata_path = complete / 'agenthub.json'
        metadata = json.loads(metadata_path.read_text())
        metadata['governance'] = {
            'business_owner': 'Product team', 'technical_owner': 'Platform team',
            'criticality': 'high', 'review_due': '2099-12-31',
        }
        metadata_path.write_text(json.dumps(metadata))
        overdue = self.plugin('overdue')
        overdue_path = overdue / 'agenthub.json'
        overdue_metadata = json.loads(overdue_path.read_text())
        overdue_metadata['governance'] = {**metadata['governance'], 'review_due': '2000-01-01'}
        overdue_path.write_text(json.dumps(overdue_metadata))
        self.plugin('missing')
        self.plugin('draft', status='draft')
        self.assertEqual(audit(self.root), [
            ('missing', ['gouvernance absente']),
            ('overdue', ['review_due dépassée (2000-01-01)']),
        ])
        self.assertEqual(len(read_entries(self.root)), 3)

    def test_governance_rejects_malformed_metadata(self):
        folder = self.plugin()
        path = folder / 'agenthub.json'
        metadata = json.loads(path.read_text())
        for governance in (
            None, {'unexpected': 'value'}, {'technical_owner': '  '},
            {'criticality': 'urgent'}, {'review_due': '2025-02-29'},
            {'review_due': '2025-2-01'},
        ):
            with self.subTest(governance=governance):
                metadata['governance'] = governance
                path.write_text(json.dumps(metadata))
                with self.assertRaisesRegex(ValueError, 'governance'):
                    read_entries(self.root)

    def test_governance_strict_mode_fails_for_gaps(self):
        with patch('audit_agent_governance.audit', return_value=[('example', ['gouvernance absente'])]):
            with patch.object(sys, 'argv', ['audit_agent_governance.py']):
                self.assertEqual(governance_main(), 0)
            with patch.object(sys, 'argv', ['audit_agent_governance.py', '--strict']):
                self.assertEqual(governance_main(), 1)
        with patch('audit_agent_governance.audit', return_value=[]):
            with patch.object(sys, 'argv', ['audit_agent_governance.py', '--strict']):
                self.assertEqual(governance_main(), 0)

    def test_empty_catalog_builds(self):
        output = build(self.root)
        data = json.loads((output / 'data/catalog.json').read_text())
        self.assertEqual(data['items'], [])
        marketplace = json.loads((self.root / '.github/plugin/marketplace.json').read_text())
        self.assertEqual(marketplace['plugins'], [])
        self.assertEqual(data['marketplace_name'], 'test')
        self.assertTrue((output / 'index.html').is_file())

    def test_plugin_agents_and_marketplace_are_generated_from_same_package(self):
        self.plugin()
        entries = read_entries(self.root)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]['plugin_id'], 'review-tools')
        self.assertEqual(entries[0]['agent_type'], 'Architecture')
        output = build(self.root)
        catalog = json.loads((output / 'data/catalog.json').read_text())
        self.assertEqual(catalog['items'][0]['plugin_name'], 'review-tools')
        self.assertEqual(catalog['marketplace']['plugins'][0]['source'], './plugins/review-tools')
        marketplace = json.loads((self.root / '.github/plugin/marketplace.json').read_text())
        self.assertEqual(marketplace['plugins'][0]['version'], '1.2.0')
        archive = next((output / 'downloads').glob('*.zip'))
        with zipfile.ZipFile(archive) as package:
            root = 'review-tools-reviewer/'
            self.assertIn(root + 'plugin.json', package.namelist())
            self.assertIn(root + 'agenthub.json', package.namelist())
            self.assertIn(root + 'skills/review-checklist/SKILL.md', package.namelist())
            self.assertIn(root + 'com.github.copilot/agents/reviewer.agent.md', package.namelist())

    def test_skill_only_plugin_requires_typology_and_is_catalogued(self):
        self.plugin(with_agent=False)
        entry = read_entries(self.root)[0]
        self.assertEqual(entry['name'], 'review-tools')
        self.assertEqual(entry['agent_type'], 'Tests/QA')
        self.assertNotIn('agent_profile', entry)

    def test_plugin_preserves_source_tree_and_readme(self):
        folder = self.plugin()
        (folder / 'README.md').write_text('# Original documentation\n', encoding='utf-8')
        source = folder / '.github' / 'prompts' / 'review.prompt.md'
        source.parent.mkdir(parents=True)
        source.write_text('Review the package.\n', encoding='utf-8')
        source_profile = folder / '.github' / 'agents' / 'reviewer.agent.md'
        source_profile.parent.mkdir(parents=True)
        shutil.copyfile(folder / 'com.github.copilot' / 'agents' / 'reviewer.agent.md', source_profile)
        source_skill = folder / '.github' / 'skills' / 'review-checklist'
        shutil.copytree(folder / 'skills' / 'review-checklist', source_skill)
        output = build(self.root)
        catalog = json.loads((output / 'data/catalog.json').read_text(encoding='utf-8'))
        self.assertEqual(catalog['items'][0]['readme'], '# Original documentation\n')
        self.assertTrue(catalog['items'][0]['plugin_installable'])
        archive = next((output / 'downloads').glob('*.zip'))
        with zipfile.ZipFile(archive) as package:
            self.assertEqual(package.read('review-tools-reviewer/.github/prompts/review.prompt.md'),
                             source.read_bytes())
            self.assertEqual(package.read('review-tools-reviewer/.github/agents/reviewer.agent.md'),
                             package.read('review-tools-reviewer/com.github.copilot/agents/reviewer.agent.md'))
            self.assertEqual(package.read('review-tools-reviewer/.github/skills/review-checklist/SKILL.md'),
                             package.read('review-tools-reviewer/skills/review-checklist/SKILL.md'))

    def test_manual_only_package_is_catalogued_but_not_in_marketplace(self):
        folder = self.plugin(with_agent=False)
        shutil.rmtree(folder / 'skills')
        source = folder / '.github' / 'prompts' / 'review.prompt.md'
        source.parent.mkdir(parents=True)
        source.write_text('Review the package.\n')
        output = build(self.root)
        data = json.loads((output / 'data/catalog.json').read_text(encoding='utf-8'))
        self.assertEqual(len(data['items']), 1)
        self.assertFalse(data['items'][0]['plugin_installable'])
        self.assertEqual(data['marketplace']['plugins'], [])
        self.assertEqual(data['marketplace_plugins'], [])

    def test_nested_source_readme_and_files_are_preserved(self):
        folder = self.plugin()
        source = folder / 'source' / 'agentic_migration_gatape'
        (source / '.github').mkdir(parents=True)
        (source / '.github' / 'AGENTS.md').write_bytes(b'\xff\x00')
        (source / '.github' / 'agents').mkdir()
        shutil.copyfile(folder / 'com.github.copilot' / 'agents' / 'reviewer.agent.md',
                        source / '.github' / 'agents' / 'reviewer.agent.md')
        (source / 'README.md').write_text('# Nested documentation\n', encoding='utf-8')
        (source / 'plugin.json').write_text('Original manifest', encoding='utf-8')
        metadata_path = folder / 'agenthub.json'
        metadata = json.loads(metadata_path.read_text())
        metadata['readme'] = 'source/agentic_migration_gatape/README.md'
        metadata_path.write_text(json.dumps(metadata))
        output = build(self.root)
        data = json.loads((output / 'data/catalog.json').read_text(encoding='utf-8'))
        self.assertEqual(data['items'][0]['readme'], '# Nested documentation\n')
        self.assertTrue(data['items'][0]['plugin_installable'])
        archive = next((output / 'downloads').glob('*.zip'))
        with zipfile.ZipFile(archive) as package:
            self.assertEqual(package.read('review-tools-reviewer/source/agentic_migration_gatape/.github/AGENTS.md'),
                             b'\xff\x00')
            self.assertEqual(package.read('review-tools-reviewer/source/agentic_migration_gatape/plugin.json'),
                             b'Original manifest')
            self.assertEqual(package.read(
                'review-tools-reviewer/source/agentic_migration_gatape/.github/agents/reviewer.agent.md'),
                package.read('review-tools-reviewer/com.github.copilot/agents/reviewer.agent.md'))
        metadata['readme'] = '../site.yaml'
        metadata_path.write_text(json.dumps(metadata))
        with self.assertRaisesRegex(ValueError, 'Chemin relatif invalide'):
            read_entries(self.root)

    def test_nested_source_workflow_is_rejected(self):
        folder = self.plugin()
        workflow = folder / 'source' / 'nested' / '.github' / 'workflows' / 'ci.yml'
        workflow.parent.mkdir(parents=True)
        workflow.write_text('name: forbidden\n')
        with self.assertRaisesRegex(ValueError, r'\.github/workflows'):
            read_entries(self.root)

    def test_legacy_visibility_does_not_exclude_published_plugins(self):
        self.plugin('private-plugin', visibility='private')
        self.plugin('draft-plugin', status='draft')
        output = build(self.root)
        data = json.loads((output / 'data/catalog.json').read_text())
        self.assertEqual([item['plugin_id'] for item in data['items']], ['private-plugin'])
        self.assertNotIn('visibility', data['items'][0])
        marketplace = json.loads((self.root / '.github/plugin/marketplace.json').read_text())
        self.assertEqual([item['name'] for item in marketplace['plugins']], ['private-plugin'])

    def test_plugin_profiles_and_workflows_are_validated(self):
        folder = self.plugin()
        metadata_path = folder / 'agenthub.json'
        metadata = json.loads(metadata_path.read_text())
        metadata['agents'][0]['profile'] = 'com.github.copilot/agents/missing.agent.md'
        metadata_path.write_text(json.dumps(metadata))
        with self.assertRaisesRegex(ValueError, 'profil d’agent invalide'):
            read_entries(self.root)
        metadata['agents'][0]['profile'] = 'com.github.copilot/agents/reviewer.agent.md'
        metadata_path.write_text(json.dumps(metadata))
        workflow = folder / '.github' / 'workflows' / 'publish.yml'
        workflow.parent.mkdir(parents=True)
        workflow.write_text('name: forbidden\n')
        with self.assertRaisesRegex(ValueError, r'\.github/workflows'):
            read_entries(self.root)

    def test_plugin_schema_stays_closed_and_skill_only_needs_typology(self):
        folder = self.plugin(with_agent=False)
        metadata_path = folder / 'agenthub.json'
        metadata = json.loads(metadata_path.read_text())
        metadata.pop('agent_type')
        metadata_path.write_text(json.dumps(metadata))
        with self.assertRaisesRegex(ValueError, 'agent_type requis'):
            read_entries(self.root)
        plugin_path = folder / 'plugin.json'
        plugin = json.loads(plugin_path.read_text())
        plugin['agent_type'] = 'Tests/QA'
        plugin_path.write_text(json.dumps(plugin))
        with self.assertRaisesRegex(ValueError, 'champs inconnus'):
            read_entries(self.root)

    def test_new_folder_is_discovered_and_application_id_preserved(self):
        self.entry()
        self.entry('client-app', 'applications')
        entries = read_entries(self.root)
        self.assertEqual(len(entries), 2)
        application = next(e for e in entries if e['kind'] == 'applications')
        self.assertEqual(application['gitlab_project_id'], 42)
        self.assertEqual(application['agent_type'], 'À classifier')
        self.assertEqual([item['kind'] for item in json.loads(generate(self.root).read_text())['items']],
                         ['solutions'])

    def test_application_typology_is_preserved_and_validated(self):
        _, path, meta = self.entry('client-app', 'applications')
        typed_meta = {**meta, 'agent_name': 'Order assistant', 'agent_type': 'Développement'}
        path.write_text(yaml.safe_dump(typed_meta))
        entry = read_entries(self.root)[0]
        self.assertEqual(entry['agent_type'], 'Développement')
        self.assertEqual(entry['agent_name'], 'Order assistant')
        generated = json.loads(generate(self.root).read_text())['items']
        self.assertEqual(generated[0]['agent_name'], 'Order assistant')
        path.write_text(yaml.safe_dump({**typed_meta, 'agent_type': 'Product Owner'}))
        with self.assertRaisesRegex(ValueError, 'agent_type'):
            read_entries(self.root)
        path.write_text(yaml.safe_dump({**meta, 'agent_type': 'Développement'}))
        with self.assertRaisesRegex(ValueError, 'agent_name'):
            read_entries(self.root)

    def test_agent_package_without_profile_is_catalogued(self):
        folder = self.root / 'agents' / 'skill-only'
        skill = folder / '.github' / 'skills' / 'check-orders'
        skill.mkdir(parents=True)
        (folder / 'README.md').write_text('# Skill package\n')
        (skill / 'SKILL.md').write_text(
            '---\nname: check-orders\ndescription: Check order data.\n---\n\nUse the checklist.\n')
        metadata = dict(id='skill-only', name='Skill only', description='A package containing a skill.',
                        owner='Test team', version='1.0.0', visibility='public', agent_type='Tests/QA',
                        technologies=['Python'])
        (folder / 'agent.yaml').write_text(yaml.safe_dump(metadata))

        entry = read_entries(self.root)[0]
        self.assertEqual(entry['kind'], 'agents')
        self.assertNotIn('agent_profile', entry)
        output = build(self.root)
        catalog = json.loads((output / 'data/catalog.json').read_text())
        self.assertEqual(catalog['items'], [])
        self.assertFalse((output / 'downloads').exists())

    def test_package_tree_is_preserved_and_workflows_are_rejected(self):
        folder, _, _ = self.entry('multi-file', 'agents')
        prompt = folder / '.github' / 'prompts' / 'review.prompt.md'
        prompt.parent.mkdir(parents=True)
        prompt.write_text('Review the package.\n')
        instructions = folder / '.github' / 'instructions' / 'python.instructions.md'
        instructions.parent.mkdir(parents=True)
        instructions.write_text('Follow project Python conventions.\n')
        output = build(self.root)
        self.assertEqual(json.loads((output / 'data/catalog.json').read_text())['items'], [])

        workflow = folder / '.github' / 'workflows' / 'publish.yml'
        workflow.parent.mkdir(parents=True)
        workflow.write_text('name: forbidden\n')
        with self.assertRaisesRegex(ValueError, r'\.github/workflows'):
            read_entries(self.root)

    def test_instruction_only_package_and_skill_structure_are_validated(self):
        folder, manifest, metadata = self.entry('instructions-only', 'agents')
        (folder / '.github' / 'agents' / 'instructions-only.agent.md').unlink()
        metadata.pop('agent_profile')
        (folder / '.github' / 'AGENTS.md').write_text('Instructions for this repository.\n')
        manifest.write_text(yaml.safe_dump(metadata))
        entry = read_entries(self.root)[0]
        self.assertNotIn('agent_profile', entry)

        skill_asset = folder / '.github' / 'skills' / 'has-no-skill' / 'references' / 'guide.md'
        skill_asset.parent.mkdir(parents=True)
        skill_asset.write_text('Reference content.\n')
        with self.assertRaisesRegex(ValueError, 'SKILL.md manquant'):
            read_entries(self.root)

    def test_agent_directory_rejects_non_agent_files(self):
        folder, _, _ = self.entry('agent-files-only', 'agents')
        unsupported = folder / '.github' / 'agents' / 'notes.txt'
        unsupported.write_text('Not an agent profile.\n')
        with self.assertRaisesRegex(ValueError, r'\.agent\.md'):
            read_entries(self.root)

    def test_slug_id_matches_folder_with_spaces_and_uppercase(self):
        folder, _, _ = self.entry('migration-gate4-gward')
        folder.rename(folder.parent / 'Migration Gate4 GWARD')
        entries = read_entries(self.root)
        self.assertEqual(entries[0]['id'], 'migration-gate4-gward')

    def test_legacy_visibility_does_not_exclude_published_resources(self):
        self.entry()
        folder, _, _ = self.entry('confidential', visibility='private')
        (folder / 'internal.txt').write_text('PRIVATE_SENTINEL_123')
        output = build(self.root)
        text = (output / 'data/catalog.json').read_text()
        self.assertIn('confidential', text)
        self.assertIn('PRIVATE_SENTINEL_123', text)
        self.assertEqual(len(list((output / 'downloads').glob('*.zip'))), 2)

    def test_rebuild_removes_assets_of_draft_entries(self):
        _, path, meta = self.entry('draft-entry')
        output = build(self.root)
        self.assertEqual(len(list((output / 'downloads').glob('*.zip'))), 1)
        path.write_text(yaml.safe_dump({**meta, 'status': 'draft'}))
        build(self.root)
        self.assertFalse((output / 'downloads').exists())
        self.assertNotIn('draft-entry', (output / 'data/catalog.json').read_text())

    def test_pending_submission_and_expert_only_verdicts(self):
        folder, path, meta = self.entry('submitted')
        path.write_text(yaml.safe_dump({**meta, 'review_status': 'pending'}))
        (self.root / 'site.yaml').write_text('title: T\nrepository_url: ""\nexperts: [alice]\n')
        reviews = self.root / 'reviews' / 'submitted'
        reviews.mkdir(parents=True)
        (reviews / 'a.json').write_text(json.dumps({'author': 'bob', 'rating': 4, 'verdict': 'validated', 'comment': 'ok'}))
        item = json.loads((build(self.root) / 'data/catalog.json').read_text())['items'][0]
        self.assertEqual(item['review_status'], 'pending')
        self.assertIsNone(item['reviews'][0]['verdict'])
        (reviews / 'b.json').write_text(json.dumps({'author': 'alice', 'verdict': 'needs_work'}))
        item = json.loads((build(self.root) / 'data/catalog.json').read_text())['items'][0]
        self.assertEqual(item['review_status'], 'needs_work')

    def test_invalid_pending_submission_does_not_break_build(self):
        folder, path, meta = self.entry('broken')
        path.write_text(yaml.safe_dump({**meta, 'review_status': 'pending'}))
        (folder / 'README.md').write_text('[x](missing.md)')
        self.assertEqual(read_entries(self.root), [])

    def test_missing_metadata_fails(self):
        incomplete = self.root / 'solutions' / 'incomplete'
        incomplete.mkdir()
        (incomplete / 'README.md').write_text('# Incomplete package')
        with self.assertRaises(ValueError):
            read_entries(self.root)

    def test_empty_directories_are_ignored(self):
        (self.root / 'solutions' / 'empty').mkdir()
        self.assertEqual(read_entries(self.root), [])

    def test_draft_entries_are_not_indexed(self):
        folder = self.root / 'solutions' / 'draft-entry'
        folder.mkdir()
        (folder / 'solution.yaml').write_text(yaml.safe_dump({'status': 'draft'}))
        self.assertEqual(read_entries(self.root), [])

    def test_invalid_status_fails(self):
        folder, path, meta = self.entry()
        path.write_text(yaml.safe_dump({**meta, 'status': 'archived'}))
        with self.assertRaisesRegex(ValueError, 'status'):
            read_entries(self.root)

    def test_invalid_id_version_and_gitlab_id_fail(self):
        _, path, meta = self.entry('app', 'applications')
        for key, value in [('id', 'other'), ('version', 'latest'), ('gitlab_project_id', True)]:
            with self.subTest(key=key):
                path.write_text(yaml.safe_dump({**meta, key: value}))
                with self.assertRaises(ValueError):
                    read_entries(self.root)
        path.write_text(yaml.safe_dump(meta))

    def test_external_file_reference_and_profile_path_fail(self):
        folder, path, meta = self.entry()
        (folder / 'README.md').write_text('[Outside](../../site.yaml)')
        with self.assertRaises(ValueError):
            read_entries(self.root)
        (folder / 'README.md').write_text('# Valid')
        path.write_text(yaml.safe_dump({**meta, 'agent_profile': '../../site.yaml'}))
        with self.assertRaises(ValueError):
            read_entries(self.root)

    def test_symlink_rejected(self):
        folder, _, _ = self.entry()
        try:
            (folder / 'linked.txt').symlink_to(self.root / 'site.yaml')
        except OSError as error:
            self.skipTest(f'Création de liens symboliques non autorisée : {error}')
        with self.assertRaises(ValueError):
            read_entries(self.root)

    def test_repository_url_cannot_embed_token(self):
        (self.root / 'site.yaml').write_text('repository_url: https://token@github.com/test/repo\n')
        with self.assertRaises(ValueError):
            build(self.root)


if __name__ == '__main__':
    unittest.main()
