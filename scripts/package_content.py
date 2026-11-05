"""Package a content directory as a ZIP archive."""

import argparse
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def package_content(source_dir, output_file):
    source_dir = Path(source_dir).resolve()
    output_file = Path(output_file).resolve()
    if not source_dir.is_dir():
        raise ValueError(f"Content directory does not exist: {source_dir}")
    output_file.parent.mkdir(parents=True, exist_ok=True)
    with ZipFile(output_file, "w", compression=ZIP_DEFLATED) as archive:
        for path in sorted(source_dir.rglob("*")):
            if path.is_file():
                archive.write(path, path.relative_to(source_dir.parent))
    return output_file


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Content directory to package")
    parser.add_argument("output", type=Path, help="Output ZIP file")
    args = parser.parse_args()
    try:
        result = package_content(args.source, args.output)
    except ValueError as error:
        parser.error(str(error))
    print(f"Created {result}")


if __name__ == "__main__":
    main()
