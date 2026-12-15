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
  const isAgent = state.kind === 'applications';
  const values = isAgent ? [...AgentCatalog.agentTypes] : [...new Set(
    state.data.items.filter(item => item.kind === state.kind).map(item => item.category))].sort();
  if (isAgent && state.data.items.some(item =>
    item.kind === state.kind && !item.agent_type)) values.push(AgentCatalog.unclassifiedAgentType);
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
function updateAgentTypeField() {
  const required = $('#pub-kind').value === 'applications';
  $('#pub-agent-type-field').hidden = !required;
  $('#pub-agent-type').required = required;
}
$('#pub-kind').addEventListener('change', updateAgentTypeField);
updateAgentTypeField();
function render() {
  if (!state.data) return;
  const items = AgentCatalog.filter(state.data.items, state.kind, $('#search').value, $('#classification').value);
  $('#catalog').replaceChildren();
  $('#message').hidden = true;
  $('#result-count').textContent = `${items.length} ${state.kind === 'solutions' ? 'solution(s)' : 'agent(s)'}`;
  if (!items.length) {
    const total = state.data.items.filter(item => item.kind === state.kind).length;
    showMessage(total ? 'Aucun résultat' : 'Le catalogue est prêt à accueillir vos contenus', total ?
      'Essayez une autre recherche ou catégorie.' :
      `Ajoutez un dossier valide sous ${state.kind}/ dans GitHub, puis fusionnez-le sur main. Le catalogue sera mis à jour lors de la publication.`);
  }
  for (const item of items) {
    const card = node('article', 'card');
    const top = node('div', 'card-top');
    top.append(node('span', 'icon', state.kind === 'solutions' ? '◇' : '▧'),
      node('span', 'badge', state.kind === 'solutions' ? 'Solution partageable' : (item.agent_type || AgentCatalog.unclassifiedAgentType)));
    const tags = node('div', 'tags');
    item.technologies.forEach(technology => tags.append(node('span', 'tag', technology)));
    const badge = statusBadge(item);
    if (badge) top.append(badge);
    const mean = average(item);
    if (mean !== null) top.append(node('span', 'stars', `${stars(Math.round(mean))} ${mean.toFixed(1)}`));
    const bottom = node('div', 'card-bottom');
    const owner = node('span', 'owner', `${item.owner} · v${item.version}`);
    const button = node('button', '', state.kind === 'solutions' ? 'Découvrir la solution ↗' : 'Découvrir l’agent ↗');
    button.onclick = () => openDetail(item);
    bottom.append(owner, button);
    card.append(top, node('h2', '', item.name), node('p', '', item.description), tags, bottom);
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
    `AGENT · ${item.agent_type || AgentCatalog.unclassifiedAgentType}`;
  $('#detail-title').textContent = item.name;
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
  showFile(Math.max(0, item.files.findIndex(file => file.path === item.agent_profile)));
  $('#detail-dialog').showModal();
}
$('#search').addEventListener('input', render);
$('#classification').addEventListener('change', render);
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
  state.data.items.push(...localSubmissions());
  document.title = state.data.title || 'Agent Hub';
  for (const kind of ['solutions', 'applications']) {
    $(`#${kind}-count`).textContent = state.data.items.filter(item => item.kind === kind).length;
  }
  $('#audience').textContent = state.data.audience === 'public' ? 'Catalogue public' : 'Catalogue interne · accès à contrôler';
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
function saveSubmissions(list) { window.localStorage.setItem(SUBMISSIONS_KEY, JSON.stringify(list)); }
function readFile(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve({ path: file.name.endsWith('.agent.md') ? `.github/agents/${file.name}` : file.name, content: String(reader.result), size: file.size });
    reader.onerror = () => reject(new Error(`Lecture impossible : ${file.name}`));
    reader.readAsText(file);
  });
}
async function buildSubmission() {
  const value = id => $(id).value.trim();
  const id = value('#pub-name').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  const version = value('#pub-version') || '0.1.0';
  const files = [...$('#pub-files').files];
  if (!['#pub-name', '#pub-description', '#pub-owner', '#pub-category'].every(field => value(field))) return 'Renseignez le nom, la description, le propriétaire et la catégorie.';
  if (!/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(id)) return 'Le nom doit commencer par une lettre.';
  if (!/^\d+\.\d+\.\d+$/.test(version)) return 'Version attendue : MAJEUR.MINEUR.CORRECTIF.';
  if (state.data.items.some(item => item.id === id)) return `Un agent « ${id} » existe déjà.`;
  if (!files.length) return 'Ajoutez au moins le fichier de l’agent (.agent.md).';
  if (files.some(file => file.size > 200 * 1024)) return 'Chaque fichier doit faire moins de 200 Ko.';
  const stored = await Promise.all(files.map(readFile));
  const readme = stored.find(file => /readme\.md$/i.test(file.path));
  const profile = stored.find(file => file.path.endsWith('.agent.md'));
  const gitlab = Number(value('#pub-gitlab'));
  const kind = $('#pub-kind').value;
  const agentType = value('#pub-agent-type');
  if (kind === 'applications' && !AgentCatalog.agentTypes.includes(agentType)) return 'Choisissez une typologie d’agent.';
  return { id, name: value('#pub-name'), description: value('#pub-description'), owner: value('#pub-owner'), version,
    visibility: 'public', category: value('#pub-category'), status: 'published', review_status: 'pending', kind, local: true,
    technologies: value('#pub-technologies').split(',').map(t => t.trim()).filter(Boolean),
    agent_profile: profile?.path || stored[0].path, source_path: `${kind}/${id}`, reviews: [], download: null,
    readme: readme?.content || value('#pub-description'), files: stored,
    ...(kind === 'applications' ? { gitlab_project_id: Number.isInteger(gitlab) && gitlab > 0 ? gitlab : 1,
      agent_type: agentType } : {}) };
}
const TOKEN_KEY = 'agent-hub-token';
const b64 = text => btoa(String.fromCharCode(...new TextEncoder().encode(text)));
function fiche(item) {
  const q = value => JSON.stringify(value);
  const lines = [`id: ${item.id}`, `name: ${q(item.name)}`, `description: ${q(item.description)}`, `owner: ${q(item.owner)}`,
    `version: ${item.version}`, 'visibility: public', `category: ${q(item.category)}`, `technologies: ${q(item.technologies)}`,
    `agent_profile: ${item.agent_profile}`, 'status: published', 'review_status: pending'];
  if (item.kind === 'applications') {
    lines.push(`agent_type: ${q(item.agent_type)}`, `gitlab_project_id: ${item.gitlab_project_id}`);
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
  await api('git/refs', 'POST', { ref: `refs/heads/${branch}`, sha: head.object.sha });
  const folder = `${item.kind}/${item.id}`;
  const entries = [...item.files, { path: item.kind === 'solutions' ? 'solution.yaml' : 'application.yaml', content: fiche(item) }];
  for (const file of entries) {
    await api(`contents/${folder}/${file.path.split('/').map(encodeURIComponent).join('/')}`, 'PUT',
      { message: `Publier ${item.id} : ${file.path}`, content: b64(file.content), branch });
  }
  const pr = await api('pulls', 'POST', { title: `Publier l’agent ${item.name}`, head: branch, base,
    body: `Agent proposé depuis la vitrine par ${item.owner}.\n\nStatut : en attente de revue. À relire avant fusion.` });
  return pr.html_url;
}
$('#upload-button').onclick = () => {
  $('#publish-form').reset(); $('#pub-error').textContent = '';
  updateAgentTypeField();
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
  finally { submit.disabled = false; submit.textContent = 'Publier'; }
  window.localStorage.setItem(TOKEN_KEY, token);
  try { saveSubmissions([...localSubmissions(), result]); } catch { /* La pull request existe déjà. */ }
  $('#publish-dialog').close();
  await load();
  state.kind = result.kind;
  render();
  toast(`Pull request créée pour « ${result.name} ».`);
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
