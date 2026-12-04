#!/usr/bin/env python3
"""Transforme une demande de publication (issue) en dossier d'agent prêt pour une pull request."""
import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MARKER = '<!-- agent-hub-publication -->'
ZIP_URL = re.compile(r'https://github\.com/(?:user-attachments/files/\d+|[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+/files/\d+)/[^\s)\]]+\.zip')
ID = re.compile(r'^[a-z][a-z0-9]*(-[a-z0-9]+)*$')
MAX_ZIP = 20 * 1024 * 1024
MAX_FILES = 300


def parse(body):
    if MARKER not in body:
        raise ValueError('Demande non reconnue.')
    block = re.search(r'```json\s*(\{.*?\})\s*```', body, re.S)
    if not block:
        raise ValueError('Bloc JSON de métadonnées introuvable.')
    meta = json.loads(block.group(1))
    kind = meta.get('kind')
    agent_id = meta.get('id', '')
    if kind not in ('applications', 'solutions') or not ID.match(agent_id):
        raise ValueError('Type ou identifiant invalide.')
    if (ROOT / kind / agent_id).exists():
        raise ValueError(f'« {agent_id} » existe déjà.')
    url = ZIP_URL.search(body)
    if not url:
        raise ValueError('Joignez un fichier .zip contenant le dossier .github/ et un README.md.')
    return meta, url.group(0)


def render_yaml(meta):
    q = json.dumps
    lines = [f"id: {meta['id']}", f"name: {q(meta['name'], ensure_ascii=False)}",
             f"description: {q(meta['description'], ensure_ascii=False)}", f"owner: {q(meta['owner'], ensure_ascii=False)}",
             f"version: {meta.get('version', '0.1.0')}", 'visibility: public',
             f"category: {q(meta['category'], ensure_ascii=False)}",
             f"technologies: {q(meta.get('technologies', []), ensure_ascii=False)}",
             f"agent_profile: .github/agents/{meta['id']}.agent.md", 'status: published', 'review_status: pending']
    if meta['kind'] == 'applications':
        lines.append(f"gitlab_project_id: {int(meta.get('gitlab_project_id') or 1)}")
    return '\n'.join(lines) + '\n'


def extract(data, target):
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        members = [m for m in archive.infolist() if not m.is_dir()]
        if len(members) > MAX_FILES:
            raise ValueError('Archive trop volumineuse.')
        for member in members:
            name = Path(member.filename)
            if name.is_absolute() or '..' in name.parts or ':' in member.filename:
                raise ValueError(f'Chemin refusé : {member.filename}')
            if name.name in ('solution.yaml', 'application.yaml'):
                continue
            dest = target / name
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(archive.read(member))


def main(event_path):
    body = json.loads(Path(event_path).read_text(encoding='utf-8'))['issue']['body'] or ''
    meta, url = parse(body)
    request = urllib.request.Request(url, headers={'User-Agent': 'agent-hub'})
    with urllib.request.urlopen(request, timeout=60) as response:
        data = response.read(MAX_ZIP + 1)
    if len(data) > MAX_ZIP:
        raise ValueError('Archive supérieure à 20 Mo.')
    target = ROOT / meta['kind'] / meta['id']
    target.mkdir(parents=True)
    extract(data, target)
    name = 'solution.yaml' if meta['kind'] == 'solutions' else 'application.yaml'
    (target / name).write_text(render_yaml(meta), encoding='utf-8')
    print(f"{meta['kind']}/{meta['id']}")


if __name__ == '__main__':
    try:
        main(sys.argv[1])
    except Exception as error:
        print(f'ERREUR: {error}', file=sys.stderr)
        sys.exit(1)
