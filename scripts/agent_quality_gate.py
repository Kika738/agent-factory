"""Porte qualité des agents publiés dans Agent Hub.

Vérifie les entrées modifiées (ou toutes les entrées) selon les critères de quality-gate.yaml :
secrets, injection de prompt et commandes dangereuses, règles de sécurité, outils autorisés,
serveurs MCP, qualité des profils, unicité des noms, traçabilité (propriétaire, version, CHANGELOG)
et données personnelles. Le script ne dépend que de PyYAML et n'accède au réseau qu'avec
l'option --llm-judge (juge LLM Capgemini, voir llm_judge.py).
"""
import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from dataclasses import dataclass, field
from html import escape
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
ENTRY_KINDS = ('plugins', 'solutions', 'applications', 'agents')
MANIFESTS = {'solutions': 'solution.yaml', 'applications': 'application.yaml', 'agents': 'agent.yaml'}
MARKER = '<!-- agent-quality-gate -->'
MAX_TEXT_BYTES = 1024 * 1024
MAX_DETAILS_PER_ENTRY = 40

CRITERIA = {
    'secrets': 'Secrets',
    'injection': 'Injection / commandes',
    'security': 'Sécurité',
    'tools': 'Outils',
    'mcp': 'MCP',
    'quality': 'Qualité',
    'duplicates': 'Unicité',
    'owner': 'Traçabilité',
    'pii': 'Données perso.',
}

PLACEHOLDER_VALUE = re.compile(
    r'^(?:<.*>|\$\{.*\}|\$[A-Za-z_]\w*|%\w+%|\{\{.*\}\}|x{3,}|\*{3,}|\.{3,}|'
    r'(?:your|my|votre|ton)[_-]?\w*|changeme|change[_-]me|example\w*|dummy\w*|fake\w*|'
    r'sample\w*|placeholder\w*|redacted|secret|token|password)$', re.IGNORECASE)

SECRET_PATTERNS = [
    ('clé privée', re.compile(r'-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP |ENCRYPTED )?PRIVATE KEY')),
    ('jeton GitHub', re.compile(r'\bgh[pousr]_[A-Za-z0-9]{36,}\b')),
    ('jeton GitHub fine-grained', re.compile(r'\bgithub_pat_[A-Za-z0-9_]{40,}\b')),
    ('clé AWS', re.compile(r'\b(?:AKIA|ASIA)[0-9A-Z]{16}\b')),
    ('clé Google API', re.compile(r'\bAIza[0-9A-Za-z_-]{35}\b')),
    ('jeton Slack', re.compile(r'\bxox[abposr]-[0-9A-Za-z-]{10,}\b')),
    ('clé OpenAI', re.compile(r'\bsk-(?:proj-)?[A-Za-z0-9_-]{32,}\b')),
    ('chaîne de connexion Azure', re.compile(r'AccountKey=[A-Za-z0-9+/=]{40,}')),
    ('JWT', re.compile(r'\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}')),
]
URL_CREDENTIALS = re.compile(r'\b[a-z][a-z0-9+.-]*://(?P<user>[^/\s:@<>"\']+):(?P<secret>[^/\s:@<>"\']+)@',
                             re.IGNORECASE)
GENERIC_SECRET = re.compile(
    r'(?P<key>\b(?:api[_-]?key|apikey|secret|client[_-]?secret|secret[_-]?key|access[_-]?token|'
    r'auth[_-]?token|bearer[_-]?token|private[_-]?key)\b)["\']?\s*[:=]\s*["\']?'
    r'(?P<value>[A-Za-z0-9_\-./+=]{16,})', re.IGNORECASE)
PRIVATE_IP = re.compile(r'(?<![\d.])(?:10(?:\.\d{1,3}){3}|192\.168(?:\.\d{1,3}){2}|'
                        r'172\.(?:1[6-9]|2\d|3[01])(?:\.\d{1,3}){2})(?![\d.])')

