'use strict';

window.AgentAssistantCore = (() => {
  const labels = { agent: 'Agent', skill: 'Skill' };

  function buildBrief({ kind, objective, technologies = '', knowledge = '', context = '' }) {
    if (!Object.hasOwn(labels, kind)) {
      throw new Error('Choisissez un agent ou un skill.');
    }

    const goal = typeof objective === 'string' ? objective.trim() : '';
    if (goal.length < 10) {
      throw new Error('Décris ton besoin en au moins 10 caractères.');
    }

    const lines = [
      `# Brief de création — ${labels[kind]}`,
      '',
      '## Besoin à couvrir',
      goal,
      '',
      '## Technologies et outils',
      technologies.trim() || 'À préciser',
      '',
      '## Sources de connaissance à consulter',
      knowledge.trim() || 'À préciser',
      '',
      '## Contexte et limites',
      context.trim() || 'À préciser',
      '',
      '## Prochaine étape',
      'Faire relire ce brief, puis le transmettre à l’assistant de création.',
    ];
    return lines.join('\n');
  }

  return { buildBrief };
})();
