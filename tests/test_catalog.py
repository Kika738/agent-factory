import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from catalog_lib import ROOT, build, read_entries, generate


class ProjectFixture:
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        for folder in ['schemas', 'frontend']:
            shutil.copytree(ROOT / folder, self.root / folder)
        for folder in ['solutions', 'applications']:
            (self.root / folder).mkdir()
        (self.root / 'site.yaml').write_text('title: Test\nrepository_url: ""\n')

    def entry(self, id='example', kind='solutions', visibility='public'):
        folder = self.root / kind / id
        profile = folder / '.github' / 'agents' / (id + '.agent.md')
        profile.parent.mkdir(parents=True)
        profile.write_text('---\nname: Example\ndescription: Test fixture\n---\n\n# Test\n')
        (folder / 'README.md').write_text('# Test fixture\n')
        meta = dict(id=id, name='Test', description='Test fixture', owner='Test', version='1.0.0',
                    visibility=visibility, category='Test', technologies=['Python'],
                    agent_profile=f'.github/agents/{id}.agent.md')
        if kind == 'applications':
            meta['gitlab_project_id'] = 42
        filename = 'solution.yaml' if kind == 'solutions' else 'application.yaml'
        path = folder / filename
        path.write_text(yaml.safe_dump(meta))
        return folder, path, meta



class ProjectTest(ProjectFixture, unittest.TestCase):
    def test_empty_catalog_builds(self):
        output = build(self.root)
        data = json.loads((output / 'data/catalog.json').read_text())
        self.assertEqual(data['items'], [])
        self.assertTrue((output / 'index.html').is_file())

    def test_new_folder_is_discovered_and_application_id_preserved(self):
        self.entry()
        self.entry('client-app', 'applications')
        entries = read_entries(self.root)
        self.assertEqual(len(entries), 2)
        application = next(e for e in entries if e['kind'] == 'applications')
        self.assertEqual(application['gitlab_project_id'], 42)
        self.assertEqual(application['agent_type'], 'À classifier')
        self.assertEqual(len(json.loads(generate(self.root).read_text())['items']), 2)

    def test_application_typology_is_preserved_and_validated(self):
        _, path, meta = self.entry('client-app', 'applications')
        path.write_text(yaml.safe_dump({**meta, 'agent_type': 'Tests/QA'}))
        entry = read_entries(self.root)[0]
        self.assertEqual(entry['agent_type'], 'Tests/QA')
        path.write_text(yaml.safe_dump({**meta, 'agent_type': 'Product Owner'}))
        with self.assertRaisesRegex(ValueError, 'agent_type'):
            read_entries(self.root)

    def test_slug_id_matches_folder_with_spaces_and_uppercase(self):
        folder, _, _ = self.entry('migration-gate4-gward')
        folder.rename(folder.parent / 'Migration Gate4 GWARD')
        entries = read_entries(self.root)
        self.assertEqual(entries[0]['id'], 'migration-gate4-gward')

    def test_public_build_excludes_private_names_and_resources(self):
        self.entry()
        folder, _, _ = self.entry('confidential', visibility='private')
        (folder / 'internal.txt').write_text('PRIVATE_SENTINEL_123')
        output = build(self.root, 'public')
        text = (output / 'data/catalog.json').read_text()
        self.assertNotIn('confidential', text)
        self.assertNotIn('PRIVATE_SENTINEL_123', text)
        self.assertEqual(len(list((output / 'downloads').glob('*.zip'))), 1)
        self.assertFalse(any('confidential' in p.name for p in output.rglob('*')))

    def test_rebuild_removes_previously_exported_private_assets(self):
        self.entry('private-entry', visibility='private')
        output = build(self.root, 'private')
        self.assertEqual(len(list((output / 'downloads').glob('*.zip'))), 1)
        build(self.root, 'public')
        self.assertFalse((output / 'downloads').exists())
        self.assertNotIn('private-entry', (output / 'data/catalog.json').read_text())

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
        (folder / 'linked.txt').symlink_to(self.root / 'site.yaml')
        with self.assertRaises(ValueError):
            read_entries(self.root)

    def test_repository_url_cannot_embed_token(self):
        (self.root / 'site.yaml').write_text('repository_url: https://token@github.com/test/repo\n')
        with self.assertRaises(ValueError):
            build(self.root)


if __name__ == '__main__':
    unittest.main()
