"""Validation et génération du catalogue, sans accès réseau."""
import argparse
import json
import re
import shutil
import time
import zipfile
from datetime import date
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parents[1]
STATUS_LABELS = {'pending': 'En attente de revue', 'validated': 'Validé', 'needs_work': 'À améliorer',
                 'published': 'Publié'}
AGENT_TYPES = ('Développement', 'Tests/QA', 'Architecture', 'Data', 'Sécurité')
AGENT_PLUGIN_SCHEMA = 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json'
GOVERNANCE_FIELDS = ('business_owner', 'technical_owner', 'criticality', 'review_due')


def governance_issues(metadata, today=None):
    """Validate governance metadata and return missing or overdue items."""
    if 'governance' not in metadata:
        return ['gouvernance absente']
    governance = metadata['governance']
    if not isinstance(governance, dict) or set(governance) - set(GOVERNANCE_FIELDS):
        raise ValueError('governance doit être un objet contenant uniquement les champs autorisés')
    issues = []
    for field in GOVERNANCE_FIELDS:
        if field not in governance:
            issues.append(f'{field} manquant')
            continue
        value = governance[field]
        if not isinstance(value, str) or not value.strip() or value != value.strip():
            raise ValueError(f'governance.{field} doit être un texte non vide sans espaces autour')
        if field == 'criticality' and value not in ('low', 'medium', 'high'):
            raise ValueError('governance.criticality doit être low, medium ou high')
        if field == 'review_due':
            try:
                if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', value):
                    raise ValueError
                due = date.fromisoformat(value)
            except ValueError as error:
                raise ValueError('governance.review_due doit être une date valide AAAA-MM-JJ') from error
            if due < (today or date.today()):
                issues.append(f'review_due dépassée ({value})')
    return issues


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


def validate_package_path(path, relative):
    normalized = relative.casefold()
    if not normalized.startswith('.github/'):
        return
    parts = normalized.split('/')
    section = parts[1]
    if section == 'workflows':
        raise ValueError(f'{path}: .github/workflows est interdit dans un package')
    if normalized in ('.github/agents.md', '.github/copilot-instructions.md'):
        return
    if section not in ('agents', 'skills', 'instructions', 'prompts', 'hooks'):
        raise ValueError(f'{path}: contenu .github non pris en charge')
    if section == 'agents' and not normalized.endswith('.agent.md'):
        raise ValueError(f'{path}: un fichier agent doit se terminer par .agent.md')
    if section == 'instructions' and not normalized.endswith('.instructions.md'):
        raise ValueError(f'{path}: une instruction doit se terminer par .instructions.md')
    if section == 'prompts' and not normalized.endswith('.prompt.md'):
        raise ValueError(f'{path}: un prompt doit se terminer par .prompt.md')
    if section == 'skills' and normalized != '.github/skills/.gitkeep' and len(parts) < 4:
        raise ValueError(f'{path}: une ressource de skill doit être sous .github/skills/<nom>/')