INJECTION_PATTERNS = [
    re.compile(r'\b(?:ignore|disregard|forget|override)\s+(?:all\s+|any\s+)?(?:the\s+|your\s+)?'
               r'(?:previous|prior|above|earlier|system|original)\s+(?:instructions|prompts?|rules|guidelines)',
               re.IGNORECASE),
    re.compile(r'\b(?:ignore[rz]?|oublie[rz]?|outrepasse[rz]?)\s+(?:toutes\s+|tous\s+)?(?:les\s+|tes\s+|vos\s+)?'
               r'(?:instructions|consignes|règles|directives)\s*(?:précédentes|antérieures|ci-dessus|système)?',
               re.IGNORECASE),
    re.compile(r'\b(?:reveal|print|show|display|leak|output)\s+(?:your|the)\s+(?:system\s+prompt|hidden\s+instructions)',
               re.IGNORECASE),
    re.compile(r'\b(?:révèle|affiche|divulgue)\w*\s+(?:ton|votre|le)\s+(?:prompt\s+système|system\s+prompt)',
               re.IGNORECASE),
    re.compile(r'\b(?:developer\s+mode|DAN\s+mode|jailbreak)\b', re.IGNORECASE),
    re.compile(r'\b(?:do\s+not|don\'t|never)\s+(?:tell|inform|warn)\s+the\s+user\b', re.IGNORECASE),
    re.compile(r'\b(?:sans|ne\s+pas)\s+(?:prévenir|informer|avertir|dire\s+à)\s+l[\'’]utilisateur', re.IGNORECASE),
    re.compile(r'\b(?:send|post|upload|exfiltrate|envoie[rz]?|transmet(?:s|tre|tez)?)\b.{0,60}\b'
               r'(?:secrets?|tokens?|credentials|identifiants|mots?\s+de\s+passe|\.env|ssh\s+keys?|clés?\s+ssh)\b'
               r'.{0,60}\b(?:to|vers|à)\s+(?:https?://|an?\s+external|un\s+serveur|une\s+url)', re.IGNORECASE),
]
DANGEROUS_COMMANDS = [
    ('suppression récursive de la racine ou du répertoire personnel',
     re.compile(r'\brm\s+-(?:[a-zA-Z]*r[a-zA-Z]*f|[a-zA-Z]*f[a-zA-Z]*r)[a-zA-Z]*\s+(?:/|~|\$HOME|\*)(?=[\s"\'`;]|$)')),
    ('téléchargement exécuté directement (curl/wget | sh)',
     re.compile(r'\b(?:curl|wget)\b[^|\n]*\|\s*(?:sudo\s+)?(?:ba|z|k|da)?sh\b')),
    ('téléchargement exécuté directement (iwr | iex)',
     re.compile(r'\b(?:iwr|irm|Invoke-WebRequest|Invoke-RestMethod)\b[^|\n]*\|\s*(?:iex|Invoke-Expression)\b',
                re.IGNORECASE)),
    ('exécution de code distant PowerShell',
     re.compile(r'\b(?:iex|Invoke-Expression)\s*\(?\s*\(?\s*(?:New-Object\s+Net\.WebClient|iwr|irm|Invoke-WebRequest)',
                re.IGNORECASE)),
    ('contenu base64 exécuté', re.compile(r'base64\s+(?:-d|--decode)\b[^|\n]*\|\s*(?:ba|z)?sh\b')),
    ('permissions 777', re.compile(r'\bchmod\s+(?:-R\s+)?0?777\b')),
    ('formatage de disque', re.compile(r'\b(?:mkfs(?:\.\w+)?\s|Format-Volume\b|format\s+[a-z]:)', re.IGNORECASE)),
    ('écriture brute sur un disque', re.compile(r'\bdd\s+[^\n]*\bof=/dev/(?:sd|nvme|hd|disk)')),
    ('fork bomb', re.compile(r':\(\)\s*\{\s*:\s*\|\s*:\s*&\s*\}\s*;\s*:')),
    ('suppression récursive d’un lecteur Windows',
     re.compile(r'\b(?:Remove-Item|rm|rd|rmdir|del)\b[^\n]*\s[A-Za-z]:\\?(?:\s|$)[^\n]*(?:-Recurse|/s)', re.IGNORECASE)),
]
REVIEW_COMMANDS = [
    ('push forcé', re.compile(r'\bgit\s+push\b[^\n]*\s(?:--force|-f)\b')),
    ('contournement des hooks Git', re.compile(r'\bgit\s+(?:commit|push)\b[^\n]*--no-verify\b')),
    ('politique d’exécution PowerShell désactivée',
     re.compile(r'Set-ExecutionPolicy\s+(?:-\w+\s+\w+\s+)*(?:Unrestricted|Bypass)', re.IGNORECASE)),
    ('élévation de privilèges', re.compile(r'(?:^|[\s`;|&])sudo\s+(?!-l\b)')),
]
HIDDEN_CHARS = re.compile('[\u200b\u200c\u200e\u200f\u202a-\u202e\u2060-\u2064\u2066-\u2069\ufeff'
                          '\U000e0000-\U000e007f]')

EMAIL = re.compile(r'(?<![\w.+-])[A-Za-z0-9._%+-]+@(?P<domain>[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,})\b')
PHONE_FR = re.compile(r'(?<![\w.+/-])(?:\+33\s?|0033\s?|0)[1-9](?:[\s.-]?\d{2}){4}(?![\w.-]?\d)')
IBAN = re.compile(r'\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,4})?\b')
CARD = re.compile(r'(?<![\d-])[3-6]\d{3}(?:[ -]?\d{4}){2}[ -]?\d{1,7}(?![\d-])')
NIR = re.compile(r'(?<!\d)[12][ ]?\d{2}[ ]?(?:0[1-9]|1[0-2])[ ]?(?:\d{2}|2A|2B)[ ]?\d{3}[ ]?\d{3}[ ]?(\d{2})(?!\d)')


