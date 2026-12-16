/* Fonctions de recherche testables sans interface. Aucun HTML fourni par les contenus. */
window.AgentCatalog = (() => {
  const agentTypes = ['Développement', 'Tests/QA', 'Architecture', 'Data', 'Sécurité'];
  const unclassifiedAgentType = 'À classifier';

  function normalizePackagePath(relativePath, fileName) {
    let path = (relativePath || fileName).replaceAll('\\', '/');
    let parts = path.split('/');
    if (parts.some(part => !part || part === '.' || part === '..') || path.startsWith('/')) {
      throw new Error(`Chemin de fichier invalide : ${path}`);
    }
    if (relativePath && parts.length > 1 && parts[0] !== '.github') parts = parts.slice(1);
    path = parts.join('/');
    if (!relativePath && path.toLocaleLowerCase('en').endsWith('.agent.md')) {
      path = `.github/agents/${path}`;
    }
    const normalized = path.toLocaleLowerCase('en');
    if (normalized === '.github/workflows' || normalized.startsWith('.github/workflows/')) {
      throw new Error('Les fichiers .github/workflows ne peuvent pas être publiés dans un package.');
    }
    const rootFiles = ['readme.md', 'changelog.md', 'agent.yaml', 'application.yaml', 'solution.yaml',
      'plugin.json', 'agenthub.json'];
    const allowed = rootFiles.includes(normalized) || normalized === '.github/agents.md' ||
      normalized === '.github/copilot-instructions.md' ||
      normalized.startsWith('.github/agents/') || normalized.startsWith('.github/skills/') ||
      normalized.startsWith('.github/instructions/') || normalized.startsWith('.github/prompts/') ||
      normalized.startsWith('.github/hooks/') || normalized.startsWith('skills/') ||
      normalized.startsWith('com.github.copilot/agents/');
    if (!allowed) throw new Error(`Emplacement de fichier non pris en charge : ${path}`);
    if (normalized.startsWith('.github/agents/') && !normalized.endsWith('.agent.md')) {
      throw new Error(`Un fichier sous .github/agents doit se terminer par .agent.md : ${path}`);
    }
    if (normalized.startsWith('.github/instructions/') && !normalized.endsWith('.instructions.md')) {
      throw new Error(`Un fichier sous .github/instructions doit se terminer par .instructions.md : ${path}`);
    }
    if (normalized.startsWith('.github/prompts/') && !normalized.endsWith('.prompt.md')) {
      throw new Error(`Un fichier sous .github/prompts doit se terminer par .prompt.md : ${path}`);
    }
    if (normalized.startsWith('com.github.copilot/agents/') &&
        (path.split('/').length !== 3 || !normalized.endsWith('.agent.md'))) {
      throw new Error(`Un agent de plugin doit être sous com.github.copilot/agents/*.agent.md : ${path}`);
    }
    return path;
  }

  function isPackageContentPath(path) {
    const normalized = path.toLocaleLowerCase('en');
    const parts = normalized.split('/');
    return normalized === '.github/agents.md' || normalized === '.github/copilot-instructions.md' ||
      (normalized.startsWith('.github/agents/') && normalized.endsWith('.agent.md')) ||
      (parts.length >= 4 && normalized.startsWith('.github/skills/') && parts[parts.length - 1] === 'skill.md') ||
      (parts.length >= 3 && normalized.startsWith('skills/') && parts[parts.length - 1] === 'skill.md') ||
      (normalized.startsWith('com.github.copilot/agents/') && normalized.endsWith('.agent.md')) ||
      (normalized.startsWith('.github/instructions/') && normalized.endsWith('.instructions.md')) ||
      (normalized.startsWith('.github/prompts/') && normalized.endsWith('.prompt.md')) ||
      (normalized.startsWith('.github/hooks/') && parts.length > 2);
  }

  function validatePackageFiles(files) {
    const skillDirectories = new Map();
    for (const file of files) {
      const path = file.path.toLocaleLowerCase('en');
      const prefix = path.startsWith('.github/skills/') ? '.github/skills/' :
        path.startsWith('skills/') ? 'skills/' : '';
      if (!prefix || path === '.github/skills/.gitkeep') continue;
      const parts = path.split('/');
      const minimumParts = prefix === 'skills/' ? 3 : 4;
      if (parts.length < minimumParts) {
        throw new Error(`Une ressource de skill doit être sous ${prefix}<nom>/ : ${file.path}`);
      }
      const directory = parts.slice(0, prefix === 'skills/' ? 2 : 3).join('/');
      skillDirectories.set(directory, skillDirectories.get(directory) || false);
      if (parts.length === minimumParts && parts[parts.length - 1] === 'skill.md') {
        skillDirectories.set(directory, true);
      }
    }
    const missing = [...skillDirectories].find(([, hasSkillFile]) => !hasSkillFile);
    if (missing) throw new Error(`Le dossier ${missing[0]} doit contenir un fichier SKILL.md.`);
  }

  function validatePluginPackage(files) {
    const byPath = new Map();
    for (const file of files) {
      const path = file.path.toLocaleLowerCase('en');
      if (byPath.has(path)) throw new Error(`Chemin de fichier dupliqué : ${file.path}`);
      byPath.set(path, file);
      if (path === '.github/workflows' || path.startsWith('.github/workflows/')) {
        throw new Error('Les fichiers .github/workflows ne peuvent pas être publiés dans un plugin.');
      }
      const rootFile = ['plugin.json', 'agenthub.json', 'readme.md', 'changelog.md',
        'license', 'license.md', 'license.txt'].includes(path);
      if (!rootFile && !path.startsWith('.github/') && !path.startsWith('skills/') &&
          !path.startsWith('com.github.copilot/agents/')) {
        throw new Error(`Chemin non pris en charge dans un plugin : ${file.path}`);
      }
    }
    const requiredFiles = ['plugin.json', 'agenthub.json', 'readme.md'];
    if (requiredFiles.some(file => !byPath.has(file) || byPath.get(file).content === null)) {
      throw new Error('Un plugin doit contenir plugin.json, agenthub.json et README.md en texte UTF-8.');
    }
    let plugin;
    let metadata;
    try {
      plugin = JSON.parse(byPath.get('plugin.json').content);
      metadata = JSON.parse(byPath.get('agenthub.json').content);
    } catch {
      throw new Error('plugin.json et agenthub.json doivent être des fichiers JSON valides.');
    }
    if (!plugin || typeof plugin !== 'object' ||
        plugin.$schema !== 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json' ||
        typeof plugin.name !== 'string' || !/^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$/.test(plugin.name) ||
        typeof plugin.description !== 'string' || !plugin.description.trim() ||
        typeof plugin.version !== 'string' || !/^\d+\.\d+\.\d+$/.test(plugin.version) ||
        !plugin.author || typeof plugin.author.name !== 'string' || !plugin.author.name.trim()) {
      throw new Error('Le manifeste plugin.json doit définir le nom, la description, la version et author.name.');
    }
    if (!metadata || typeof metadata !== 'object' || !['draft', 'published'].includes(metadata.status) ||
        !['public', 'private'].includes(metadata.visibility) || !Array.isArray(metadata.agents)) {
      throw new Error('agenthub.json doit définir status, visibility et la liste agents.');
    }
    const profiles = files.filter(file => {
      const path = file.path.toLocaleLowerCase('en');
      return path.startsWith('com.github.copilot/agents/') && path.endsWith('.agent.md');
    }).map(file => file.path);
    const declared = new Set();
    for (const agent of metadata.agents) {
      if (!agent || typeof agent.profile !== 'string' || !agentTypes.includes(agent.agent_type) ||
          !profiles.includes(agent.profile) || declared.has(agent.profile)) {
        throw new Error('Chaque profil doit être présent une fois dans agents avec une typologie valide.');
      }
      declared.add(agent.profile);
    }
    if (declared.size !== profiles.length) {
      throw new Error('Déclarez chaque fichier com.github.copilot/agents/*.agent.md dans agenthub.json.');
    }
    if (!metadata.agents.length && (!agentTypes.includes(metadata.agent_type) || profiles.length)) {
      throw new Error('Un package sans profil d’agent doit déclarer agent_type.');
    }
    validatePackageFiles(files);
    if (!files.some(file => isPackageContentPath(file.path) || file.path.toLocaleLowerCase('en').startsWith('.github/'))) {
      throw new Error('Ajoutez au moins un fichier dans .github/.');
    }
    return { plugin, metadata };
  }

  function normalizeAgentFolderPath(relativePath) {
    const parts = relativePath.replaceAll('\\', '/').split('/');
    if (parts.length < 2 || parts.some(part => !part || part === '.' || part === '..')) {
      throw new Error(`Chemin de fichier invalide : ${relativePath}`);
    }
    const path = parts.slice(1).join('/');
    const lower = path.toLocaleLowerCase('en');
    if (lower === '.github/workflows' || lower.startsWith('.github/workflows/')) {
      throw new Error('Les fichiers .github/workflows sont interdits.');
    }
    if (lower !== 'readme.md' && !lower.startsWith('.github/')) {
      throw new Error(`Placez ce fichier sous .github/ ou retirez-le du dossier : ${path}`);
    }
    return path;
  }

  function createAgentFolderPlugin({ files, name, description, agentType, visibility, author }) {
    if (typeof name !== 'string' || !name.trim() || typeof description !== 'string' || !description.trim()) {
      throw new Error('Renseignez le nom et la description du package.');
    }
    if (!agentTypes.includes(agentType)) throw new Error('Choisissez une typologie d’agent.');
    if (!['public', 'private'].includes(visibility)) throw new Error('Choisissez une visibilité.');
    if (typeof author !== 'string' || !author.trim()) throw new Error('Le propriétaire du marketplace est manquant.');
    const pluginName = name.normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
      .toLocaleLowerCase('en').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    if (!pluginName || pluginName.length > 64) throw new Error('Le nom doit produire un identifiant de 1 à 64 caractères.');
    const seen = new Set();
    for (const file of files) {
      const lower = file.path.toLocaleLowerCase('en');
      if (seen.has(lower)) throw new Error(`Chemin dupliqué : ${file.path}`);
      seen.add(lower);
    }
    const readme = files.find(file => file.path === 'README.md');
    if (!readme || typeof readme.content !== 'string') throw new Error('Ajoutez un README.md en UTF-8 à la racine du dossier.');
    if (!files.some(file => file.path.startsWith('.github/'))) throw new Error('Ajoutez au moins un fichier sous .github/.');
    validatePackageFiles(files);
    const profiles = [];
    const adapted = [];
    for (const file of files) {
      const parts = file.path.split('/');
      if (parts.length === 3 && parts[0] === '.github' && parts[1] === 'agents' && parts[2].endsWith('.agent.md')) {
        const path = `com.github.copilot/agents/${parts[2]}`;
        profiles.push({ profile: path, agent_type: agentType });
        adapted.push({ ...file, path });
      } else if (file.path.startsWith('.github/skills/')) {
        adapted.push({ ...file, path: file.path.slice('.github/'.length) });
      }
    }
    const hasSkills = adapted.some(file => /^skills\/[^/]+\/SKILL\.md$/i.test(file.path));
    const installable = profiles.length > 0 || hasSkills;
    const plugin = {
      $schema: 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
      name: pluginName, description: description.trim(), version: '1.0.0', author: { name: author.trim() },
    };
    const metadata = { status: 'published', visibility, agents: profiles,
      ...(!profiles.length ? { agent_type: agentType } : {}) };
    const result = [
      { path: 'plugin.json', content: JSON.stringify(plugin, null, 2) + '\n' },
      { path: 'agenthub.json', content: JSON.stringify(metadata, null, 2) + '\n' },
      ...files, ...adapted,
    ];
    validatePluginPackage(result);
    return { name: name.trim(), description: description.trim(), plugin, metadata, files: result, installable };
  }

  function agentFrontmatterValue(lines, key) {
    const index = lines.findIndex(line => line.startsWith(`${key}:`));
    if (index < 0) throw new Error(`Le frontmatter de l’agent doit définir « ${key} ».`);
    const raw = lines[index].slice(key.length + 1).trim();
    if (raw === '|' || raw === '|-' || raw === '|+' || raw === '>' || raw === '>-' || raw === '>+') {
      const block = [];
      for (let cursor = index + 1; cursor < lines.length; cursor += 1) {
        const line = lines[cursor];
        if (line.trim() && !/^\s/.test(line)) break;
        block.push(line.trim());
      }
      const value = raw.startsWith('>') ? block.join(' ').trim() : block.join('\n').trim();
      if (!value) throw new Error(`Le frontmatter de l’agent doit définir « ${key} ».`);
      return value;
    }
    if (raw.startsWith('"')) {
      try { return JSON.parse(raw); }
      catch { throw new Error(`Valeur entre guillemets invalide pour « ${key} » dans le frontmatter.`); }
    }
    if (raw.startsWith("'")) {
      if (!raw.endsWith("'")) throw new Error(`Valeur entre guillemets invalide pour « ${key} » dans le frontmatter.`);
      return raw.slice(1, -1).replace(/''/g, "'");
    }
    const value = raw.replace(/\s+#.*$/, '').trim();
    if (!value) throw new Error(`Le frontmatter de l’agent doit définir « ${key} ».`);
    return value;
  }

  function createAgentPlugin({ fileName, content, agentType, visibility, author }) {
    if (typeof fileName !== 'string' || !fileName.toLocaleLowerCase('en').endsWith('.agent.md')) {
      throw new Error('Choisissez un fichier d’agent terminé par .agent.md, pas un fichier .prompt.md.');
    }
    if (typeof content !== 'string' || !content.trim()) {
      throw new Error('Le fichier d’agent doit être un fichier texte UTF-8 non vide.');
    }
    if (!agentTypes.includes(agentType)) throw new Error('Choisissez une typologie d’agent.');
    if (!['public', 'private'].includes(visibility)) throw new Error('Choisissez une visibilité.');
    if (typeof author !== 'string' || !author.trim()) throw new Error('L’équipe propriétaire du marketplace est manquante.');
    const frontmatter = content.match(/^(?:\uFEFF)?---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
    if (!frontmatter) {
      throw new Error('Le fichier doit commencer par un frontmatter YAML contenant name et description.');
    }
    const lines = frontmatter[1].split(/\r?\n/);
    const name = agentFrontmatterValue(lines, 'name');
    const description = agentFrontmatterValue(lines, 'description');
    if (typeof name !== 'string' || !name.trim() || typeof description !== 'string' || !description.trim()) {
      throw new Error('Le frontmatter doit définir un nom et une description non vides.');
    }
    const pluginName = name.normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
      .toLocaleLowerCase('en').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    if (!pluginName || pluginName.length > 64) {
      throw new Error('Le nom de l’agent doit produire un identifiant de plugin de 1 à 64 caractères.');
    }
    const profile = `com.github.copilot/agents/${pluginName}.agent.md`;
    const plugin = {
      $schema: 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
      name: pluginName,
      description,
      version: '1.0.0',
      author: { name: author.trim() },
    };
    const metadata = {
      status: 'published',
      visibility,
      agents: [{ profile, agent_type: agentType }],
    };
    const files = [
      { path: 'plugin.json', content: JSON.stringify(plugin, null, 2) + '\n' },
      { path: 'agenthub.json', content: JSON.stringify(metadata, null, 2) + '\n' },
      { path: 'README.md', content: `# ${name}\n\n${description}\n` },
      { path: profile, content },
    ];
    validatePluginPackage(files);
    return { name, description, plugin, metadata, files };
  }

  function searchText(item) {
    if (item._search === undefined) {
      const contents = (item.files || []).map(file => `${file.path} ${file.content || ''}`);
      const name = item.kind === 'applications' ? item.agent_name || '' : item.name;
      Object.defineProperty(item, '_search', { value: [name, item.description, item.owner,
        String(item.gitlab_project_id || ''), ...item.technologies, item.readme || '', ...contents]
        .join(' ').toLocaleLowerCase('fr'), enumerable: false });
    }
    return item._search;
  }
  function filter(items, kind, query = '', classification = '') {
    const normalized = query.trim().toLocaleLowerCase('fr');
    return items.filter(item => {
      const itemIsAgent = kind === 'agents' &&
        ((item.kind === 'agents' && item.plugin_id) || (item.kind === 'applications' && item.agent_name &&
          agentTypes.includes(item.agent_type)));
      const itemMatchesKind = kind === 'agents' ? itemIsAgent : item.kind === kind;
      const itemClassification = kind === 'agents' ?
        item.agent_type : item.category;
      return itemMatchesKind && (!classification || itemClassification === classification) &&
        searchText(item).includes(normalized);
    });
  }
  function typologyGroups(items, query = '') {
    return agentTypes.map(type => ({ type, count: filter(items, 'agents', query, type).length }));
  }
  function validate(payload) {
    if (!payload || !Array.isArray(payload.items)) throw new Error('Format du catalogue invalide.');
    for (const item of payload.items) {
      if (!['solutions', 'applications', 'agents'].includes(item.kind) || typeof item.id !== 'string' ||
          !Array.isArray(item.files) || !Array.isArray(item.technologies) ||
          typeof item.name !== 'string' || typeof item.readme !== 'string' ||
          typeof item.download !== 'string' || !/^downloads\/[a-z0-9.-]+\.zip$/.test(item.download)) {
        throw new Error('Une fiche du catalogue est invalide.');
      }
    }
    return payload;
  }
  return { agentTypes, unclassifiedAgentType, normalizePackagePath, isPackageContentPath,
    normalizeAgentFolderPath, createAgentFolderPlugin, validatePackageFiles, validatePluginPackage,
    createAgentPlugin, filter, typologyGroups, validate };
})();