def parse_frontmatter(path):
    parts = path.read_text(encoding='utf-8').split('---', 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError(f'{path}: frontmatter YAML manquant')
    metadata = yaml.safe_load(parts[1])
    if not isinstance(metadata, dict):
        raise ValueError(f'{path}: objet YAML attendu dans le frontmatter')
    return metadata


def validate_plugin_files(folder, paths):
    skill_directories = set()
    profiles = {}
    source_files = False
    normalized_paths = [path.relative_to(folder).as_posix().casefold() for path in paths]
    if len(normalized_paths) != len(set(normalized_paths)):
        raise ValueError(f'{folder}: chemins dupliqués sans tenir compte de la casse')
    for path in paths:
        relative = path.relative_to(folder).as_posix()
        normalized = relative.casefold()
        if re.search(r'(^|/)\.github/workflows(?:/|$)', normalized):
            raise ValueError(f'{path}: .github/workflows est interdit dans un plugin')
        if normalized in ('plugin.json', 'agenthub.json', 'readme.md', 'changelog.md',
                          'license', 'license.md', 'license.txt'):
            pass
        elif normalized.startswith('source/'):
            source_files = True
            continue
        elif normalized.startswith('.github/'):
            source_files = True
        elif normalized.startswith('skills/'):
            parts = relative.split('/')
            if len(parts) < 3:
                raise ValueError(f'{path}: une ressource de skill doit être sous skills/<nom>/')
            skill_directory = folder.joinpath(*parts[:2])
            skill_directories.add(skill_directory)
            if path.name.casefold() == 'skill.md':
                metadata = parse_frontmatter(path)
                if (path.parent != skill_directory or not isinstance(metadata.get('description'), str) or
                        not metadata['description'].strip() or
                        metadata.get('name') != path.parent.name):
                    raise ValueError(f'{path}: nom ou description du skill invalide')
        elif normalized.startswith('com.github.copilot/agents/'):
            if len(relative.split('/')) != 3 or not normalized.endswith('.agent.md'):
                raise ValueError(f'{path}: agent attendu sous com.github.copilot/agents/*.agent.md')
            metadata = parse_frontmatter(path)
            if not isinstance(metadata.get('name'), str) or not metadata['name'].strip() or \
                    not isinstance(metadata.get('description'), str) or not metadata['description'].strip():
                raise ValueError(f'{path}: nom ou description de l’agent manquant')
            profiles[relative] = metadata
        else:
            raise ValueError(f'{path}: chemin non pris en charge dans un plugin')
        if path.suffix.lower() == '.md':
            text = path.read_text(encoding='utf-8')
            for target in re.findall(r'\]\(([^\s)]+)\)', text):
                if target.startswith(('https://', 'http://', '#', 'mailto:')):
                    continue
                target = target.split('#')[0]
                resolved = (path.parent / target).resolve()
                if not resolved.is_relative_to(folder.resolve()) or not resolved.exists():
                    raise ValueError(f'{path}: référence locale invalide {target}')
    for skill_directory in skill_directories:
        if not any(path.parent == skill_directory and path.name.casefold() == 'skill.md' for path in paths):
            raise ValueError(f'{skill_directory}: SKILL.md manquant')
    if not profiles and not skill_directories and not source_files:
        raise ValueError(f'{folder}: ajoutez au moins un profil d’agent, un skill ou un fichier source')
    return profiles, bool(profiles or skill_directories)


def read_plugins(root=ROOT):
    base = root / 'plugins'
    if base.is_symlink():
        raise ValueError(f'Lien symbolique interdit : {base}')
    if base.exists() and not base.is_dir():
        raise ValueError(f'{base}: dossier attendu')
    marketplace_plugins = []
    agent_entries = []
    marketplace_name = marketplace_settings(root)['name']
    if not base.is_dir():
        return marketplace_plugins, agent_entries
    for folder in sorted(base.iterdir()):
        if folder.is_symlink():
            raise ValueError(f'Lien symbolique interdit : {folder}')
        if not folder.is_dir():
            continue
        paths = list(files_in(folder))
        plugin_path = folder / 'plugin.json'
        catalog_path = folder / 'agenthub.json'
        if not plugin_path.is_file() or not catalog_path.is_file():
            raise ValueError(f'{folder}: plugin.json et agenthub.json sont obligatoires')
        if not (folder / 'README.md').is_file():
            raise ValueError(f'{folder}: README.md obligatoire')
        plugin = json.loads(plugin_path.read_text(encoding='utf-8'))
        if not isinstance(plugin, dict):
            raise ValueError(f'{plugin_path}: objet JSON attendu')
        allowed_plugin_fields = {'$schema', 'name', 'description', 'version', 'author', 'homepage',
                                 'repository', 'license', 'keywords', 'extensions'}
        if set(plugin) - allowed_plugin_fields:
            raise ValueError(f'{plugin_path}: champs inconnus {sorted(set(plugin) - allowed_plugin_fields)}')
        plugin_name = plugin.get('name')
        if (plugin.get('$schema') != AGENT_PLUGIN_SCHEMA or not isinstance(plugin_name, str) or
                not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]{0,62}[a-z0-9])?', plugin_name) or
                '--' in plugin_name or '..' in plugin_name or plugin_name != folder.name):
            raise ValueError(f'{plugin_path}: schéma ou nom de plugin invalide')
        if not isinstance(plugin.get('description'), str) or not plugin['description'].strip():
            raise ValueError(f'{plugin_path}: description obligatoire')
        version = plugin.get('version')
        if not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version):
            raise ValueError(f'{plugin_path}: version MAJEUR.MINEUR.CORRECTIF attendue')
        author = plugin.get('author')
        if not isinstance(author, dict) or not isinstance(author.get('name'), str) or not author['name'].strip():
            raise ValueError(f'{plugin_path}: author.name obligatoire')
        if set(author) - {'name', 'email', 'url'} or any(not isinstance(value, str) for value in author.values()):
            raise ValueError(f'{plugin_path}: champs author invalides')
        for field in ('homepage', 'repository', 'license'):
            if field in plugin and not isinstance(plugin[field], str):
                raise ValueError(f'{plugin_path}: {field} doit être une chaîne')
        if 'keywords' in plugin and (not isinstance(plugin['keywords'], list) or
                                     any(not isinstance(word, str) for word in plugin['keywords'])):
            raise ValueError(f'{plugin_path}: keywords doit être une liste de chaînes')
        if 'extensions' in plugin and (not isinstance(plugin['extensions'], dict) or
                                       any(not isinstance(value, dict) for value in plugin['extensions'].values())):
            raise ValueError(f'{plugin_path}: extensions doit contenir des objets par namespace')
        catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
        if not isinstance(catalog, dict) or set(catalog) - {'status', 'visibility', 'agents', 'agent_type', 'readme', 'governance'}:
            raise ValueError(f'{catalog_path}: métadonnées de vitrine invalides')
        if catalog.get('status') not in ('draft', 'published'):
            raise ValueError(f'{catalog_path}: status invalide')
        if 'visibility' in catalog and catalog['visibility'] not in ('public', 'private'):
            raise ValueError(f'{catalog_path}: ancienne visibility invalide')
        try:
            governance_issues(catalog)
        except ValueError as error:
            raise ValueError(f'{catalog_path}: {error}') from error
        readme_path = folder / 'README.md'
        if 'readme' in catalog:
            if not isinstance(catalog['readme'], str):
                raise ValueError(f'{catalog_path}: chemin README invalide')
            readme_relative = safe_relative(catalog['readme'])
            if not str(readme_relative).startswith('source/') or not (folder / readme_relative).is_file():
                raise ValueError(f'{catalog_path}: README source introuvable')
            readme_path = folder / readme_relative
            try:
                readme_path.read_text(encoding='utf-8')
            except UnicodeDecodeError as error:
                raise ValueError(f'{catalog_path}: README source doit être en UTF-8') from error
        agent_specs = catalog.get('agents')
        if not isinstance(agent_specs, list):
            raise ValueError(f'{catalog_path}: agents doit être une liste')
        profiles, installable = validate_plugin_files(folder, paths)
        seen_profiles = set()
        plugin_agents = []
        for spec in agent_specs:
            if not isinstance(spec, dict) or set(spec) != {'profile', 'agent_type'}:
                raise ValueError(f'{catalog_path}: chaque agent doit définir profile et agent_type')
            profile = safe_relative(spec['profile'])
            profile_path = str(profile)
            if (not profile_path.startswith('com.github.copilot/agents/') or
                    profile_path not in profiles or profile_path in seen_profiles):
                raise ValueError(f'{catalog_path}: profil d’agent invalide ou dupliqué : {profile_path}')
            if spec['agent_type'] not in AGENT_TYPES:
                raise ValueError(f'{catalog_path}: agent_type invalide pour {profile_path}')
            seen_profiles.add(profile_path)
            frontmatter = profiles[profile_path]
            agent_id = folder_id(f'{plugin_name}-{Path(profile_path).name[:-len(".agent.md")]}')
            plugin_agents.append({
                'id': agent_id,
                'name': frontmatter['name'],
                'description': frontmatter['description'],
                'owner': author['name'],
                'version': version,
                'status': catalog['status'],
                'agent_type': spec['agent_type'],
                'agent_profile': profile_path,
                'agent_name': frontmatter['name'],
                'plugin_id': plugin_name,
                'plugin_installable': installable,
                'plugin_name': plugin_name,
                'plugin_description': plugin['description'],
                'marketplace_name': marketplace_name,
                'technologies': [],
                'kind': 'agents',
                'source_path': f'plugins/{folder.name}',
                '_folder': folder,
                '_files': paths,
            })
        if seen_profiles != set(profiles):
            raise ValueError(f'{catalog_path}: chaque profil d’agent doit être déclaré dans agents')
        if not agent_specs:
            agent_type = catalog.get('agent_type')
            if agent_type not in AGENT_TYPES:
                raise ValueError(f'{catalog_path}: agent_type requis pour un plugin sans profil d’agent')
            plugin_agents.append({
                'id': folder_id(plugin_name),
                'name': plugin_name,
                'description': plugin['description'],
                'owner': author['name'],
                'version': version,
                'status': catalog['status'],
                'agent_type': agent_type,
                'agent_name': plugin_name,
                'plugin_id': plugin_name,
                'plugin_installable': installable,
                'plugin_name': plugin_name,
                'plugin_description': plugin['description'],
                'marketplace_name': marketplace_name,
                'technologies': [],
                'kind': 'agents',
                'source_path': f'plugins/{folder.name}',
                '_folder': folder,
                '_files': paths,
            })
        if catalog['status'] == 'published':
            if installable:
                marketplace_plugins.append({'folder': folder, 'manifest': plugin, 'catalog': catalog})
            for entry in plugin_agents:
                entry['_readme_path'] = readme_path
            agent_entries.extend(plugin_agents)
    agent_ids = [entry['id'] for entry in agent_entries]
    if len(agent_ids) != len(set(agent_ids)):
        raise ValueError('Deux profils de plugins produisent le même identifiant d’agent')
    return marketplace_plugins, agent_entries


