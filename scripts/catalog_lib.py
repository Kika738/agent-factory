"""Validation et génération du catalogue, sans accès réseau."""
import argparse
import json
import re
import shutil
import zipfile
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parents[1]


def load_yaml(path):
    data = yaml.safe_load(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError(f'{path}: objet YAML attendu')
    return data


def validate_schema(data, schema):
    """Sous-ensemble JSON Schema employé par les deux schémas de ce projet."""
    if not isinstance(data, dict):
        raise ValueError('Objet attendu')
    for key in schema['required']:
        if key not in data:
            raise ValueError(f'Champ obligatoire manquant : {key}')
    if schema.get('additionalProperties') is False:
        unknown = set(data) - set(schema['properties'])
        if unknown:
            raise ValueError(f'Champs inconnus : {sorted(unknown)}')
    for key, value in data.items():
        rule = schema['properties'][key]
        kind = rule['type']
        valid = {'string': lambda v: isinstance(v, str),
                 'integer': lambda v: type(v) is int,
                 'array': lambda v: isinstance(v, list)}[kind](value)
        if not valid:
            raise ValueError(f'{key}: type attendu {kind}')
        if 'enum' in rule and value not in rule['enum']:
            raise ValueError(f'{key}: valeur interdite')
        if isinstance(value, str):
            if len(value) < rule.get('minLength', 0):
                raise ValueError(f'{key}: valeur vide')
            if 'pattern' in rule and not re.fullmatch(rule['pattern'], value):
                raise ValueError(f'{key}: format invalide')
        if kind == 'integer' and value < rule.get('minimum', value):
            raise ValueError(f'{key}: valeur trop petite')
        if kind == 'array' and any(not isinstance(x, str) or not x.strip() for x in value):
            raise ValueError(f'{key}: liste de textes non vides attendue')


def safe_relative(value):
    p = PurePosixPath(value)
    if not value or p.is_absolute() or '..' in p.parts or '\\' in value:
        raise ValueError(f'Chemin relatif invalide : {value}')
    return p


def files_in(folder):
    for path in sorted(folder.rglob('*')):
        if path.is_symlink():
            raise ValueError(f'Lien symbolique interdit : {path}')
        if path.is_file():
            yield path


def folder_id(folder_name):
    return re.sub(r'[^a-z0-9]+', '-', folder_name.lower()).strip('-')


def read_entries(root=ROOT):
    entries = []
    for kind, filename in [('solutions', 'solution.yaml'), ('applications', 'application.yaml')]:
        base = root / kind
        if base.is_symlink():
            raise ValueError(f'Lien symbolique interdit : {base}')
        schema = json.loads((root / 'schemas' / filename.replace('.yaml', '.schema.json')).read_text())
        for folder in sorted(base.iterdir()):
            if folder.is_symlink():
                raise ValueError(f'Lien symbolique interdit : {folder}')
            if not folder.is_dir():
                continue
            meta_path = folder / filename
            if not meta_path.is_file():
                if not any(path.is_file() or path.is_symlink() for path in folder.rglob('*')):
                    continue
                raise ValueError(f'{folder}: {filename} manquant')
            meta = load_yaml(meta_path)
            status = meta.get('status', 'published')
            if status not in ('draft', 'published'):
                raise ValueError(f'{folder}: status doit être draft ou published')
            if status == 'draft':
                continue
            paths = list(files_in(folder))
            validate_schema(meta, schema)
            if meta['id'] != folder_id(folder.name):
                raise ValueError(f'{folder}: id différent du slug du dossier')
            profile = safe_relative(meta['agent_profile'])
            if not str(profile).startswith('.github/agents/') or not str(profile).endswith('.agent.md'):
                raise ValueError(f'{folder}: profil attendu sous .github/agents/*.agent.md')
            if not (folder / str(profile)).is_file() or not (folder / 'README.md').is_file():
                raise ValueError(f'{folder}: profil ou README manquant')
            for path in paths:
                relative = path.relative_to(folder).as_posix()
                if path.suffix.lower() == '.md':
                    text = path.read_text(encoding='utf-8')
                    for target in re.findall(r'\]\(([^\s)]+)\)', text):
                        if target.startswith(('https://', 'http://', '#', 'mailto:')):
                            continue
                        target = target.split('#')[0]
                        resolved = (path.parent / target).resolve()
                        if not resolved.is_relative_to(folder.resolve()) or not resolved.exists():
                            raise ValueError(f'{path}: référence locale invalide {target}')
                if path.name == 'SKILL.md':
                    parts = path.read_text(encoding='utf-8').split('---', 2)
                    if len(parts) != 3 or parts[0].strip():
                        raise ValueError(f'{path}: frontmatter YAML manquant')
                    skill = yaml.safe_load(parts[1])
                    if not isinstance(skill, dict) or not skill.get('description') or skill.get('name') != path.parent.name:
                        raise ValueError(f'{path}: nom ou description du skill invalide')
            entries.append({**meta, 'kind': kind, 'source_path': f'{kind}/{folder.name}',
                            '_folder': folder, '_files': paths})
    return entries


def selected_entries(root=ROOT, audience='public'):
    if audience not in ('public', 'private'):
        raise ValueError('Audience inconnue')
    return [e for e in read_entries(root) if audience == 'private' or e['visibility'] == 'public']


def public_record(entry):
    return {k: v for k, v in entry.items() if not k.startswith('_')}


def generate(root=ROOT, audience='public'):
    data = [public_record(e) for e in selected_entries(root, audience)]
    target = root / 'catalog' / 'catalog.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps({'items': data}, ensure_ascii=False, indent=2), encoding='utf-8')
    return target


def package(entry, output):
    output.mkdir(parents=True, exist_ok=True)
    filename = f"{entry['kind']}-{entry['id']}-{entry['version']}.zip"
    target = output / filename
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in entry['_files']:
            relative = path.relative_to(entry['_folder']).as_posix()
            archive.write(path, f"{entry['id']}/{relative}")
        workspace = {'folders': [{'path': '.'}], 'settings': {}}
        archive.writestr(f"{entry['id']}/{entry['id']}.code-workspace", json.dumps(workspace, indent=2))
    return filename


def build(root=ROOT, audience='public'):
    config = load_yaml(root / 'site.yaml')
    url = config.get('repository_url', '')
    if url and not re.fullmatch(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', url):
        raise ValueError('repository_url doit être une URL de dépôt GitHub HTTPS, sans token')
    entries = selected_entries(root, audience)
    dist = root / 'dist'
    if dist.exists():
        shutil.rmtree(dist)
    shutil.copytree(root / 'frontend', dist)
    data_dir = dist / 'data'
    data_dir.mkdir()
    records = []
    for entry in entries:
        record = public_record(entry)
        record['download'] = 'downloads/' + package(entry, dist / 'downloads')
        record['readme'] = (entry['_folder'] / 'README.md').read_text(encoding='utf-8')
        record['files'] = []
        for path in entry['_files']:
            relative = path.relative_to(entry['_folder']).as_posix()
            raw = path.read_bytes()
            try:
                content = raw.decode('utf-8') if len(raw) <= 200_000 else None
            except UnicodeDecodeError:
                content = None
            record['files'].append({'path': relative, 'content': content, 'size': len(raw)})
        records.append(record)
    payload = {'title': config.get('title', 'Agent Factory'), 'repository_url': url,
               'audience': audience, 'items': records}
    (data_dir / 'catalog.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    (dist / '.nojekyll').touch()
    return dist


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--audience', choices=['public', 'private'], default='public')
    return parser.parse_args()