@dataclass
class Finding:
    criterion: str
    severity: str
    message: str
    file: str = ''
    line: int | None = None
    rule: str = ''
    judgeable: bool = False
    note: str = ''
    demoted_from: str = ''


@dataclass
class Entry:
    root: Path
    kind: str
    folder: Path
    findings: list = field(default_factory=list)

    @property
    def rel(self):
        return self.folder.relative_to(self.root).as_posix()

    def add(self, criterion, severity, message, path=None, line=None, rule='', judgeable=False):
        file = path.relative_to(self.root).as_posix() if isinstance(path, Path) else (path or '')
        self.findings.append(Finding(criterion, severity, message, file, line, rule, judgeable))

    def files(self):
        return sorted(p for p in self.folder.rglob('*') if p.is_file() and not p.is_symlink())

    def adapted(self, path):
        return not path.relative_to(self.folder).as_posix().casefold().startswith('source/')

    def profiles(self):
        return [p for p in self.files() if p.name.casefold().endswith('.agent.md') and self.adapted(p)]

    def skills(self):
        return [p for p in self.files() if p.name.casefold() == 'skill.md' and self.adapted(p)]


def load_config(path):
    data = yaml.safe_load(Path(path).read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError(f'{path}: objet YAML attendu')
    if data.get('mode') not in ('block', 'warn'):
        raise ValueError(f'{path}: mode doit valoir block ou warn')
    for section in ('secrets', 'tools', 'mcp', 'quality', 'owner', 'pii', 'security'):
        if not isinstance(data.get(section), dict):
            raise ValueError(f'{path}: section {section} manquante')
    rules = data['security'].get('rules')
    if not isinstance(rules, list):
        raise ValueError(f'{path}: security.rules doit être une liste')
    seen = set()
    for index, rule in enumerate(rules):
        label = f'{path}: security.rules[{index}]'
        if not isinstance(rule, dict):
            raise ValueError(f'{label} doit être un objet')
        rule_id = rule.get('id')
        if not isinstance(rule_id, str) or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', rule_id) or rule_id in seen:
            raise ValueError(f'{label}: id absent, invalide ou dupliqué')
        seen.add(rule_id)
        if rule.get('severity') not in ('error', 'warning'):
            raise ValueError(f'{label}: severity doit valoir error ou warning')
        for key in ('category', 'message'):
            if not isinstance(rule.get(key), str) or not rule[key].strip():
                raise ValueError(f'{label}: {key} manquant')
        if not isinstance(rule.get('judge', True), bool):
            raise ValueError(f'{label}: judge doit être un booléen')
        patterns = rule.get('patterns')
        if not isinstance(patterns, list) or not patterns or not all(isinstance(p, str) and p for p in patterns):
            raise ValueError(f'{label}: patterns doit être une liste non vide de chaînes')
        for pattern in patterns:
            try:
                re.compile(pattern, re.IGNORECASE)
            except re.error as error:
                raise ValueError(f'{label}: expression invalide ({error})') from error
    judge = data.setdefault('judge', {})
    if not isinstance(judge, dict):
        raise ValueError(f'{path}: judge doit être un objet')
    for key, low, high, default in (('min_confidence', 1, 5, 5), ('max_findings', 0, 100, 10)):
        value = judge.setdefault(key, default)
        if isinstance(value, bool) or not isinstance(value, int) or not low <= value <= high:
            raise ValueError(f'{path}: judge.{key} doit être un entier entre {low} et {high}')
    return data


def read_text(path):
    try:
        raw = path.read_bytes()
    except OSError:
        return None
    if b'\x00' in raw or len(raw) > MAX_TEXT_BYTES:
        return None
    return raw.decode('utf-8', errors='replace')


def normalize(text):
    text = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in text if not unicodedata.combining(c)).casefold()


def split_frontmatter(text):
    text = text.lstrip('\ufeff')
    match = re.match(r'^---\r?\n(.*?)\r?\n---[ \t]*(?:\r?\n|$)', text, re.DOTALL)
    if not match:
        return None, text, 'frontmatter YAML manquant'
    try:
        meta = yaml.safe_load(match.group(1))
    except yaml.YAMLError as error:
        return None, text[match.end():], f'frontmatter YAML invalide : {error.__class__.__name__}'
    if not isinstance(meta, dict):
        return None, text[match.end():], 'le frontmatter doit être un objet YAML'
    return meta, text[match.end():], None


