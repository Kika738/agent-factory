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
  const select = $('#category');
  select.replaceChildren(new Option('Toutes les catégories', ''));
  [...new Set(state.data.items.filter(item => item.kind === state.kind).map(item => item.category))]
    .sort().forEach(category => select.add(new Option(category, category)));
}
function stars(rating) { return '★'.repeat(rating) + '☆'.repeat(5 - rating); }
function average(item) {
  const rated = (item.reviews || []).filter(review => review.rating);
  return rated.length ? rated.reduce((sum, review) => sum + review.rating, 0) / rated.length : null;
}
function statusBadge(item) {
  if (!state.repo || !item.review_status) return null;
  const label = item.review_status === 'published' ? 'Publié' : state.data.status_labels[item.review_status];
  return node('span', `status status-${item.review_status}`, label);
}
function renderReviews(item) {
  const section = $('#review-section');
  section.hidden = !state.repo;
  if (!state.repo) return;
  const reviews = item.reviews || [];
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
  $('#review-verdict').hidden = !isExpert();
  $('#review-error').textContent = state.login ? '' : 'Connectez-vous à GitHub pour publier un avis.';
}
function render() {
  if (!state.data) return;
  const items = AgentCatalog.filter(state.data.items, state.kind, $('#search').value, $('#category').value);
  $('#catalog').replaceChildren();
  $('#message').hidden = true;
  $('#result-count').textContent = `${items.length} ${state.kind === 'solutions' ? 'solution(s)' : 'application(s)'}`;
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
      node('span', 'badge', state.kind === 'solutions' ? 'Solution partageable' : 'Agent d’application'));
    const tags = node('div', 'tags');
    item.technologies.forEach(technology => tags.append(node('span', 'tag', technology)));
    const badge = statusBadge(item);
    if (badge) top.append(badge);
    const mean = average(item);
    if (mean !== null) top.append(node('span', 'stars', `${stars(Math.round(mean))} ${mean.toFixed(1)}`));
    const bottom = node('div', 'card-bottom');
    const owner = node('span', 'owner', `${item.owner} · v${item.version}`);
    const button = node('button', '', state.kind === 'solutions' ? 'Découvrir la solution ↗' : 'Découvrir l’application ↗');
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
  $('#detail-kind').textContent = item.kind === 'solutions' ? 'SOLUTION PARTAGEABLE' : 'APPLICATION';
  $('#detail-title').textContent = item.name;
  $('#detail-description').textContent = item.description;
  $('#detail-metadata').textContent = `${item.owner} · Version ${item.version} · ${item.files.length} fichiers` +
    (item.kind === 'applications' ? ` · Projet GitLab #${item.gitlab_project_id}` : '');
  $('#readme').textContent = item.readme;
  $('#detail-warning')?.remove();
  if (state.repo && item.review_status === 'pending') {
    const warning = node('p', 'warning', 'Agent non vérifié : en attente de revue par un expert. Relisez ses instructions avant de l’utiliser.');
    warning.id = 'detail-warning';
    $('#detail-metadata').after(warning);
  }
  renderReviews(item);
  $('#download').href = item.download;
  $('#download').download = item.download.split('/').pop();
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
$('#category').addEventListener('change', render);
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
  document.title = state.data.title || 'Agent Factory';
  for (const kind of ['solutions', 'applications']) {
    $(`#${kind}-count`).textContent = state.data.items.filter(item => item.kind === kind).length;
  }
  state.repo = AgentGitHub.parseRepository(state.data.repository_url);
  state.login = state.login ?? await AgentGitHub.currentUser();
  $('#audience').textContent = state.data.audience === 'public' ? 'Catalogue public' : 'Catalogue interne · accès à contrôler';
  $('#upload-button').hidden = $('#connect-button').hidden = !state.repo;
  updateConnection();
  const category = $('#category').value;
  categories();
  $('#category').value = category;
  render();
}
function isExpert() { return Boolean(state.login && (state.data.experts || []).includes(state.login)); }
function updateConnection() {
  $('#connect-button').textContent = state.login ? `Connecté : ${state.login} · Déconnexion` : 'Se connecter à GitHub';
  $('#review-verdict').hidden = !isExpert();
}
async function requireLogin() {
  if (state.login) return true;
  $('#connect-error').textContent = '';
  $('#connect-dialog').showModal();
  return false;
}
function readFiles(inputs) {
  const files = [...inputs].flatMap(input => [...input.files]);
  return Promise.all(files.map(file => new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const relative = file.webkitRelativePath ? file.webkitRelativePath.split('/').slice(1).join('/') : file.name;
      resolve({ path: relative, content: reader.result.split(',')[1] || '' });
    };
    reader.onerror = () => reject(new Error(`Lecture impossible : ${file.name}`));
    reader.readAsDataURL(file);
  })));
}
$('#upload-button').onclick = async () => { if (await requireLogin()) $('#upload-dialog').showModal(); };
$('#close-upload').onclick = () => $('#upload-dialog').close();
$('#connect-button').onclick = () => {
  if (state.login) { AgentGitHub.disconnect(); state.login = null; updateConnection(); toast('Déconnecté.'); }
  else requireLogin();
};
$('#close-connect').onclick = () => $('#connect-dialog').close();
$('#connect-form').onsubmit = async event => {
  event.preventDefault();
  try {
    state.login = await AgentGitHub.connect($('#connect-token').value);
    $('#connect-token').value = '';
    $('#connect-dialog').close();
    updateConnection();
    renderReviews(state.selected || { reviews: [] });
    toast(`Connecté en tant que ${state.login}.`);
  } catch (error) { $('#connect-error').textContent = error.message; }
};
$('#upload-form').onsubmit = async event => {
  event.preventDefault();
  $('#upload-error').textContent = '';
  const submit = $('#upload-form button[type=submit]');
  submit.disabled = true;
  try {
    const files = await readFiles([$('#up-files'), $('#up-files-single')]);
    const submission = AgentGitHub.buildSubmission({
      kind: $('#up-kind').value, name: $('#up-name').value, description: $('#up-description').value,
      owner: $('#up-owner').value, category: $('#up-category').value, technologies: $('#up-technologies').value,
      version: $('#up-version').value, gitlab_project_id: $('#up-gitlab').value
    }, files);
    if (state.data.items.some(item => item.id === submission.id)) throw new Error(`Un agent « ${submission.id} » existe déjà.`);
    await AgentGitHub.commitFiles(state.repo, state.data.branch || 'main', submission.files, `Dépôt de l’agent ${submission.id}`);
    $('#upload-form').reset();
    $('#upload-dialog').close();
    toast(`Agent « ${submission.id} » déposé. Il apparaîtra en attente de revue après la publication du site (1 à 2 min).`);
  } catch (error) { $('#upload-error').textContent = error.message; }
  finally { submit.disabled = false; }
};
$('#review-form').onsubmit = async event => {
  event.preventDefault();
  $('#review-error').textContent = '';
  if (!(await requireLogin())) return;
  const review = { rating: $('#review-rating').value ? Number($('#review-rating').value) : null,
    verdict: isExpert() ? $('#review-verdict').value : '', comment: $('#review-comment').value.trim() };
  if (!review.rating && !review.comment && !review.verdict) { $('#review-error').textContent = 'Ajoutez une note, un commentaire ou un verdict.'; return; }
  try {
    await AgentGitHub.addReview(state.repo, state.data.branch || 'main', state.selected.id, state.login, review);
    state.selected.reviews = [...(state.selected.reviews || []), { author: state.login, expert: isExpert(), ...review,
      verdict: review.verdict || null }];
    $('#review-rating').value = $('#review-verdict').value = $('#review-comment').value = '';
    renderReviews(state.selected);
    toast('Avis enregistré. Le statut et la moyenne seront mis à jour à la prochaine publication du site.');
  } catch (error) { $('#review-error').textContent = error.message; }
};
async function start() {
  try { await load(); }
  catch (error) {
    $('#result-count').textContent = 'Catalogue indisponible';
    showMessage('Impossible de charger le catalogue', `${error.message} Construisez le site et ouvrez-le via un serveur HTTP.`, true);
  } finally { $('#catalog').setAttribute('aria-busy', 'false'); }
}
start();
