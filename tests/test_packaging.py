import tempfile
import unittest
from pathlib import Path
from zipfile import ZipFile

from scripts.package_content import package_content


class PackagingTests(unittest.TestCase):
    def test_package_contains_source_files(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            root = Path(temporary_directory)
            source = root / "sample"
            source.mkdir()
            (source / "README.md").write_text("sample", encoding="utf-8")
            archive_path = root / "sample.zip"

            package_content(source, archive_path)

            with ZipFile(archive_path) as archive:
                self.assertIn("sample/README.md", archive.namelist())

    def test_package_rejects_missing_source(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            missing_source = Path(temporary_directory) / "missing"
            with self.assertRaises(ValueError):
                package_content(missing_source, Path(temporary_directory) / "out.zip")


if __name__ == "__main__":
    unittest.main()
