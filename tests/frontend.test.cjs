const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
const path = require('node:path');
const context = { window: {} };
for (const name of ['catalog', 'vscode']) {
  vm.runInNewContext(fs.readFileSync(path.join(__dirname, '../frontend/js', name + '.js'), 'utf8'), context);
}
const { AgentVSCode: vscode, AgentCatalog: catalog } = context.window;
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
assert.equal(catalog.filter(items, 'applications', '', 'Développement').length, 1);
assert.equal(catalog.filter(items, 'applications', '', 'Application').length, 0);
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
  {path:'agenthub.json', content:JSON.stringify({status:'published', visibility:'public', agents:[],
    agent_type:'Tests/QA'})},
  {path:'README.md', content:'# Review tools'},
  {path:'skills/review/SKILL.md', content:'---\nname: review\ndescription: Review changes.\n---\n'},
];
assert.equal(catalog.validatePluginPackage(pluginFiles).plugin.name, 'review-tools');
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