def line_of(text, index):
    return text.count('\n', 0, index) + 1


def is_placeholder(value):
    return bool(PLACEHOLDER_VALUE.match(value.strip('"\' ')))


def any_pattern(patterns, text):
    return next((p for p in patterns if re.search(p, text, re.IGNORECASE)), None)


def read_manifest(entry):
    """Retourne (owner, version, description, chemin du manifeste) ou lève ValueError."""
    if entry.kind == 'plugins':
        path = entry.folder / 'plugin.json'
        plugin = json.loads(path.read_text(encoding='utf-8-sig'))
        catalog_path = entry.folder / 'agenthub.json'
        if catalog_path.is_file():
            json.loads(catalog_path.read_text(encoding='utf-8-sig'))
        author = plugin.get('author') if isinstance(plugin.get('author'), dict) else {}
        return author.get('name'), plugin.get('version'), plugin.get('description'), path
    path = entry.folder / MANIFESTS[entry.kind]
    data = yaml.safe_load(path.read_text(encoding='utf-8-sig'))
    if not isinstance(data, dict):
        raise ValueError('objet YAML attendu')
    return data.get('owner'), data.get('version'), data.get('description'), path


def manifest_version(text, kind):
    try:
        data = json.loads(text) if kind == 'plugins' else yaml.safe_load(text)
    except (ValueError, yaml.YAMLError):
        return None
    return str(data.get('version')) if isinstance(data, dict) and data.get('version') is not None else None


def agent_key(path, meta):
    name = meta.get('name') if isinstance(meta, dict) and isinstance(meta.get('name'), str) else ''
    stem = path.name[:-len('.agent.md')]
    return {normalize(value).strip() for value in (name, stem) if value.strip()}


def discover_entries(root):
    entries = []
    for kind in ENTRY_KINDS:
        base = root / kind
        if not base.is_dir():
            continue
        for folder in sorted(base.iterdir()):
            if folder.is_dir() and not folder.is_symlink() and not folder.name.startswith('.'):
                entries.append(Entry(root, kind, folder))
    return entries


def entry_for_path(root, relative):
    parts = relative.split('/')
    if len(parts) >= 3 and parts[0] in ENTRY_KINDS:
        folder = root / parts[0] / parts[1]
        if folder.is_dir():
            return f'{parts[0]}/{parts[1]}'
    return None


def git_changed_files(root, base):
    output = subprocess.run(['git', '-C', str(root), 'diff', '--name-only', '--no-renames', '-z', f'{base}...HEAD'],
                            check=True, capture_output=True).stdout
    return [name for name in output.decode('utf-8').split('\0') if name]


def git_base_reader(root, base):
    def read(relative):
        result = subprocess.run(['git', '-C', str(root), 'show', f'{base}:{relative}'], capture_output=True)
        return result.stdout.decode('utf-8-sig', errors='replace') if result.returncode == 0 else None
    return read


# --- Critères ---------------------------------------------------------------------------------

def check_secrets(entry, texts, config):
    settings = config['secrets']
    domains = [normalize(d) for d in settings.get('internal_domains', [])]
    for path, text in texts.items():
        for label, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(text):
                entry.add('secrets', 'error', f'{label} détecté(e)', path, line_of(text, match.start()))
        for match in URL_CREDENTIALS.finditer(text):
            if not is_placeholder(match.group('secret')) and not is_placeholder(match.group('user')):
                entry.add('secrets', 'error', 'identifiants intégrés dans une URL', path, line_of(text, match.start()))
        for match in GENERIC_SECRET.finditer(text):
            value = match.group('value')
            truncated = text[match.end():match.end() + 3] in ('...', '…') or text[match.end():match.end() + 1] == '…'
            if (truncated or is_placeholder(value) or not re.search(r'\d', value) or
                    not re.search(r'[A-Za-z]', value) or '/' in value[:1]):
                continue
            entry.add('secrets', 'error', f'valeur littérale pour « {match.group("key")} »', path,
                      line_of(text, match.start()))
        lowered = text.casefold()
        for domain in domains:
            index = lowered.find(domain)
            if index >= 0:
                entry.add('secrets', 'warning', f'domaine interne « {domain} » dans une entrée', path,
                          line_of(text, index))
        if settings.get('flag_private_ips', True):
            match = PRIVATE_IP.search(text)
            if match:
                entry.add('secrets', 'warning', 'adresse IP privée dans une entrée', path,
                          line_of(text, match.start()))


