const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const context = { window: {} };
for (const name of ['catalog', 'vscode', 'assistant-core']) {
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../frontend/js', name + '.js'), 'utf8'), context);
}
const { AgentVSCode: vscode, AgentCatalog: catalog } = context.window;
const assistant = context.window.AgentAssistantCore;
assert.match(assistant.buildBrief({kind:'agent', objective:'Analyser les erreurs de l’application',
  knowledge:'Runbook applicatif'}), /Sources de connaissance à consulter\nRunbook applicatif/);
assert.match(assistant.buildBrief({kind:'skill', objective:'Générer des tests unitaires'}), /Brief de création — Skill/);
assert.throws(() => assistant.buildBrief({kind:'agent', objective:'court'}), /au moins 10 caractères/);
assert.throws(() => assistant.buildBrief({kind:'unknown', objective:'Besoin valide assez long'}), /Choisissez un agent ou un skill/);
assert.equal(vscode.cloneLink(''), null);
assert.equal(vscode.cloneLink('https://token@github.com/org/repo'), null);
assert.equal(vscode.cloneLink('https://github.com/org/repo'),
  'vscode://vscode.git/clone?url=https%3A%2F%2Fgithub.com%2Forg%2Frepo.git');
const profile = '.github/agents/example.agent.md';
assert.equal(vscode.localLinks('C:\\Users\\Jean Dupont\\demo', profile).file,
  'vscode://file/C:/Users/Jean%20Dupont/demo/.github/agents/example.agent.md');
assert.equal(vscode.localLinks('C:\\Users\\Jean Dupont\\demo').file, null);
assert.equal(vscode.localLinks('C:\\Users\\Jean Dupont\\demo').folder,
  'vscode://file/C:/Users/Jean%20Dupont/demo/');
assert.equal(vscode.localLinks('/Users/test/demo/', profile).folder, 'vscode://file//Users/test/demo/');
for (const input of ['', 'demo', 'https://example.com', '/tmp/../secrets']) {
  assert.equal(vscode.localLinks(input, profile), null);
}
assert.equal(vscode.localLinks('/tmp/demo', '../outside.md'), null);
const items = [{kind:'solutions', name:'Migration SOAP', description:'Description', owner:'Équipe A',
  technologies:['Java'], category:'Migration'}, {kind:'applications', name:'Orders', agent_name:'Order assistant', description:'Description',
  owner:'Équipe B', technologies:['Python'], category:'Application', agent_type:'Développement', gitlab_project_id:42}];
assert.equal(catalog.filter(items, 'solutions', 'java').length, 1);
assert.equal(catalog.filter(items, 'applications', '42').length, 1);
assert.equal(catalog.filter(items, 'solutions', '', 'Application').length, 0);
assert.equal(catalog.filter(items, 'agents', '', 'Développement').length, 1);
assert.equal(catalog.filter(items, 'agents', '', 'Application').length, 0);
assert.equal(catalog.filter([{...items[1], agent_type: undefined}], 'agents', '', 'À classifier').length, 0);
const packageItem = {...items[1], kind:'agents', id:'skill-package', name:'Skill package',
  agent_type:'Tests/QA', plugin_id:'skill-package'};
assert.equal(catalog.filter([items[1], packageItem], 'agents').length, 2);
assert.equal(catalog.filter([items[1], packageItem], 'agents', '', 'Tests/QA').length, 1);
assert.equal(catalog.filter([{...items[1], agent_name:undefined}], 'agents').length, 0);
const typologies = catalog.typologyGroups([items[1], packageItem]);
assert.equal(typologies.find(group => group.type === 'Développement').count, 1);
assert.equal(typologies.find(group => group.type === 'Tests/QA').count, 1);
assert.equal(typologies[0].name, undefined);
assert.equal(catalog.typologyGroups([items[1], packageItem], 'skill package').find(
  group => group.type === 'Tests/QA').count, 1);
assert.equal(catalog.normalizePackagePath('tests-unitaires/.github/skills/verify/SKILL.md', 'SKILL.md'),
  '.github/skills/verify/SKILL.md');
assert.equal(catalog.normalizePackagePath('.github/instructions/review.instructions.md', 'review.instructions.md'),
  '.github/instructions/review.instructions.md');
