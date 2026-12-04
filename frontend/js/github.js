/* Dépôt et avis via l'API GitHub, directement depuis le navigateur. Le jeton reste dans sessionStorage. */
window.AgentGitHub = (() => {
  const API = 'https://api.github.com';
  const TOKEN_KEY = 'agent-factory-token';
  const SEMVER = /^\d+\.\d+\.\d+$/;

  function parseRepository(url) {
    const match = /^https:\/\/github\.com\/([A-Za-z0-9_.-]+)\/([A-Za-z0-9_.-]+)$/.exec(url || '');
    return match ? `${match[1]}/${match[2]}` : null;
  }
  function slug(name) { return name.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, ''); }
  function toBase64(text) {
    const bytes = new TextEncoder().encode(text);
    let binary = '';
    bytes.forEach(byte => { binary += String.fromCharCode(byte); });
    return btoa(binary);
  }
  function yamlString(value) { return JSON.stringify(String(value)); }

  // files : [{path, content (base64)}] ; retourne {id, folder, files:[{path, content}]}
  function buildSubmission(form, files) {
    const name = String(form.name || '').trim();
    const id = slug(name);
    const version = String(form.version || '').trim() || '0.1.0';
    for (const key of ['name', 'description', 'owner', 'category']) {
      if (!String(form[key] || '').trim()) throw new Error(`Champ obligatoire manquant : ${key}`);
    }
    if (!/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(id)) throw new Error('Le nom doit commencer par une lettre.');
    if (!SEMVER.test(version)) throw new Error('Version attendue : MAJEUR.MINEUR.CORRECTIF.');
    if (!['solutions', 'applications'].includes(form.kind)) throw new Error('Type invalide.');
    const kept = new Map();
    for (const file of files) {
      const path = file.path.replaceAll('\\', '/').replace(/^\/+/, '');
      if (!path || path.split('/').some(part => part === '..' || part === '')) throw new Error(`Chemin invalide : ${file.path}`);
      kept.set(path, file.content);
    }
    if (!kept.size) throw new Error('Ajoutez au moins un fichier *.agent.md.');
    let profile = [...kept.keys()].find(p => /^\.github\/agents\/[^/]+\.agent\.md$/.test(p));
    if (!profile) {
      const loose = [...kept.keys()].find(p => p.endsWith('.agent.md'));
      if (!loose) throw new Error('Un profil *.agent.md est obligatoire.');
      profile = `.github/agents/${loose.split('/').pop()}`;
      kept.set(profile, kept.get(loose));
      kept.delete(loose);
    }
    if (!kept.has('README.md')) kept.set('README.md', toBase64(`# ${name}\n\n${String(form.description).trim()}\n`));
    const technologies = String(form.technologies || '').split(',').map(t => t.trim()).filter(Boolean);
    const gitlab = Number(form.gitlab_project_id);
    const lines = [`id: ${id}`, `name: ${yamlString(name)}`, `description: ${yamlString(String(form.description).trim())}`,
      `owner: ${yamlString(String(form.owner).trim())}`, `version: ${version}`, 'visibility: public',
      `category: ${yamlString(String(form.category).trim())}`, `technologies: ${JSON.stringify(technologies)}`,
      `agent_profile: ${profile}`, 'status: published', 'review_status: pending'];
    if (form.kind === 'applications') lines.push(`gitlab_project_id: ${Number.isInteger(gitlab) && gitlab > 0 ? gitlab : 1}`);
    const metaName = form.kind === 'solutions' ? 'solution.yaml' : 'application.yaml';
    kept.set(metaName, toBase64(lines.join('\n') + '\n'));
    const folder = `${form.kind}/${id}`;
    return { id, folder, files: [...kept].map(([path, content]) => ({ path: `${folder}/${path}`, content })) };
  }

  const token = () => window.sessionStorage.getItem(TOKEN_KEY);
  async function call(path, options = {}) {
    const response = await fetch(API + path, {
      ...options,
      headers: { Accept: 'application/vnd.github+json', Authorization: `Bearer ${token()}`,
        'Content-Type': 'application/json' }
    });
    const body = await response.json().catch(() => ({}));
    if (!response.ok) {
      const hint = response.status === 401 ? 'Jeton invalide ou expiré.' :
        response.status === 403 || response.status === 404 ? 'Droits insuffisants sur le dépôt (permission « Contents : écriture » requise).' : '';
      throw new Error(`${hint} ${body.message || `HTTP ${response.status}`}`.trim());
    }
    return body;
  }

  async function connect(value) {
    window.sessionStorage.setItem(TOKEN_KEY, value.trim());
    try { return (await call('/user')).login; }
    catch (error) { window.sessionStorage.removeItem(TOKEN_KEY); throw error; }
  }
  async function currentUser() { return token() ? (await call('/user').catch(() => null))?.login || null : null; }
  function disconnect() { window.sessionStorage.removeItem(TOKEN_KEY); }

  async function commitFiles(repo, branch, files, message) {
    const ref = await call(`/repos/${repo}/git/ref/heads/${branch}`);
    const base = await call(`/repos/${repo}/git/commits/${ref.object.sha}`);
    const tree = [];
    for (const file of files) {
      const blob = await call(`/repos/${repo}/git/blobs`, { method: 'POST',
        body: JSON.stringify({ content: file.content, encoding: 'base64' }) });
      tree.push({ path: file.path, mode: '100644', type: 'blob', sha: blob.sha });
    }
    const created = await call(`/repos/${repo}/git/trees`, { method: 'POST',
      body: JSON.stringify({ base_tree: base.tree.sha, tree }) });
    const commit = await call(`/repos/${repo}/git/commits`, { method: 'POST',
      body: JSON.stringify({ message, tree: created.sha, parents: [ref.object.sha] }) });
    await call(`/repos/${repo}/git/refs/heads/${branch}`, { method: 'PATCH', body: JSON.stringify({ sha: commit.sha }) });
    return commit.sha;
  }

  async function addReview(repo, branch, itemId, login, review) {
    const stamp = new Date().toISOString().replace(/[:.]/g, '-');
    const payload = { author: login, rating: review.rating, verdict: review.verdict || null,
      comment: review.comment, date: new Date().toISOString() };
    return call(`/repos/${repo}/contents/reviews/${itemId}/${stamp}-${login}.json`, { method: 'PUT',
      body: JSON.stringify({ message: `Avis sur ${itemId} par ${login}`, branch, content: toBase64(JSON.stringify(payload, null, 2)) }) });
  }

  return { parseRepository, slug, buildSubmission, connect, currentUser, disconnect, commitFiles, addReview, hasToken: () => Boolean(token()) };
})();