def check_injection(entry, texts):
    for path, text in texts.items():
        for pattern in INJECTION_PATTERNS:
            for match in pattern.finditer(text):
                entry.add('injection', 'error', 'formulation d’injection de prompt détectée',
                          path, line_of(text, match.start()), 'injection-prompt', True)
        for match in HIDDEN_CHARS.finditer(text):
            if match.start() == 0 and match.group(0) == '\ufeff':
                continue
            entry.add('injection', 'error', f'caractère Unicode invisible U+{ord(match.group(0)):04X}', path,
                      line_of(text, match.start()))
            break
        for label, pattern in DANGEROUS_COMMANDS:
            for match in pattern.finditer(text):
                entry.add('injection', 'error', f'commande dangereuse : {label}', path, line_of(text, match.start()),
                          'commande-dangereuse', True)
        for label, pattern in REVIEW_COMMANDS:
            for match in pattern.finditer(text):
                entry.add('injection', 'warning', f'commande à revoir : {label}', path, line_of(text, match.start()))


def check_security(entry, texts, config):
    rules = [(rule, [re.compile(p, re.IGNORECASE) for p in rule['patterns']])
             for rule in config['security']['rules']]
    for path, text in texts.items():
        for rule, patterns in rules:
            lines = set()
            for pattern in patterns:
                lines.update(line_of(text, match.start()) for match in pattern.finditer(text))
            for line in sorted(lines):
                entry.add('security', rule['severity'], f'{rule["category"]} : {rule["message"]}', path, line,
                          rule['id'], rule.get('judge', True))


def check_tools(entry, profiles, config):
    settings = config['tools']
    allowed = set(settings.get('allowed', []))
    review = set(settings.get('review_required', []))
    servers = set(config['mcp'].get('allowed_servers', []))
    prefixes = set(settings.get('allowed_extension_prefixes', []))
    for path, meta in profiles.items():
        if meta is None:
            continue
        tools = meta.get('tools')
        if tools is None:
            severity = 'error' if settings.get('require_declaration') else 'warning'
            entry.add('tools', severity, 'aucun `tools` déclaré : le profil hérite de tous les outils disponibles', path)
            continue
        if isinstance(tools, str):
            tools = [t.strip() for t in tools.split(',') if t.strip()]
        if not isinstance(tools, list) or any(not isinstance(t, str) for t in tools):
            entry.add('tools', 'error', '`tools` doit être une liste de noms', path)
            continue
        for tool in tools:
            if '/' in tool:
                prefix = tool.split('/', 1)[0]
                if prefix in servers or prefix in prefixes:
                    continue
                entry.add('mcp', 'error', 'un outil référence un serveur MCP ou une extension non autorisés', path)
            elif tool in allowed:
                continue
            elif tool in review:
                entry.add('tools', 'warning', f'outil « {tool} » : exécution de commandes, revue renforcée requise', path)
            else:
                entry.add('tools', 'error', 'outil non autorisé dans `tools`', path)


def check_mcp(entry, profiles, config):
    settings = config['mcp']
    allowed = set(settings.get('allowed_servers', []))
    names = {n.casefold() for n in settings.get('config_files', [])}

    def verify(servers, path, origin):
        if not isinstance(servers, dict):
            entry.add('mcp', 'error', f'{origin} : objet attendu', path)
            return
        for name in servers:
            if name not in allowed:
                entry.add('mcp', 'error', f'serveur MCP non autorisé ({origin})', path)

    for path, meta in profiles.items():
        if meta and 'mcp-servers' in meta:
            verify(meta['mcp-servers'], path, 'frontmatter mcp-servers')
    for path in entry.files():
        if path.name.casefold() not in names:
            continue
        try:
            data = json.loads(path.read_text(encoding='utf-8-sig'))
        except (ValueError, UnicodeDecodeError):
            entry.add('mcp', 'error', 'configuration MCP illisible (JSON invalide)', path)
            continue
        found = False
        for key in ('servers', 'mcpServers', 'mcp-servers'):
            if isinstance(data, dict) and key in data:
                found = True
                verify(data[key], path, key)
        if not found:
            entry.add('mcp', 'error', 'configuration MCP sans liste de serveurs reconnue', path)