assert.equal(catalog.normalizePackagePath('pkg/.github/AGENTS.md', 'AGENTS.md'), '.github/AGENTS.md');
assert.equal(catalog.normalizePackagePath('plugin/skills/verify/SKILL.md', 'SKILL.md'),
  'skills/verify/SKILL.md');
assert.equal(catalog.normalizePackagePath('plugin/com.github.copilot/agents/reviewer.agent.md', 'reviewer.agent.md'),
  'com.github.copilot/agents/reviewer.agent.md');
assert.equal(catalog.normalizePackagePath('plugin/plugin.json', 'plugin.json'), 'plugin.json');
assert.equal(catalog.normalizePackagePath('', 'legacy.agent.md'), '.github/agents/legacy.agent.md');
assert.throws(() => catalog.normalizePackagePath('pkg/.github/workflows/check.yml', 'check.yml'), /\.github\/workflows/);
assert.throws(() => catalog.normalizePackagePath('pkg/.github/skills/../../outside.md', 'outside.md'), /invalide/);
assert.throws(() => catalog.normalizePackagePath('.github/agents/notes.txt', 'notes.txt'), /se terminer par \.agent\.md/);
assert.equal(catalog.isPackageContentPath('.github/skills/verify/SKILL.md'), true);
assert.equal(catalog.isPackageContentPath('.github/AGENTS.md'), true);
assert.equal(catalog.isPackageContentPath('skills/verify/SKILL.md'), true);
assert.equal(catalog.isPackageContentPath('com.github.copilot/agents/reviewer.agent.md'), true);
assert.doesNotThrow(() => catalog.validatePackageFiles([
  {path:'.github/skills/verify/SKILL.md'}, {path:'.github/skills/verify/references/checklist.md'}]));
assert.throws(() => catalog.validatePackageFiles([{path:'.github/skills/verify/references/checklist.md'}]), /SKILL\.md/);
assert.doesNotThrow(() => catalog.validatePackageFiles([
  {path:'skills/verify/SKILL.md'}, {path:'skills/verify/references/checklist.md'}]));
const pluginFiles = [
  {path:'plugin.json', content:JSON.stringify({$schema:'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
    name:'review-tools', description:'Review helpers', version:'1.0.0', author:{name:'Platform'}})},
  {path:'agenthub.json', content:JSON.stringify({status:'published', agents:[],
    agent_type:'Tests/QA'})},
  {path:'README.md', content:'# Review tools'},
  {path:'skills/review/SKILL.md', content:'---\nname: review\ndescription: Review changes.\n---\n'},
];
assert.equal(catalog.validatePluginPackage(pluginFiles).plugin.name, 'review-tools');
const legacyPluginFiles = [...pluginFiles];
legacyPluginFiles[1] = {path:'agenthub.json', content:JSON.stringify({status:'published', visibility:'private',
  agents:[], agent_type:'Tests/QA'})};
assert.equal(catalog.validatePluginPackage(legacyPluginFiles).plugin.name, 'review-tools');
assert.throws(() => catalog.validatePluginPackage(pluginFiles.slice(0, 3)), /Ajoutez au moins/);
const profilePath = 'com.github.copilot/agents/reviewer.agent.md';
const agentPluginFiles = [...pluginFiles,
  {path:profilePath, content:'---\nname: Reviewer\ndescription: Review changes.\n---\n'}];
agentPluginFiles[1] = {path:'agenthub.json', content:JSON.stringify({status:'published', visibility:'public',
  agents:[{profile:profilePath, agent_type:'Sécurité'}]})};
assert.equal(catalog.validatePluginPackage(agentPluginFiles).metadata.agents[0].profile, profilePath);
assert.throws(() => catalog.validatePluginPackage([...agentPluginFiles, agentPluginFiles[3]]), /dupliqué/);
assert.throws(() => catalog.validatePluginPackage([...pluginFiles, {path:'.github/workflows/check.yml', content:''}]),
  /\.github\/workflows/);
const generatedAgentPlugin = catalog.createAgentPlugin({
  fileName:'build-from-spec.agent.md',
  content:'---\nname: "Build from Spec"\ndescription: >-\n  Turns a project specification into a practical plan.\n---\n\nCreate the plan.',
  agentType:'Architecture', author:'Agent Hub',
});
assert.equal(generatedAgentPlugin.plugin.name, 'build-from-spec');
assert.equal(Object.hasOwn(generatedAgentPlugin.metadata, 'visibility'), false);
assert.equal(generatedAgentPlugin.metadata.agents[0].profile,
  'com.github.copilot/agents/build-from-spec.agent.md');