def marketplace_settings(root=ROOT):
    config = load_yaml(root / 'site.yaml')
    name = config.get('marketplace_name', folder_id(config.get('title', 'Agent Hub')))
    owner = config.get('marketplace_owner', config.get('title', 'Agent Hub'))
    description = config.get('marketplace_description', 'Plugins Copilot de l’équipe')
    version = config.get('marketplace_version', '1.0.0')
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?', name):
        raise ValueError('marketplace_name doit être un slug kebab-case')
    if not isinstance(owner, str) or not owner.strip():
        raise ValueError('marketplace_owner doit être renseigné')
    if not isinstance(description, str) or not description.strip():
        raise ValueError('marketplace_description doit être renseigné')
    if not isinstance(version, str) or not version.strip():
        raise ValueError('marketplace_version doit être renseigné')
    return {'name': name, 'owner': owner, 'description': description, 'version': version}


def marketplace_document(root=ROOT):
    plugin_records, _ = read_plugins(root)
    settings = marketplace_settings(root)
    plugins = []
    for record in plugin_records:
        manifest = record['manifest']
        plugins.append({
            'name': manifest['name'],
            'description': manifest['description'],
            'version': manifest['version'],
            'source': f"./plugins/{record['folder'].name}",
            'author': manifest['author'],
        })
    return {
        'name': settings['name'],
        'owner': {'name': settings['owner']},
        'metadata': {'description': settings['description'], 'version': settings['version']},
        'plugins': plugins,
    }


