"""Validate the catalog's structure and entries."""

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CATALOG_PATH = ROOT / "catalog" / "catalog.json"
EXPECTED_GROUPS = ("agents", "applications", "solutions")


def validate_catalog(catalog):
    errors = []
    for group in EXPECTED_GROUPS:
        entries = catalog.get(group)
        if not isinstance(entries, list):
            errors.append(f"'{group}' must be a list")
            continue
        for index, entry in enumerate(entries):
            if not isinstance(entry, dict) or not entry.get("name"):
                errors.append(f"'{group}[{index}]' must be an object with a name")
    return errors


def main():
    try:
        catalog = json.loads(CATALOG_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise SystemExit(f"Cannot read catalog: {error}") from error
    errors = validate_catalog(catalog) if isinstance(catalog, dict) else ["catalog must be a JSON object"]
    if errors:
        raise SystemExit("\n".join(errors))
    print("Catalog is valid.")


if __name__ == "__main__":
    main()