assert.equal(generatedAgentPlugin.files.find(file => file.path === 'README.md').content,
  '# Build from Spec\n\nTurns a project specification into a practical plan.\n');
assert.equal(catalog.validatePluginPackage(generatedAgentPlugin.files).plugin.name, 'build-from-spec');
assert.throws(() => catalog.createAgentPlugin({
  fileName:'build-from-spec.prompt.md', content:'prompt', agentType:'Architecture', author:'Agent Hub',
}), /\.agent\.md/);
assert.throws(() => catalog.createAgentPlugin({
  fileName:'agent.agent.md', content:'Instructions without frontmatter',
  agentType:'Architecture', author:'Agent Hub',
}), /frontmatter YAML/);
const folderFiles = [
  {path:'README.md', content:'# Documentation originale\n'},
  {path:'.github/agents/reviewer.agent.md', content:'---\nname: Reviewer\ndescription: Review changes.\n---\n'},
  {path:'.github/skills/review/SKILL.md', content:'---\nname: review\ndescription: Reviews.\n---\n'},
  {path:'.github/skills/review/references/checklist.txt', content:null, base64:'AAEC'},
  {path:'.github/prompts/review.prompt.md', content:'Review this.'},
];
const folderPlugin = catalog.createAgentFolderPlugin({files:folderFiles, name:'Review', description:'Review package',
  agentType:'Tests/QA', author:'Team'});
assert.equal(folderPlugin.installable, true);
assert.equal(Object.hasOwn(folderPlugin.metadata, 'visibility'), false);
assert.equal(folderPlugin.readme, '# Documentation originale\n');
assert.ok(folderPlugin.files.find(file => file.path === 'CHANGELOG.md').content.includes(folderPlugin.plugin.version));
assert.equal(folderPlugin.files.find(file => file.path === 'source/.github/prompts/review.prompt.md').content, 'Review this.');
assert.equal(folderPlugin.files.find(file => file.path === 'skills/review/references/checklist.txt').base64, 'AAEC');
assert.equal(folderPlugin.files.find(file => file.path === 'com.github.copilot/agents/reviewer.agent.md').content,
  folderFiles[1].content);
const manualPlugin = catalog.createAgentFolderPlugin({files:[folderFiles[0], folderFiles[4]], name:'Manual',
  description:'Manual files', agentType:'Tests/QA', author:'Team'});
assert.equal(manualPlugin.installable, false);
assert.equal(manualPlugin.metadata.agent_type, 'Tests/QA');
assert.throws(() => catalog.normalizeAgentFolderPath('package/.github/workflows/build.yml'), /workflows/);
const nestedPlugin = catalog.createAgentFolderPlugin({files:[
  {path:'agentic_migration_gatape/.github/AGENTS.md', content:'Instructions'},
  {path:'agentic_migration_gatape/README.md', content:'# Documentation'},
  {path:'agentic_migration_gatape/.github/agents/a.agent.md', content:folderFiles[1].content},
  {path:'other/asset.bin', content:null, base64:'AAEC'},
  {path:'plugin.json', content:'original manifest'},
], name:'Nested', description:'Nested package', agentType:'Tests/QA', author:'Team'});
assert.equal(nestedPlugin.readme, '# Documentation');
assert.equal(nestedPlugin.metadata.readme, 'source/agentic_migration_gatape/README.md');
assert.equal(nestedPlugin.files.find(f => f.path === 'source/agentic_migration_gatape/.github/AGENTS.md').content, 'Instructions');
assert.equal(nestedPlugin.files.find(f => f.path === 'source/plugin.json').content, 'original manifest');
assert.equal(nestedPlugin.files.find(f => f.path === 'source/other/asset.bin').base64, 'AAEC');
assert.equal(nestedPlugin.installable, true);
const skillOnlyPlugin = catalog.createSkillPlugin({
  fileName: 'mon-skill.md',
  content: '# Mon skill\n\nVérifier les tests unitaires.',
  name: 'Mon Skill',
  description: 'Aide à vérifier les tests unitaires.',
  agentType: 'Tests/QA',
  author: 'Agent Hub',
});
assert.equal(skillOnlyPlugin.plugin.name, 'mon-skill');
assert.equal(skillOnlyPlugin.installable, true);
assert.equal(skillOnlyPlugin.metadata.agent_type, 'Tests/QA');
assert.match(skillOnlyPlugin.files.find(f => f.path === 'skills/mon-skill/SKILL.md').content,
  /^---\nname: mon-skill\ndescription: "Aide à vérifier les tests unitaires\."\n---/);
