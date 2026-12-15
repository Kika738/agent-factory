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
      if (!rootFile && !path.startsWith('skills/') &&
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
      throw new Error('Un plugin sans profil d’agent doit déclarer agent_type et contenir au moins un skill.');
    }
    validatePackageFiles(files);
    if (!files.some(file => isPackageContentPath(file.path))) {
      throw new Error('Ajoutez au moins un profil d’agent ou un skill au plugin.');
    }
    return { plugin, metadata };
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
    validatePackageFiles, validatePluginPackage, filter, typologyGroups, validate };
})();
