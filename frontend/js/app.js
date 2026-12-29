'use strict';
const $ = selector => document.querySelector(selector);
const state = { data: null, kind: 'solutions', selected: null, selectedFile: null };
const THEME_STORAGE_KEY = 'agent-factory-theme';
let toastTimer;
function node(tag, className, text) {
  const element = document.createElement(tag);
  if (className) element.className = className;
  if (text !== undefined) element.textContent = text;
  return element;
}
function toast(message) {
  $('#toast').textContent = message;
  $('#toast').hidden = false;
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { $('#toast').hidden = true; }, 4000);
}
function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  $('#theme-toggle').setAttribute('aria-checked', String(theme === 'dark'));
}
function initializeTheme() {
  let savedTheme;
  try { savedTheme = window.localStorage.getItem(THEME_STORAGE_KEY); }
  catch { savedTheme = null; }
  const prefersDark = typeof window.matchMedia === 'function' &&
    window.matchMedia('(prefers-color-scheme: dark)').matches;
  setTheme(savedTheme === 'light' || savedTheme === 'dark' ? savedTheme : prefersDark ? 'dark' : 'light');
}
function showMessage(title, text, isError = false) {
  const box = $('#message');
  box.replaceChildren(node('h2', '', title), node('p', '', text));
  box.classList.toggle('error', isError);
  box.hidden = false;
}
function categories() {
  const select = $('#classification');
  const isAgent = state.kind === 'agents';
  const values = isAgent ? [...AgentCatalog.agentTypes] : [...new Set(
    state.data.items.filter(item => item.kind === state.kind).map(item => item.category))].sort();
  select.replaceChildren(new Option(isAgent ? 'Toutes les typologies' : 'Toutes les catégories', ''));
  values.forEach(value => select.add(new Option(value, value)));
  $('#classification-label').textContent = isAgent ? 'Typologie d’agent' : 'Catégorie';
}
function stars(rating) { return '★'.repeat(rating) + '☆'.repeat(5 - rating); }
function average(item) {
  const rated = (item.reviews || []).filter(review => review.rating);
  return rated.length ? rated.reduce((sum, review) => sum + review.rating, 0) / rated.length : null;
}
function statusBadge(item) {
  if (!item.review_status) return null;
  const label = item.review_status === 'published' ? 'Publié' : state.data.status_labels[item.review_status];
  return node('span', `status status-${item.review_status}`, label);
}
function renderReviews(item) {
  const section = $('#review-section');
  const reviews = item.reviews || [];
  section.hidden = !reviews.length;
  const mean = average(item);
  $('#review-summary').textContent = mean === null ? 'Aucune note pour le moment.' :
    `${stars(Math.round(mean))} ${mean.toFixed(1)}/5 · ${reviews.filter(r => r.rating).length} note(s)`;
  $('#review-list').replaceChildren(...reviews.map(review => {
    const box = node('div', 'review');
    const head = node('strong', '', `${review.author}${review.expert ? ' · Expert' : ''}`);
    box.append(head);
    if (review.rating) box.append(' ', node('span', 'stars', stars(review.rating)));
    if (review.verdict) box.append(' ', node('span', `status status-${review.verdict}`, state.data.status_labels[review.verdict]));
    if (review.comment) box.append(node('p', '', review.comment));
    return box;
  }));
}
$('#pub-agent-type').replaceChildren(new Option('Choisir une typologie', ''),
  ...AgentCatalog.agentTypes.map(type => new Option(type, type)));
$('#pub-plugin-agent-type').replaceChildren(new Option('Choisir une typologie', ''),
  ...AgentCatalog.agentTypes.map(type => new Option(type, type)));