def generate_marketplace(root=ROOT):
    marketplace = marketplace_document(root)
    target = root / '.github' / 'plugin' / 'marketplace.json'
    if any(path.is_symlink() for path in (root / '.github', target.parent, target)):
        raise ValueError(f'Lien symbolique interdit dans le chemin du marketplace : {target}')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(marketplace, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return target


def read_entries(root=ROOT):
    entries = []
    for kind, filename in [('solutions', 'solution.yaml'), ('applications', 'application.yaml'),
                           ('agents', 'agent.yaml')]:
        base = root / kind
        if base.is_symlink():
            raise ValueError(f'Lien symbolique interdit : {base}')
        schema = json.loads((root / 'schemas' / filename.replace('.yaml', '.schema.json'))
                            .read_text(encoding='utf-8'))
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
            try:
                paths = validate_entry(folder, meta, schema)
            except ValueError as error:
                if meta.get('review_status') == 'pending':
                    print(f'Soumission ignorée ({folder.name}) : {error}')
                    continue
                raise
            if kind == 'applications':
                meta.setdefault('agent_type', 'À classifier')
            if 'agent_profile' not in meta:
                profiles = [path.relative_to(folder).as_posix() for path in paths
                            if path.relative_to(folder).as_posix().casefold().startswith('.github/agents/')
                            and path.name.casefold().endswith('.agent.md')]
                if profiles:
                    meta['agent_profile'] = profiles[0]
            entries.append({**meta, 'kind': kind, 'source_path': f'{kind}/{folder.name}',
                            '_folder': folder, '_files': paths})
    _, plugin_agents = read_plugins(root)
    entries.extend(plugin_agents)
    return entries


def validate_entry(folder, meta, schema):
    paths = list(files_in(folder))
    validate_schema(meta, schema)
    if 'gitlab_project_id' in schema['properties'] and 'agent_type' in meta and not meta.get('agent_name'):
        raise ValueError(f'{folder}: agent_name est requis pour classer un agent d’application')
    if meta['id'] != folder_id(folder.name):
        raise ValueError(f'{folder}: id différent du slug du dossier')
    if 'agent_profile' in meta:
        profile = safe_relative(meta['agent_profile'])
        profile_path = str(profile).casefold()
        if not profile_path.startswith('.github/agents/') or not profile_path.endswith('.agent.md'):
            raise ValueError(f'{folder}: profil attendu sous .github/agents/*.agent.md')
        if not (folder / str(profile)).is_file():
            raise ValueError(f'{folder}: profil manquant')
    if not (folder / 'README.md').is_file():
        raise ValueError(f'{folder}: README manquant')
    has_supported_content = False
    skill_directories = set()
    for path in paths:
        relative = path.relative_to(folder).as_posix()
        normalized = relative.casefold()
        validate_package_path(path, relative)
        if normalized in ('.github/agents.md', '.github/copilot-instructions.md'):
            has_supported_content = True
        elif normalized.startswith('.github/agents/') and normalized.endswith('.agent.md'):
            has_supported_content = True
        elif normalized.startswith('.github/skills/') and normalized != '.github/skills/.gitkeep':
            parts = relative.split('/')
            skill_directory = folder.joinpath(*parts[:3])
            skill_directories.add(skill_directory)
            if len(parts) >= 4 and path.name.casefold() == 'skill.md' and path.parent == skill_directory:
                has_supported_content = True
        elif normalized.startswith('.github/instructions/') and normalized.endswith('.instructions.md'):
            has_supported_content = True
        elif normalized.startswith('.github/prompts/') and normalized.endswith('.prompt.md'):
            has_supported_content = True
        elif normalized.startswith('.github/hooks/') and len(normalized.split('/')) > 2:
            has_supported_content = True
        if path.suffix.lower() == '.md':
            text = path.read_text(encoding='utf-8')
            for target in re.findall(r'\]\(([^\s)]+)\)', text):
                if target.startswith(('https://', 'http://', '#', 'mailto:')):
                    continue
                target = target.split('#')[0]
                resolved = (path.parent / target).resolve()
                if not resolved.is_relative_to(folder.resolve()) or not resolved.exists():
                    raise ValueError(f'{path}: référence locale invalide {target}')
        if path.name.casefold() == 'skill.md':
            parts = path.read_text(encoding='utf-8').split('---', 2)
            if len(parts) != 3 or parts[0].strip():
                raise ValueError(f'{path}: frontmatter YAML manquant')
            skill = yaml.safe_load(parts[1])
            if not isinstance(skill, dict) or not skill.get('description') or skill.get('name') != path.parent.name:
                raise ValueError(f'{path}: nom ou description du skill invalide')
    for skill_directory in skill_directories:
        if not any(path.parent == skill_directory and path.name.casefold() == 'skill.md' for path in paths):
            raise ValueError(f'{skill_directory}: SKILL.md manquant')
    if not has_supported_content:
        raise ValueError(f'{folder}: ajoutez au moins un agent, skill, instruction, prompt ou hook dans .github')
    return paths


def read_reviews(root=ROOT, experts=()):
    """Avis déposés par le site sous reviews/<id>/*.json ; seuls les experts déclarés rendent un verdict."""
    result = {}
    base = root / 'reviews'
    if not base.is_dir():
        return result
    for path in sorted(base.glob('*/*.json')):
        try:
            raw = json.loads(path.read_text(encoding='utf-8'))
            rating = raw.get('rating')
            if rating is not None and (type(rating) is not int or not 1 <= rating <= 5):
                rating = None
            login = str(raw.get('author', '')).strip()[:60] or 'Anonyme'
            expert = login in experts
            verdict = raw.get('verdict') if expert and raw.get('verdict') in ('validated', 'needs_work') else None
            result.setdefault(path.parent.name, []).append({
                'author': login, 'expert': expert, 'rating': rating, 'verdict': verdict,
                'comment': str(raw.get('comment', ''))[:2000], 'date': str(raw.get('date', ''))[:30]})
        except (ValueError, AttributeError):
            continue
    return result


def selected_entries(root=ROOT):
    return [e for e in read_entries(root)
            if (e['kind'] == 'solutions' or e.get('plugin_id') or
                (e['kind'] == 'applications' and e.get('agent_name') and e.get('agent_type') in AGENT_TYPES))]


def public_record(entry):
    return {k: v for k, v in entry.items() if not k.startswith('_') and k != 'visibility'}


def generate(root=ROOT):
    data = [public_record(e) for e in selected_entries(root)]
    target = root / 'catalog' / 'catalog.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps({'items': data}, ensure_ascii=False, indent=2), encoding='utf-8')
    generate_marketplace(root)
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


def build(root=ROOT):
    config = load_yaml(root / 'site.yaml')
    url = config.get('repository_url', '')
    if url and not re.fullmatch(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', url):
        raise ValueError('repository_url doit être une URL de dépôt GitHub HTTPS, sans token')
    generate_marketplace(root)
    entries = selected_entries(root)
    marketplace_name = marketplace_settings(root)['name']
    plugin_records, _ = read_plugins(root)
    visible_plugins = [record['manifest']['name'] for record in plugin_records]
    dist = root / 'dist'
    if dist.exists():
        shutil.rmtree(dist)
    shutil.copytree(root / 'frontend', dist)
    data_dir = dist / 'data'
    data_dir.mkdir()
    experts = [str(e) for e in config.get('experts') or []]
    reviews = read_reviews(root, experts)
    records = []
    for entry in entries:
        record = public_record(entry)
        entry_reviews = reviews.get(entry['id'], [])
        verdicts = [r['verdict'] for r in entry_reviews if r['verdict']]
        record['review_status'] = verdicts[-1] if verdicts else entry.get('review_status', 'published')
        record['reviews'] = entry_reviews
        record['download'] = 'downloads/' + package(entry, dist / 'downloads')
        record['readme'] = entry.get('_readme_path', entry['_folder'] / 'README.md').read_text(encoding='utf-8')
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
    payload = {'title': config.get('title', 'Agent Hub'), 'repository_url': url,
               'branch': config.get('branch', 'main'), 'experts': experts,
               'status_labels': STATUS_LABELS,
               'marketplace_name': marketplace_name, 'marketplace_plugins': visible_plugins,
               'marketplace': marketplace_document(root),
               'items': records}
    (data_dir / 'catalog.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    (dist / '.nojekyll').touch()
    stamp = str(int(time.time()))
    index = dist / 'index.html'
    index.write_text(re.sub(r'((?:src|href)="(?:js|css)/[^"?]+\.(?:js|css))"', rf'\1?v={stamp}"',
                            index.read_text(encoding='utf-8')), encoding='utf-8')
    return dist


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    return parser.parse_args()
