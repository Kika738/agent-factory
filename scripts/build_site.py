"""Build the static catalog site in dist/."""

import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def build_site():
    output = ROOT / "dist"
    shutil.rmtree(output, ignore_errors=True)
    shutil.copytree(ROOT / "frontend", output)
    shutil.copytree(ROOT / "catalog", output / "catalog")
    return output


def main():
    print(f"Built site at {build_site()}")


if __name__ == "__main__":
    main()