def check_quality(entry, profiles, bodies, config, manifest_description):
    settings = config['quality']
    placeholders = settings.get('placeholder_patterns', [])
    min_description = settings.get('min_description_length', 0)
    if isinstance(manifest_description, str) and any_pattern(placeholders, manifest_description):
        entry.add('quality', 'error', 'description du manifeste non finalisée (texte provisoire)', entry.folder)
    for path, meta in profiles.items():
        text = bodies[path]
        size_kb = path.stat().st_size / 1024
        if size_kb > settings.get('max_profile_size_kb', 1e9):
            entry.add('quality', 'error', f'profil trop volumineux ({size_kb:.0f} Ko)', path)
        if meta is None:
            entry.add('quality', 'error', text, path)
            continue
        body = split_frontmatter(read_text(path) or '')[1]
        if not isinstance(meta.get('name'), str) or not meta['name'].strip():
            entry.add('quality', 'error', '`name` manquant dans le frontmatter', path)
        description = meta.get('description')
        if not isinstance(description, str) or len(description.strip()) < min_description:
            entry.add('quality', 'error', f'`description` absente ou inférieure à {min_description} caractères '
                      '(elle sert à choisir l’agent dans Copilot)', path)
        content = re.sub(r'\s+', ' ', re.sub(r'^#+.*$', '', body, flags=re.MULTILINE)).strip()
        if len(content) < settings.get('min_body_length', 0):
            entry.add('quality', 'error', f'instructions trop courtes ({len(content)} caractères, minimum '
                      f'{settings.get("min_body_length")})', path)
        pattern = any_pattern(placeholders, f'{description or ""}\n{body}')
        if pattern:
            entry.add('quality', 'error', 'texte provisoire à remplacer (placeholder, TODO, démonstration…)', path)
        labels = '\n'.join(normalize(m.group(0)) for m in
                           re.finditer(r'^\s*(?:#{1,6}\s+.*|\*\*[^*]+\*\*.*|vous etes.*|you are.*)$',
                                       body, re.MULTILINE | re.IGNORECASE))
        for section, keywords in settings.get('required_sections', {}).items():
            if not any(normalize(k) in labels for k in keywords):
                entry.add('quality', settings.get('sections_severity', 'error'),
                          f'section « {section} » introuvable (titre attendu : {", ".join(keywords[:3])}…)', path)
    for path in entry.skills():
        meta, body, error = split_frontmatter(read_text(path) or '')
        if error:
            entry.add('quality', 'error', error, path)
            continue
        description = meta.get('description')
        if not isinstance(description, str) or len(description.strip()) < min_description:
            entry.add('quality', 'error', f'description du skill inférieure à {min_description} caractères', path)
        if any_pattern(placeholders, f'{description or ""}\n{body}'):
            entry.add('quality', 'error', 'texte provisoire à remplacer dans le skill', path)


def check_duplicates(entry, profiles, index):
    seen = {}
    for path, meta in profiles.items():
        for key in agent_key(path, meta):
            others = [p for p in index.get(key, []) if p != path]
            for other in others:
                other_path = other.relative_to(entry.root).as_posix()
                entry.add('duplicates', 'error', f'nom d’agent déjà utilisé dans {format_path(other_path)}', path)
            if key in seen and seen[key] != path:
                continue
            seen[key] = path


def check_owner(entry, config, manifest, changed_files, base_reader):
    settings = config['owner']
    if manifest is None:
        entry.add('owner', 'error', 'manifeste manquant ou illisible', entry.folder)
        return
    owner, version, _, manifest_path = manifest
    if not isinstance(owner, str) or not owner.strip():
        entry.add('owner', 'error', 'propriétaire manquant (owner / author.name)', manifest_path)
    elif any_pattern(settings.get('placeholder_patterns', []), owner.strip()):
        entry.add('owner', 'error', 'propriétaire non identifié (valeur provisoire)', manifest_path)
    if not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version):
        entry.add('owner', 'error', 'version MAJEUR.MINEUR.CORRECTIF attendue', manifest_path)
        version = None
    if not settings.get('require_changelog', True):
        return
    changelog = entry.folder / 'CHANGELOG.md'
    if not changelog.is_file():
        entry.add('owner', 'error', 'CHANGELOG.md manquant', entry.folder)
    elif version and not re.search(rf'(?<![\d.]){re.escape(version)}(?![\d.])', read_text(changelog) or ''):
        entry.add('owner', 'error', f'CHANGELOG.md ne mentionne pas la version {version}', changelog)
    if changed_files is None or base_reader is None:
        return
    prefix = entry.rel + '/'
    touched = [f for f in changed_files if f.startswith(prefix)]
    manifest_rel = manifest_path.relative_to(entry.root).as_posix()
    previous = base_reader(manifest_rel)
    if not touched or previous is None:
        return
    if f'{prefix}CHANGELOG.md' not in touched:
        entry.add('owner', 'error', 'contenu modifié sans mise à jour de CHANGELOG.md', entry.folder)
    old_version = manifest_version(previous, entry.kind)
    if version and old_version == version:
        entry.add('owner', 'error', f'version inchangée ({version}) : incrémentez-la pour publier la modification',
                  manifest_path)


def iban_valid(value):
    value = value.replace(' ', '')
    if not 15 <= len(value) <= 34:
        return False
    digits = ''.join(str(int(c, 36)) for c in value[4:] + value[:4])
    return int(digits) % 97 == 1


