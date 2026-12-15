/* Fonctions de recherche testables sans interface. Aucun HTML fourni par les contenus. */
window.AgentCatalog = (() => {
  const agentTypes = ['Développement', 'Tests/QA', 'Architecture', 'Data', 'Sécurité'];
  const unclassifiedAgentType = 'À classifier';

  function searchText(item) {
    if (item._search === undefined) {
      const contents = (item.files || []).map(file => `${file.path} ${file.content || ''}`);
      Object.defineProperty(item, '_search', { value: [item.name, item.description, item.owner,
        String(item.gitlab_project_id || ''), ...item.technologies, item.readme || '', ...contents]
        .join(' ').toLocaleLowerCase('fr'), enumerable: false });
    }
    return item._search;
  }
  function filter(items, kind, query = '', classification = '') {
    const normalized = query.trim().toLocaleLowerCase('fr');
    return items.filter(item => {
      const itemClassification = kind === 'applications' ?
        (item.agent_type || unclassifiedAgentType) : item.category;
      return item.kind === kind && (!classification || itemClassification === classification) &&
        searchText(item).includes(normalized);
    });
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
  return { agentTypes, unclassifiedAgentType, filter, validate };
})();
