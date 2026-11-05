/* Fonctions de recherche testables sans interface. Aucun HTML fourni par les contenus. */
window.AgentCatalog = (() => {
  function filter(items, kind, query = '', category = '') {
    const normalized = query.trim().toLocaleLowerCase('fr');
    return items.filter(item => item.kind === kind && (!category || item.category === category) &&
      [item.name, item.description, item.owner, String(item.gitlab_project_id || ''), ...item.technologies]
        .join(' ').toLocaleLowerCase('fr').includes(normalized));
  }
  function validate(payload) {
    if (!payload || !Array.isArray(payload.items)) throw new Error('Format du catalogue invalide.');
    for (const item of payload.items) {
      if (!['solutions', 'applications'].includes(item.kind) || typeof item.id !== 'string' ||
          !Array.isArray(item.files) || !Array.isArray(item.technologies) ||
          typeof item.name !== 'string' || typeof item.readme !== 'string' ||
          typeof item.download !== 'string' || !/^downloads\/[a-z0-9.-]+\.zip$/.test(item.download)) {
        throw new Error('Une fiche du catalogue est invalide.');
      }
    }
    return payload;
  }
  return { filter, validate };
})();
