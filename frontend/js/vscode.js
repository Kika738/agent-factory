/* Un lien VS Code ouvre une ressource, pas une exécution automatique de Copilot. */
window.AgentVSCode = (() => {
  function cloneLink(repositoryURL) {
    if (!/^https:\/\/github\.com\/[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/.test(repositoryURL || '')) return null;
    return 'vscode://vscode.git/clone?url=' + encodeURIComponent(repositoryURL + '.git');
  }
  function localLinks(input, profile) {
    const path = input.trim().replaceAll('\\', '/').replace(/\/+$/, '');
    if (!path || (!/^[A-Za-z]:\//.test(path) && !path.startsWith('/')) || path.startsWith('//') ||
        /[\r\n?#]/.test(path) || path.split('/').includes('..')) return null;
    if (profile != null && !/^\.github\/agents\/[a-zA-Z0-9_.-]+\.agent\.md$/.test(profile)) return null;
    const encodePath = value => value.split('/').map((part, index) =>
      index === 0 && /^[A-Za-z]:$/.test(part) ? part : encodeURIComponent(part)).join('/');
    return {
      folder: 'vscode://file/' + encodePath(path) + '/',
      file: profile == null ? null : 'vscode://file/' + encodePath(path + '/' + profile)
    };
  }
  return { cloneLink, localLinks };
})();