function updateAgentTypeField() {
  const kind = $('#pub-kind').value;
  const isPlugin = kind === 'plugins';
  const required = kind === 'applications';
  $('#publish-title').textContent = isPlugin ? 'Proposer un agent' : 'Proposer une solution partageable';
  $('#pub-metadata-fields').hidden = isPlugin;
  ['#pub-name', '#pub-description', '#pub-owner'].forEach(selector => {
    $(selector).required = !isPlugin;
  });
  $('#plugin-agent-fields').hidden = !isPlugin;
  $('#pub-plugin-agent-type').required = isPlugin;
  $('#pub-agent-folder').required = false;
  $('#pub-plugin-name').required = false;
  $('#pub-plugin-description').required = false;
  $('#pub-files-label').hidden = isPlugin;
  $('#pub-files').hidden = isPlugin;
  $('#pub-solution-files').hidden = isPlugin;
  $('#pub-files').required = !isPlugin;
  $('#pub-agent-type-field').hidden = !required;
  $('#pub-agent-type').required = required;
  $('#pub-category').required = kind === 'applications' || kind === 'solutions';
  $('#pub-gitlab').hidden = kind !== 'applications';
}
function setUploadMode(mode) {
  const isFile = mode === 'file';
  $('#pub-file-mode').hidden = !isFile;
  $('#pub-folder-mode').hidden = isFile;
  document.querySelectorAll('.mode-tab').forEach(tab => {
    const active = tab.dataset.uploadMode === mode;
    tab.classList.toggle('active', active);
    tab.setAttribute('aria-selected', String(active));
  });
}
function updateSelectionSummary() {
  const file = $('#pub-agent-file').files[0];
  const folder = [...$('#pub-agent-folder').files];
  const box = $('#pub-selection-summary');
  if (!file && !folder.length) {
    box.hidden = true;
    box.replaceChildren();
    return;
  }
  const text = file ?
    `Fichier sélectionné : ${file.name} (${Math.max(1, Math.round(file.size / 1024))} Ko)` :
    `Dossier sélectionné : ${folder[0].webkitRelativePath.split('/')[0]} (${folder.length} fichier(s))`;
  const clear = node('button', 'text-button', 'Retirer');
  clear.type = 'button';
  clear.onclick = () => {
    $('#pub-agent-file').value = '';
    $('#pub-agent-folder').value = '';
    updateSelectionSummary();
  };
  box.replaceChildren(node('span', '', text), clear);
  box.hidden = false;
}
$('#pub-kind').addEventListener('change', updateAgentTypeField);
document.querySelectorAll('.mode-tab').forEach(tab => {
  tab.addEventListener('click', () => setUploadMode(tab.dataset.uploadMode));
});
$('#pub-agent-folder').addEventListener('change', () => {
  if ($('#pub-agent-folder').files.length) $('#pub-agent-file').value = '';
  updateSelectionSummary();
});
$('#pub-agent-file').addEventListener('change', () => {
  if ($('#pub-agent-file').files.length) $('#pub-agent-folder').value = '';
  updateSelectionSummary();
});
const dropzone = $('#pub-file-mode');
dropzone.addEventListener('dragover', event => { event.preventDefault(); dropzone.classList.add('dragover'); });
dropzone.addEventListener('dragleave', () => dropzone.classList.remove('dragover'));
dropzone.addEventListener('drop', event => {
  event.preventDefault();
  dropzone.classList.remove('dragover');
  if (event.dataTransfer?.files?.length) {
    $('#pub-agent-file').files = event.dataTransfer.files;
    $('#pub-agent-folder').value = '';
    updateSelectionSummary();
  }
});
updateAgentTypeField();
setUploadMode('file');
function render() {
  if (!state.data) return;
  const query = $('#search').value;
  const classification = $('#classification').value;
  const typologyHome = state.kind === 'agents' && !classification;
  $('#classification-filter').hidden = typologyHome;
  $('#typology-back').hidden = state.kind !== 'agents' || typologyHome;
  $('#catalog').replaceChildren();
  $('#message').hidden = true;
  if (typologyHome) {
    const groups = AgentCatalog.typologyGroups(state.data.items, query);
    const visibleGroups = query ? groups.filter(group => group.count > 0) : groups;
    $('#result-count').textContent = query ?
      `${visibleGroups.length} typologie(s) correspondante(s)` : `${groups.length} typologie(s) d’agent`;
    if (!visibleGroups.length) {
      showMessage('Aucun résultat', 'Essayez une autre recherche.');
      return;
    }
    for (const group of visibleGroups) {
      const card = node('article', 'card');
      const top = node('div', 'card-top');
      top.append(node('span', 'icon', '◇'), node('span', 'badge', 'Typologie d’agent'));
      const bottom = node('div', 'card-bottom');
      bottom.append(node('span', 'owner', `${group.count} agent(s)`));
      const button = node('button', '', 'Voir les agents ↗');
      button.onclick = () => {
        $('#classification').value = group.type;
        render();
      };
      bottom.append(button);
      card.append(top, node('h2', '', group.type), node('p', '', 'Consulter les agents de cette typologie.'), bottom);
      $('#catalog').append(card);
    }
    return;
  }
  const items = AgentCatalog.filter(state.data.items, state.kind, query, classification);
  $('#result-count').textContent = `${items.length} ${state.kind === 'solutions' ? 'solution(s)' : 'agent(s)'}`;
  if (!items.length) {
    const total = state.kind === 'agents' ?
      AgentCatalog.filter(state.data.items, 'agents').length :
      state.data.items.filter(item => item.kind === state.kind).length;
    showMessage(total ? 'Aucun résultat' : 'Le catalogue est prêt à accueillir vos contenus',
      total ? 'Essayez une autre recherche ou catégorie.' : 'Proposez un plugin Copilot CLI par pull request.');
  }
  for (const item of items) {
    const card = node('article', 'card');
    const top = node('div', 'card-top');
    top.append(node('span', 'icon', state.kind === 'solutions' ? '◇' : '▧'),
      node('span', 'badge', state.kind === 'solutions' ? 'Solution partageable' :
        item.plugin_id ? `Plugin · ${item.agent_type}` : (item.agent_type || AgentCatalog.unclassifiedAgentType)));
    const tags = node('div', 'tags');
    item.technologies.forEach(technology => tags.append(node('span', 'tag', technology)));
    const badge = statusBadge(item);
    if (badge) top.append(badge);
    const mean = average(item);
    if (mean !== null) top.append(node('span', 'stars', `${stars(Math.round(mean))} ${mean.toFixed(1)}`));
    const bottom = node('div', 'card-bottom');
    const owner = node('span', 'owner', `${item.owner} · v${item.version}`);
    const button = node('button', '', state.kind === 'solutions' ? 'Découvrir la solution ↗' :
      item.plugin_id ? 'Découvrir le plugin ↗' : 'Découvrir l’agent ↗');
    button.onclick = () => openDetail(item);
    bottom.append(owner, button);
    card.append(top, node('h2', '', item.kind === 'applications' ? item.agent_name : item.name),
      node('p', '', item.description), tags, bottom);
    $('#catalog').append(card);
  }
}
function setLink(element, href) {
  if (href) {
    element.href = href;
    element.setAttribute('aria-disabled', 'false');
    element.removeAttribute('tabindex');
  } else {
    element.removeAttribute('href');
    element.setAttribute('aria-disabled', 'true');
    element.setAttribute('tabindex', '-1');
  }
}
function showFile(index) {
  const file = state.selected.files[index];
  state.selectedFile = file;
  $('#file-path').textContent = file.path;
  $('#file-content').textContent = file.content === null ?
    'Fichier binaire ou supérieur à 200 Ko. Disponible dans le dossier ZIP.' : file.content;
  $('#copy-file').disabled = file.content === null;
  document.querySelectorAll('[data-file]').forEach(button => {
    const active = Number(button.dataset.file) === index;
    button.classList.toggle('active', active);
    button.setAttribute('aria-pressed', String(active));
  });
}
function openDetail(item) {
  state.selected = item;
  $('#detail-kind').textContent = item.kind === 'solutions' ? 'SOLUTION PARTAGEABLE' :
    item.plugin_id ? `PLUGIN COPILOT CLI · ${item.agent_type}` :
      `AGENT · ${item.agent_type || AgentCatalog.unclassifiedAgentType}`;
  $('#detail-title').textContent = item.kind === 'applications' ? item.agent_name : item.name;
  $('#detail-description').textContent = item.description;
  $('#detail-metadata').textContent = `${item.owner} · Version ${item.version} · ${item.files.length} fichiers` +
    (item.kind === 'applications' ? ` · Projet GitLab #${item.gitlab_project_id}` : '');
  $('#readme').textContent = item.readme;
  $('#detail-warning')?.remove();
  if (item.review_status === 'pending') {
    const warning = node('p', 'warning', 'Agent non vérifié : en attente de revue par un expert. Relisez ses instructions avant de l’utiliser.');
    warning.id = 'detail-warning';
    $('#detail-metadata').after(warning);
    if (item.pr_url) {
      const link = node('a', '', 'Voir la pull request ↗');
      link.href = item.pr_url; link.target = '_blank'; link.rel = 'noopener';
      warning.append(' ', link);
    }
  }
  renderReviews(item);
  if (item.download) {
    $('#download').href = item.download;
    $('#download').download = item.download.split('/').pop();
  } else {
    const bundle = new Blob([JSON.stringify(item.files, null, 2)], { type: 'application/json' });
    $('#download').href = URL.createObjectURL(bundle);
    $('#download').download = `${item.id}-fichiers.json`;
  }
  $('#vscode-panel').hidden = true;
  const commandPanel = $('#plugin-commands');
  let repositorySlug = '';
  if (state.data.repository_url) {
    try {
      const repository = new URL(state.data.repository_url);
      if (repository.hostname === 'github.com') {
        repositorySlug = repository.pathname.split('/').filter(Boolean).slice(0, 2).join('/');
      }
    } catch { repositorySlug = ''; }
  }
  commandPanel.hidden = !item.plugin_id || item.plugin_installable === false || !repositorySlug || !state.data.marketplace_name;
  $('#package-compatibility').hidden = !item.plugin_id || !item.files.some(file =>
    file.path.startsWith('source/') || file.path.startsWith('.github/'));
  $('#package-compatibility').textContent = item.plugin_installable === false ?
    'Aucun composant n’a été adapté pour Copilot CLI. Téléchargez le ZIP pour récupérer les fichiers originaux.' :
    'Les agents et skills adaptés sont disponibles dans le plugin : vérifiez leurs références. Les fichiers originaux sont conservés dans le ZIP ; les autres composants nécessitent une installation manuelle.';
  if (item.plugin_id) {
    const marketplace = state.data.marketplace_name;
    $('#marketplace-add-command').textContent = `copilot plugin marketplace add ${repositorySlug}`;
    $('#plugin-install-command').textContent = `copilot plugin install ${item.plugin_id}@${marketplace}`;
    $('#plugin-update-command').textContent = `copilot plugin update ${item.plugin_id}`;
  }
  $('#local-folder').value = '';
  $('#path-error').textContent = '';
  setLink($('#open-profile'), null);
  setLink($('#open-folder'), null);
  const cloneURL = AgentVSCode.cloneLink(state.data.repository_url);
  $('#clone-link').hidden = !cloneURL;
  if (cloneURL) $('#clone-link').href = cloneURL;
  $('#clone-description').textContent = cloneURL ?
    'VS Code peut récupérer le dépôt complet sans téléchargement ni décompression de ZIP.' :
    'Le dépôt GitHub n’est pas encore configuré. Renseignez repository_url dans site.yaml puis republiez pour activer le clonage.';
  $('#clone-note').textContent = cloneURL ?
    `Après clonage, ouvrez le sous-dossier ${item.source_path}. Le clonage seul ne sélectionne pas automatiquement cet agent dans Copilot.` :
    'En attendant, vous pouvez utiliser le dossier ZIP ou ouvrir une copie locale existante.';
  $('#files').replaceChildren();
  item.files.forEach((file, index) => {
    const button = node('button', '', file.path);
    button.dataset.file = String(index);
    button.onclick = () => showFile(index);
    $('#files').append(button);
  });
  const profileIndex = item.agent_profile ? item.files.findIndex(file => file.path === item.agent_profile) : -1;
  showFile(Math.max(0, profileIndex));
  $('#detail-dialog').showModal();
}
$('#search').addEventListener('input', render);
$('#classification').addEventListener('change', render);
$('#typology-back').addEventListener('click', () => {
  $('#classification').value = '';
  render();
});
document.querySelectorAll('[data-kind]').forEach(button => button.onclick = () => {
  state.kind = button.dataset.kind;
  $('#search').value = '';
  document.querySelectorAll('[data-kind]').forEach(tab => {
    const active = tab === button;
    tab.classList.toggle('active', active);
    tab.setAttribute('aria-pressed', String(active));
  });
  if (state.data) { categories(); render(); }
});
$('#open-vscode').onclick = () => { $('#vscode-panel').hidden = false; };
$('#local-folder').oninput = () => {
  const input = $('#local-folder').value;
  const links = AgentVSCode.localLinks(input, state.selected.agent_profile);
  $('#path-error').textContent = input && !links ? 'Indiquez un chemin absolu valide vers le dossier qui contient .github/.' : '';
  setLink($('#open-profile'), links?.file);
  setLink($('#open-folder'), links?.folder);
};
$('#copy-file').onclick = async () => {
  try { await navigator.clipboard.writeText(state.selectedFile.content); toast('Contenu copié'); }
  catch { toast('Copie indisponible. Sélectionnez le texte du fichier pour le copier.'); }
};
document.querySelectorAll('[data-copy-command]').forEach(button => button.onclick = async () => {
  try {
    await navigator.clipboard.writeText($(`#${button.dataset.copyCommand}`).textContent);
    toast('Commande copiée');
  } catch { toast('Copie indisponible. Sélectionnez la commande pour la copier.'); }
});
$('#close-detail').onclick = () => $('#detail-dialog').close();
$('#guide-button').onclick = () => $('#guide-dialog').showModal();
$('#close-guide').onclick = () => $('#guide-dialog').close();
$('#theme-toggle').addEventListener('click', () => {
  const theme = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
  setTheme(theme);
  try { window.localStorage.setItem(THEME_STORAGE_KEY, theme); }
  catch { /* Theme still applies for this page load. */ }
});
initializeTheme();
for (const dialog of document.querySelectorAll('dialog')) {
  dialog.addEventListener('click', event => { if (event.target === dialog) dialog.close(); });
}
async function load() {
  const response = await fetch('data/catalog.json', { cache: 'no-cache' });
  if (!response.ok) throw new Error(`Catalogue indisponible (HTTP ${response.status}).`);
  state.data = AgentCatalog.validate(await response.json());
  state.data.items.push(...localSubmissions().filter(item => item.kind === 'solutions' || item.plugin_id));
  document.title = state.data.title || 'Agent Hub';
  $('#solutions-count').textContent = state.data.items.filter(item => item.kind === 'solutions').length;
  $('#agents-count').textContent = AgentCatalog.filter(state.data.items, 'agents').length;
  const classification = $('#classification').value;
  categories();
  $('#classification').value = classification;
  render();
}
const SUBMISSIONS_KEY = 'agent-hub-submissions';
function localSubmissions() {
  try { return JSON.parse(window.localStorage.getItem(SUBMISSIONS_KEY) || '[]'); }
  catch { return []; }
}
function saveSubmissions(list) {
  const local = list.map(item => ({ ...item, files: item.files.map(({ base64, ...file }) => file) }));
  window.localStorage.setItem(SUBMISSIONS_KEY, JSON.stringify(local));
}
function b64Bytes(bytes) {
  let binary = '';
  for (let offset = 0; offset < bytes.length; offset += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
  }
  return btoa(binary);
}
const b64 = text => b64Bytes(new TextEncoder().encode(text));
async function readFile(file, packagePath) {
  const path = packagePath || AgentCatalog.normalizePackagePath(file.webkitRelativePath, file.name);
  const bytes = new Uint8Array(await file.arrayBuffer());
  let content = null;
  try { content = new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
  catch (error) {
    if (!(error instanceof TypeError)) throw error;
  }
  return { path, content, base64: b64Bytes(bytes), size: file.size };
}
async function buildSubmission() {
  const value = id => $(id).value.trim();
  const kind = $('#pub-kind').value;
  if (kind === 'plugins') {
    const selectedFolder = [...$('#pub-agent-folder').files];
    const selectedFile = $('#pub-agent-file').files[0];
    if (!selectedFolder.length && !selectedFile) {
      return 'Choisissez un dossier ou un fichier .md.';
    }
    if (selectedFolder.length && selectedFile) {
      return 'Choisissez soit un dossier, soit un fichier .md seul.';
    }
    let generated;
    if (selectedFile) {
      if (selectedFile.size > 200 * 1024) return 'Le fichier doit faire au plus 200 Ko.';
      const uploadedFile = await readFile(selectedFile, selectedFile.name);
      if (uploadedFile.content === null) {
        return 'Le fichier .md doit être un fichier texte UTF-8 valide.';
      }
      try {
        if (selectedFile.name.toLocaleLowerCase('en').endsWith('.agent.md')) {
          const created = AgentCatalog.createAgentPlugin({
            fileName: selectedFile.name,
            content: uploadedFile.content,
            agentType: value('#pub-plugin-agent-type'),
            author: state.data.marketplace?.owner?.name || 'Agent Hub',
          });
          generated = {
            ...created,
            readme: `# ${created.name}\n\n${created.description}\n`,
            installable: true,
          };
        } else {
          generated = AgentCatalog.createSkillPlugin({
            fileName: selectedFile.name,
            content: uploadedFile.content,
            name: value('#pub-plugin-name'),
            description: value('#pub-plugin-description'),
            agentType: value('#pub-plugin-agent-type'),
            author: state.data.marketplace?.owner?.name || 'Agent Hub',
          });
        }
      } catch (error) { return error.message; }
    } else {
      if (selectedFolder.some(file => file.size > 200 * 1024)) return 'Chaque fichier doit faire au plus 200 Ko.';
      const uploaded = await Promise.all(selectedFolder.map(file =>
        readFile(file, AgentCatalog.normalizeAgentFolderPath(file.webkitRelativePath))));
      try {
        generated = AgentCatalog.createAgentFolderPlugin({
          files: uploaded,
          name: value('#pub-plugin-name'),
          description: value('#pub-plugin-description'),
          agentType: value('#pub-plugin-agent-type'),
          author: state.data.marketplace?.owner?.name || 'Agent Hub',
        });
      } catch (error) { return error.message; }
    }
    const { plugin, metadata } = generated;
    if ((state.data.marketplace_plugins || []).includes(plugin.name)) {
      return `Un agent « ${generated.name} » existe déjà dans le marketplace.`;
    }
    const files = generated.files.map(entry => {
      if (entry.base64 !== undefined) return entry;
      const bytes = new TextEncoder().encode(entry.content);
      return { ...entry, base64: b64Bytes(bytes), size: bytes.length };
    });
    return {
      id: plugin.name,
      plugin_id: plugin.name,
      name: generated.name,
      description: generated.description,
      owner: plugin.author.name,
      version: plugin.version,
      status: metadata.status,
      plugin_manifest: plugin,
      plugin_installable: generated.installable,
      kind: 'plugins',
      technologies: [],
      source_path: `plugins/${plugin.name}`,
      readme: generated.readme,
      files,
    };
  }
  const selectedFiles = [...$('#pub-files').files];
  if (!selectedFiles.length) return 'Sélectionnez le dossier racine du package.';
  if (selectedFiles.some(file => file.size > 200 * 1024)) return 'Chaque fichier doit faire moins de 200 Ko.';
  const uploaded = await Promise.all(selectedFiles.map(file => readFile(file)));
  const id = value('#pub-name').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  const version = value('#pub-version') || '0.1.0';
  if (!['#pub-name', '#pub-description', '#pub-owner'].every(field => value(field)) ||
      !value('#pub-category')) {
    return 'Renseignez le nom, la description, le propriétaire et la catégorie si nécessaire.';
  }
  if (!/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(id)) return 'Le nom doit commencer par une lettre.';
  if (!/^\d+\.\d+\.\d+$/.test(version)) return 'Version attendue : MAJEUR.MINEUR.CORRECTIF.';
  if (state.data.items.some(item => item.id === id)) return `Un agent « ${id} » existe déjà.`;
  const manifests = ['agent.yaml', 'application.yaml', 'solution.yaml'];
  const stored = uploaded.filter(file => !manifests.includes(file.path.toLocaleLowerCase('en')));
  const readme = stored.find(file => file.path.toLocaleLowerCase('en') === 'readme.md');
  if (!readme) {
    const content = value('#pub-description');
    stored.push({ path: 'README.md', content, base64: b64(content), size: new TextEncoder().encode(content).length });
  }
  try { AgentCatalog.validatePackageFiles(stored); }
  catch (error) { return error.message; }
  if (!stored.some(file => AgentCatalog.isPackageContentPath(file.path))) {
    return 'Le package doit contenir au moins un agent, skill, instruction, prompt ou hook sous .github/.';
  }
  const profile = stored.find(file =>
    file.path.toLocaleLowerCase('en').startsWith('.github/agents/') &&
    file.path.toLocaleLowerCase('en').endsWith('.agent.md'));
  const gitlab = Number(value('#pub-gitlab'));
  const agentType = value('#pub-agent-type');
  if (kind === 'applications' && !AgentCatalog.agentTypes.includes(agentType)) return 'Choisissez une typologie d’agent.';
  return { id, name: value('#pub-name'), description: value('#pub-description'), owner: value('#pub-owner'), version,
    status: 'published', review_status: 'pending', kind, local: true,
    technologies: value('#pub-technologies').split(',').map(t => t.trim()).filter(Boolean),
    category: value('#pub-category'),
    ...(profile ? { agent_profile: profile.path } : {}),
    source_path: `${kind}/${id}`, reviews: [], download: null,
    readme: readme?.content || value('#pub-description'), files: stored,
    ...(kind === 'applications' ? { gitlab_project_id: Number.isInteger(gitlab) && gitlab > 0 ? gitlab : 1,
      agent_type: agentType } : {}) };
}
const TOKEN_KEY = 'agent-hub-token';
function fiche(item) {
  const q = value => JSON.stringify(value);
  const lines = [`id: ${item.id}`, `name: ${q(item.name)}`, `description: ${q(item.description)}`, `owner: ${q(item.owner)}`,
    `version: ${item.version}`, `technologies: ${q(item.technologies)}`,
    'status: published', 'review_status: pending'];
  if (item.category) lines.push(`category: ${q(item.category)}`);
  if (item.agent_name) lines.push(`agent_name: ${q(item.agent_name)}`);
  if (item.agent_type) lines.push(`agent_type: ${q(item.agent_type)}`);
  if (item.agent_profile) lines.push(`agent_profile: ${item.agent_profile}`);
  if (item.kind === 'applications') {
    lines.push(`gitlab_project_id: ${item.gitlab_project_id}`);
  }
  return lines.join('\n') + '\n';
}
async function createPullRequest(item, token) {
  const [, owner, repo] = new URL(state.data.repository_url).pathname.split('/');
  const base = state.data.branch || 'main';
  const api = async (path, method = 'GET', body) => {
    const response = await fetch(`https://api.github.com/repos/${owner}/${repo}/${path}`, {
      method, body: body && JSON.stringify(body),
      headers: { Authorization: `Bearer ${token}`, Accept: 'application/vnd.github+json', 'Content-Type': 'application/json' }
    });
    const data = await response.json().catch(() => ({}));
    if (!response.ok) throw new Error(response.status === 401 || response.status === 403 || response.status === 404 ?
      'Jeton refusé ou droits insuffisants (contenu et pull requests en écriture).' : data.message || `GitHub HTTP ${response.status}`);
    return data;
  };
  const branch = `publication/${item.id}-${Date.now().toString(36)}`;
  const head = await api(`git/ref/heads/${encodeURIComponent(base)}`);
  const baseCommit = await api(`git/commits/${head.object.sha}`);
  const folder = item.kind === 'plugins' ? `plugins/${item.plugin_id}` : `${item.kind}/${item.id}`;
  const manifest = item.kind === 'solutions' ? 'solution.yaml' : 'application.yaml';
  const entries = (item.kind === 'plugins' ? item.files :
    [...item.files, { path: manifest, content: fiche(item), base64: b64(fiche(item)) }])
    .map(file => ({ path: `${folder}/${file.path}`, content: file.base64 || b64(file.content) }));
  if (item.kind === 'plugins') {
    if (!state.data.marketplace || !item.plugin_manifest) {
      throw new Error('Le catalogue ne contient pas les données nécessaires pour mettre à jour le marketplace.');
    }
    const marketplace = JSON.parse(JSON.stringify(state.data.marketplace));
    if (item.plugin_installable && item.status === 'published') {
      marketplace.plugins.push({
        name: item.plugin_manifest.name,
        description: item.plugin_manifest.description,
        version: item.plugin_manifest.version,
        source: `./plugins/${item.plugin_manifest.name}`,
        author: item.plugin_manifest.author,
      });
      marketplace.plugins.sort((a, b) => a.name < b.name ? -1 : a.name > b.name ? 1 : 0);
    }
    entries.push({ path: '.github/plugin/marketplace.json', content: b64(JSON.stringify(marketplace, null, 2) + '\n') });
  }
  // Un seul commit atomique : la CI ne voit jamais un package partiellement envoyé.
  const tree = [];
  for (const file of entries) {
    const blob = await api('git/blobs', 'POST', { content: file.content, encoding: 'base64' });
    tree.push({ path: file.path, mode: '100644', type: 'blob', sha: blob.sha });
  }
  const newTree = await api('git/trees', 'POST', { base_tree: baseCommit.tree.sha, tree });
  const commit = await api('git/commits', 'POST', {
    message: `Publier ${item.id} (${entries.length} fichiers)`, tree: newTree.sha, parents: [head.object.sha],
  });
  await api('git/refs', 'POST', { ref: `refs/heads/${branch}`, sha: commit.sha });
  const pr = await api('pulls', 'POST', {
    title: item.kind === 'plugins' ? `Proposer l’agent ${item.name}` : `Publier l’agent ${item.name}`,
    head: branch, base,
    body: item.kind === 'plugins' ?
      `Package proposé depuis la vitrine par ${item.owner}. L’arborescence originale est conservée sous source/ ; les composants compatibles sont copiés pour Copilot CLI. Les autres fichiers nécessitent une installation manuelle.\n\nVérifiez les références des fichiers adaptés, la typologie et le marketplace. Les hooks, scripts et configurations MCP nécessitent une revue renforcée avant fusion.` :
      `Contenu proposé depuis la vitrine par ${item.owner}.\n\nÀ relire avant fusion.`,
  });
  return pr.html_url;
}
$('#upload-button').onclick = () => {
  $('#publish-form').reset(); $('#pub-error').textContent = '';
  updateAgentTypeField();
  setUploadMode('file');
  updateSelectionSummary();
  $('#pub-token').value = window.localStorage.getItem(TOKEN_KEY) || '';
  $('#publish-dialog').showModal();
};
$('#close-publish').onclick = () => $('#publish-dialog').close();
$('#publish-form').addEventListener('submit', async event => {
  event.preventDefault();
  const submit = event.submitter;
  const token = $('#pub-token').value.trim();
  let result;
  try { result = await buildSubmission(); }
  catch (error) { result = error.message; }
  if (typeof result === 'string') { $('#pub-error').textContent = result; return; }
  if (!token) { $('#pub-error').textContent = 'Renseignez votre jeton GitHub pour créer la pull request.'; return; }
  submit.disabled = true; submit.textContent = 'Création de la pull request…';
  try { result.pr_url = await createPullRequest(result, token); }
  catch (error) { $('#pub-error').textContent = error.message; return; }
  finally { submit.disabled = false; submit.textContent = 'Créer la pull request'; }
  window.localStorage.setItem(TOKEN_KEY, token);
  if (result.kind !== 'plugins') {
    try { saveSubmissions([...localSubmissions(), result]); } catch { /* La pull request existe déjà. */ }
  }
  $('#publish-dialog').close();
  await load();
  if (result.kind !== 'plugins') {
    document.querySelector(`[data-kind="${result.kind === 'solutions' ? 'solutions' : 'agents'}"]`).click();
  }
  toast(result.kind === 'plugins' ?
    result.plugin_installable ?
      `Pull request créée pour « ${result.name} ». Le plugin sera visible après validation et fusion.` :
      `Pull request créée pour « ${result.name} ». Les fichiers seront disponibles en ZIP après validation et fusion.` :
    `Pull request créée pour « ${result.name} ».`);
  window.open(result.pr_url, '_blank', 'noopener');
});
async function start() {
  try { await load(); }
  catch (error) {
    $('#result-count').textContent = 'Catalogue indisponible';
    showMessage('Impossible de charger le catalogue', `${error.message} Construisez le site et ouvrez-le via un serveur HTTP.`, true);
  } finally { $('#catalog').setAttribute('aria-busy', 'false'); }
}
start();
