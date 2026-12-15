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
assert.equal(vscode.localLinks('/Users/test/demo/', profile).folder, 'vscode://file//Users/test/demo/');
for (const input of ['', 'demo', 'https://example.com', '/tmp/../secrets']) {
  assert.equal(vscode.localLinks(input, profile), null);
}
assert.equal(vscode.localLinks('/tmp/demo', '../outside.md'), null);
const items = [{kind:'solutions', name:'Migration SOAP', description:'Description', owner:'Équipe A',
  technologies:['Java'], category:'Migration'}, {kind:'applications', name:'Orders', description:'Description',
  owner:'Équipe B', technologies:['Python'], category:'Application', agent_type:'Développement', gitlab_project_id:42}];
assert.equal(catalog.filter(items, 'solutions', 'java').length, 1);
assert.equal(catalog.filter(items, 'applications', '42').length, 1);
assert.equal(catalog.filter(items, 'solutions', '', 'Application').length, 0);
assert.equal(catalog.filter(items, 'applications', '', 'Développement').length, 1);
assert.equal(catalog.filter(items, 'applications', '', 'Application').length, 0);
assert.equal(catalog.filter([{...items[1], agent_type: undefined}], 'applications', '', 'À classifier').length, 1);
const withContent = [{...items[0], readme: '# Guide', files: [{path: '.github/agents/a.agent.md', content: 'Utiliser le skill Rétro-Ingénierie'}, {path: 'bin.dat', content: null}]}];
assert.equal(catalog.filter(withContent, 'solutions', 'rétro-ingénierie').length, 1);
assert.equal(catalog.filter(withContent, 'solutions', 'guide').length, 1);
assert.equal(catalog.filter(withContent, 'solutions', 'a.agent.md').length, 1);
assert.equal(catalog.filter(withContent, 'solutions', 'introuvable').length, 0);
assert.throws(() => catalog.validate({items:[{...items[0], id:'x', files:[],readme:'',download:'https://example.com/x.zip'}]}));
assert.equal(catalog.validate({items:[]}).items.length, 0);
console.log('Tests frontend : recherche, filtres, catalogue et liens VS Code OK.');