assert.equal(catalog.validatePluginPackage(skillOnlyPlugin.files).plugin.name, 'mon-skill');
const frontmatterSkill = catalog.createSkillPlugin({
  fileName: 'SKILL.md',
  content: '---\nname: Audit Sécurité\ndescription: Vérifie les secrets.\n---\n\nContenu du skill.',
  name: '',
  description: '',
  agentType: 'Sécurité',
  author: 'Agent Hub',
});
assert.equal(frontmatterSkill.plugin.name, 'audit-securite');
assert.match(frontmatterSkill.files.find(f => f.path === 'skills/audit-securite/SKILL.md').content,
  /^---\nname: audit-securite\ndescription: "Vérifie les secrets\."\n---\n\nContenu du skill\.$/);
assert.throws(() => catalog.createSkillPlugin({
  fileName: 'notes.txt', content: 'test', name: 'Notes', description: 'Desc', agentType: 'Tests/QA', author: 'Team',
}), /\.md/);
const multipleRoots = catalog.createAgentFolderPlugin({files:[
  {path:'one/.github/agents/a.agent.md', content:folderFiles[1].content},
  {path:'two/.github/agents/b.agent.md', content:folderFiles[1].content},
], name:'Multiple', description:'Multiple trees', agentType:'Data', author:'Team'});
assert.equal(multipleRoots.installable, false);
assert.equal(multipleRoots.files.filter(f => f.path.startsWith('source/')).length, 2);
assert.equal(multipleRoots.metadata.readme, undefined);
const incompleteSkill = catalog.createAgentFolderPlugin({files:[
  {path:'.github/skills/partial/references/note.md', content:'Notes'},
], name:'Incomplete', description:'Incomplete skill', agentType:'Data', author:'Team'});
assert.equal(incompleteSkill.installable, false);
assert.equal(incompleteSkill.files.find(f => f.path === 'source/.github/skills/partial/references/note.md').content, 'Notes');
assert.equal(incompleteSkill.files.some(f => f.path.startsWith('skills/')), false);
assert.equal(catalog.normalizeAgentFolderPath('selected/agentic_migration_gatape/.github/AGENTS.md'),
  'agentic_migration_gatape/.github/AGENTS.md');
assert.throws(() => catalog.normalizeAgentFolderPath('package/nested/.github/workflows/build.yml'), /workflows/);
assert.equal(catalog.normalizeAgentFolderPath('.github/AGENTS.md'), '.github/AGENTS.md');
assert.equal(catalog.normalizeAgentFolderPath('package/.github/prompts/test.prompt.md'),
  '.github/prompts/test.prompt.md');
assert.equal(catalog.isPackageContentPath('README.md'), false);
const withContent = [{...items[0], readme: '# Guide', files: [{path: '.github/agents/a.agent.md', content: 'Utiliser le skill Rétro-Ingénierie'}, {path: 'bin.dat', content: null}]}];
assert.equal(catalog.filter(withContent, 'solutions', 'rétro-ingénierie').length, 1);
assert.equal(catalog.filter(withContent, 'solutions', 'guide').length, 1);
assert.equal(catalog.filter(withContent, 'solutions', 'a.agent.md').length, 1);
assert.equal(catalog.filter(withContent, 'solutions', 'introuvable').length, 0);
assert.throws(() => catalog.validate({items:[{...items[0], id:'x', files:[],readme:'',download:'https://example.com/x.zip'}]}));
assert.doesNotThrow(() => catalog.validate({items:[{...packageItem, files:[], readme:'', download:'downloads/agent.zip'}]}));
assert.equal(catalog.validate({items:[]}).items.length, 0);
console.log('Tests frontend : recherche, filtres, catalogue et liens VS Code OK.');