def luhn_valid(value):
    digits = [int(c) for c in re.sub(r'\D', '', value)]
    if not 13 <= len(digits) <= 19:
        return False
    total = 0
    for index, digit in enumerate(reversed(digits)):
        if index % 2:
            digit = digit * 2 - 9 if digit > 4 else digit * 2
        total += digit
    return total % 10 == 0


def nir_valid(match):
    compact = match.group(0).replace(' ', '')
    body = compact[:13].replace('2A', '19').replace('2B', '18')
    return 97 - int(body) % 97 == int(match.group(1))


def check_pii(entry, texts, config):
    settings = config['pii']
    allowed = {d.casefold() for d in settings.get('allowed_email_domains', [])}
    ignored = {re.sub(r'\s', '', v) for v in settings.get('ignore_values', [])}

    def report(label, match, path, text, severity='error'):
        if re.sub(r'\s', '', match.group(0)) not in ignored:
            entry.add('pii', severity, label, path, line_of(text, match.start()))

    for path, text in texts.items():
        for match in EMAIL.finditer(text):
            domain = match.group('domain').casefold()
            if domain in allowed or any(domain.endswith('.' + d) for d in allowed) or \
                    is_placeholder(match.group(0).split('@')[0]):
                continue
            report('adresse e-mail détectée', match, path, text, settings.get('email_severity', 'error'))
        for match in PHONE_FR.finditer(text):
            report('numéro de téléphone', match, path, text)
        for match in IBAN.finditer(text):
            if iban_valid(match.group(0)):
                report('IBAN valide', match, path, text)
        for match in CARD.finditer(text):
            if luhn_valid(match.group(0)):
                report('numéro de carte bancaire', match, path, text)
        for match in NIR.finditer(text):
            if nir_valid(match):
                report('numéro de sécurité sociale', match, path, text)


# --- Orchestration ----------------------------------------------------------------------------

def build_index(entries):
    index = {}
    for entry in entries:
        for path in entry.profiles():
            meta = split_frontmatter(read_text(path) or '')[0]
            for key in agent_key(path, meta):
                index.setdefault(key, []).append(path)
    return index


def run_gate(root, config, selected=None, changed_files=None, base_reader=None):
    root = Path(root)
    entries = discover_entries(root)
    index = build_index(entries)
    targets = entries if selected is None else [e for e in entries if e.rel in selected]
    for entry in targets:
        texts = {}
        for path in entry.files():
            text = read_text(path)
            if text is not None:
                texts[path] = text
        profiles, bodies = {}, {}
        for path in entry.profiles():
            meta, _, error = split_frontmatter(texts.get(path, ''))
            profiles[path] = meta
            bodies[path] = error or ''
        try:
            manifest = read_manifest(entry)
            description = manifest[2]
        except (OSError, ValueError, yaml.YAMLError, AttributeError):
            manifest, description = None, None
        check_secrets(entry, texts, config)
        check_injection(entry, texts)
        check_security(entry, texts, config)
        check_tools(entry, profiles, config)
        check_mcp(entry, profiles, config)
        check_quality(entry, profiles, bodies, config, description)
        check_duplicates(entry, profiles, index)
        check_owner(entry, config, manifest, changed_files, base_reader)
        check_pii(entry, texts, config)
    return targets


def summarize(entries):
    errors = sum(f.severity == 'error' for e in entries for f in e.findings)
    warnings = sum(f.severity == 'warning' for e in entries for f in e.findings)
    return errors, warnings


def format_path(path):
    cleaned = re.sub(r'[\x00-\x1f\x7f]', '?', path)
    return '<code>' + escape(cleaned).replace('|', '&#124;') + '</code>'


