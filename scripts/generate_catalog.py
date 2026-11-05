"""Generate catalog entries from content manifests."""

import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MANIFESTS = {
    "agents": "agent.yaml",
    "applications": "application.yaml",
    "solutions": "solution.yaml",
}


def generate_catalog():
    catalog = {group: [] for group in MANIFESTS}
    for group, manifest_name in MANIFESTS.items():
        for manifest_path in sorted((ROOT / group).glob(f"*/{manifest_name}")):
            data = yaml.safe_load(manifest_path.read_text(encoding="utf-8")) or {}
            catalog[group].append({
                "name": data.get("name", manifest_path.parent.name),
                "description": data.get("description", ""),
                "path": manifest_path.parent.relative_to(ROOT).as_posix(),
            })
    return catalog


def main():
    output = ROOT / "catalog" / "catalog.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(generate_catalog(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Generated {output.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
