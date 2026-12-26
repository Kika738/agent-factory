"""Report governance gaps without treating metadata as proof of approval."""
import argparse
import json
import sys

from catalog_lib import ROOT, governance_issues, read_plugins


def audit(root=ROOT):
    read_plugins(root)
    findings = []
    for path in sorted((root / 'plugins').glob('*/agenthub.json')):
        metadata = json.loads(path.read_text(encoding='utf-8'))
        if metadata['status'] == 'published':
            issues = governance_issues(metadata)
            if issues:
                findings.append((path.parent.name, issues))
    return findings


def main():
    parser = argparse.ArgumentParser(description='Contrôler la gouvernance des plugins publiés.')
    parser.add_argument('--strict', action='store_true',
                        help='Échouer si un plugin publié présente un écart de gouvernance.')
    args = parser.parse_args()
    try:
        findings = audit()
    except (ValueError, OSError) as error:
        print(f'Erreur de validation : {error}', file=sys.stderr)
        return 1
    for name, issues in findings:
        print(f'{name}: {", ".join(issues)}')
    print(f'{len(findings)} plugin(s) publié(s) avec des écarts de gouvernance.')
    return int(args.strict and bool(findings))


if __name__ == '__main__':
    sys.exit(main())
