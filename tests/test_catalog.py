import json
import unittest
from pathlib import Path

from scripts.validate_catalog import EXPECTED_GROUPS, validate_catalog

ROOT = Path(__file__).resolve().parents[1]


class CatalogTests(unittest.TestCase):
    def test_catalog_file_has_expected_groups(self):
        catalog = json.loads((ROOT / "catalog" / "catalog.json").read_text(encoding="utf-8"))
        self.assertEqual(set(catalog), set(EXPECTED_GROUPS))
        self.assertEqual(validate_catalog(catalog), [])

    def test_catalog_rejects_entries_without_names(self):
        errors = validate_catalog({"agents": [{}], "applications": [], "solutions": []})
        self.assertEqual(len(errors), 1)


if __name__ == "__main__":
    unittest.main()