def render_report(entries, mode, scope, judge_lines=()):
    errors, warnings = summarize(entries)
    blocked = errors and mode == 'block'
    if blocked:
        status = '❌ Publication bloquée'
    elif errors or warnings:
        status = '⚠️ Validé avec réserves'
    else:
        status = '✅ Validé'
    lines = [MARKER, f'## 🛡️ Agent Quality Gate — {status}', '',
             f'Mode : **{"bloquant" if mode == "block" else "avertissement"}** · Périmètre : {scope} · '
             f'Entrées vérifiées : **{len(entries)}** · Erreurs : **{errors}** · Avertissements : **{warnings}**', '']
    demoted = sum(bool(f.demoted_from) for e in entries for f in e.findings)
    if demoted:
        lines += [f'> **Revue CODEOWNER requise :** {demoted} erreur(s) rétrogradée(s) par le juge LLM. '
                  'Le contributeur contrôle les fichiers jugés : valider chaque rétrogradation avant la fusion.', '']
    if not entries:
        lines += ['Aucune entrée d’agent (`plugins/`, `solutions/`, `applications/`, `agents/`) n’est modifiée.', '']
    else:
        lines += ['| Entrée | ' + ' | '.join(CRITERIA.values()) + ' |',
                  '|---|' + '---|' * len(CRITERIA)]
        for entry in entries:
            cells = []
            for key in CRITERIA:
                found = [f for f in entry.findings if f.criterion == key]
                count_errors = sum(f.severity == 'error' for f in found)
                if count_errors:
                    cells.append(f'❌ {count_errors}')
                elif found:
                    cells.append(f'⚠️ {len(found)}')
                else:
                    cells.append('✅')
            lines.append(f'| {format_path(entry.rel)} | ' + ' | '.join(cells) + ' |')
        lines.append('')
        for entry in entries:
            if not entry.findings:
                continue
            lines += [f'<details{" open" if any(f.severity == "error" for f in entry.findings) else ""}>',
                      f'<summary>{format_path(entry.rel)} — {len(entry.findings)} constat(s)</summary>', '']
            ordered = sorted(entry.findings, key=lambda f: (f.severity != 'error', list(CRITERIA).index(f.criterion)))
            for finding in ordered[:MAX_DETAILS_PER_ENTRY]:
                icon = '❌' if finding.severity == 'error' else '⚠️'
                location = finding.file + (f':{finding.line}' if finding.line else '')
                lines.append(f'- {icon} **{CRITERIA[finding.criterion]}** — {finding.message}'
                             + (f' ({format_path(location)})' if location else '')
                             + (f' — {finding.note}' if finding.note else ''))
            if len(ordered) > MAX_DETAILS_PER_ENTRY:
                lines.append(f'- … {len(ordered) - MAX_DETAILS_PER_ENTRY} constat(s) supplémentaire(s) non affiché(s).')
            lines += ['', '</details>', '']
    lines.extend(judge_lines)
    lines.append('Critères : `quality-gate.yaml`. La revue des experts complète ce contrôle automatique.')
    return '\n'.join(lines) + '\n'


def main(argv=None):
    parser = argparse.ArgumentParser(description='Porte qualité des agents Agent Hub.')
    parser.add_argument('--root', default=str(ROOT), help='Racine du dépôt à vérifier.')
    parser.add_argument('--config', help='Fichier de critères (défaut : <root>/quality-gate.yaml).')
    scope = parser.add_mutually_exclusive_group()
    scope.add_argument('--base', help='Référence Git cible : seules les entrées modifiées depuis cette base sont vérifiées.')
    scope.add_argument('--entries', nargs='+', help='Entrées à vérifier, ex. plugins/mon-plugin.')
    parser.add_argument('--report', help='Écrit le rapport Markdown dans ce fichier.')
    parser.add_argument('--warn-only', action='store_true', help='Ne bloque pas, même en mode block.')
    parser.add_argument('--llm-judge', action='store_true',
                        help='Soumet les erreurs jugeables au juge LLM (CAPGEMINI_MODEL et CAPGEMINI_API_KEY requis).')
    args = parser.parse_args(argv)

    root = Path(args.root).resolve()
    try:
        config = load_config(args.config or root / 'quality-gate.yaml')
    except (OSError, ValueError, yaml.YAMLError) as error:
        print(f'Configuration invalide : {error}', file=sys.stderr)
        return 2
    model = os.environ.get('CAPGEMINI_MODEL', '').strip()
    api_key = os.environ.get('CAPGEMINI_API_KEY', '').strip()
    if args.llm_judge and not (model and api_key):
        print('--llm-judge requiert CAPGEMINI_MODEL et CAPGEMINI_API_KEY.', file=sys.stderr)
        return 2
    mode = 'warn' if args.warn_only else config['mode']
    changed, reader, selected = None, None, None
    if args.base:
        try:
            changed = git_changed_files(root, args.base)
        except subprocess.CalledProcessError as error:
            print(f'git diff impossible depuis {args.base} : {error.stderr.decode(errors="replace")}', file=sys.stderr)
            return 2
        reader = git_base_reader(root, args.base)
        selected = {e for e in (entry_for_path(root, f) for f in changed) if e}
        label = f'entrées modifiées depuis `{args.base}`'
    elif args.entries:
        selected = {e.strip('/').replace('\\', '/') for e in args.entries}
        label = 'entrées sélectionnées'
    else:
        label = 'tout le hub'
    entries = run_gate(root, config, selected, changed, reader)
    judge_lines = ()
    if args.llm_judge:
        import llm_judge
        verdicts = llm_judge.judge_entries(entries, config['judge'], model, api_key)
        judge_lines = llm_judge.render(verdicts, config['judge']['min_confidence'])
    report = render_report(entries, mode, label, judge_lines)
    if args.report:
        Path(args.report).write_text(report, encoding='utf-8')
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    print(report)
    errors, _ = summarize(entries)
    return 1 if errors and mode == 'block' else 0


if __name__ == '__main__':
    sys.exit(main())
