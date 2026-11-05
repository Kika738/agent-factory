import json
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_catalog import ProjectFixture
from catalog_lib import build


class PackagingTest(ProjectFixture, unittest.TestCase):
    def test_binary_assets_skills_and_relative_paths_preserved(self):
        folder, _, _ = self.entry()
        skill = folder / '.github/skills/test-skill'
        (skill / 'assets').mkdir(parents=True)
        (skill / 'SKILL.md').write_text('---\nname: test-skill\ndescription: Test fixture\n---\n[Asset](assets/data.bin)\n')
        raw = bytes(range(256))
        (skill / 'assets/data.bin').write_bytes(raw)
        output = build(self.root)
        archive = next((output / 'downloads').glob('*.zip'))
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            self.assertEqual(z.read('example/.github/skills/test-skill/assets/data.bin'), raw)
            workspace = json.loads(z.read('example/example.code-workspace'))
            self.assertEqual(workspace['folders'], [{'path': '.'}])
        catalog = json.loads((output / 'data/catalog.json').read_text())
        binary = next(f for f in catalog['items'][0]['files'] if f['path'].endswith('data.bin'))
        self.assertIsNone(binary['content'])

    def test_large_text_is_in_archive_but_not_in_preview(self):
        folder, _, _ = self.entry()
        (folder / 'large.txt').write_text('x' * 200_001)
        output = build(self.root)
        data = json.loads((output / 'data/catalog.json').read_text())
        self.assertIsNone(next(f for f in data['items'][0]['files'] if f['path'] == 'large.txt')['content'])
        with zipfile.ZipFile(next((output / 'downloads').glob('*.zip'))) as z:
            self.assertEqual(len(z.read('example/large.txt')), 200_001)

    def test_invalid_skill_metadata_rejected(self):
        folder, _, _ = self.entry()
        skill = folder / '.github/skills/test-skill'
        skill.mkdir(parents=True)
        (skill / 'SKILL.md').write_text('---\nname: different\ndescription: Fixture\n---\n')
        with self.assertRaises(ValueError):
            build(self.root)


if __name__ == '__main__':
    unittest.main()
