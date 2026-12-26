# Dossier de préparation à une évaluation entreprise

**Projet :** Agent Hub
**Date de préparation :** 15 décembre 2026
**Statut :** document de travail — les informations marquées « À confirmer » ne sont pas attestées par le dépôt.

> **Instantané historique :** ce dossier décrit l’état examiné le 15 décembre 2026. La distinction de visibilité dans le catalogue a depuis été supprimée ; consultez le README et les sources pour le comportement actuel.

> **Avant tout partage externe :** vérifier l’autorisation de communiquer le code et les contenus. Ce dossier omet volontairement les URL de dépôt, identifiants de personnes, noms de clients, jetons et données métier. Ne pas joindre de copie non expurgée de `site.yaml` ni de contenu client sans validation.

Ce document est un état des lieux technique et une liste de questions à compléter. Il ne constitue ni un audit de sécurité, ni une validation juridique, ni une approbation de mise en production.

## Synthèse

Agent Hub est un portail web statique en français destiné à découvrir des solutions partageables et des plugins GitHub Copilot CLI classés par typologie. Le dépôt contient le frontend, des scripts Python de validation et de construction, des schémas, des tests et des workflows GitHub Actions.

Les plugins de `plugins/` alimentent la vitrine typologique et le marketplace officiel généré dans `.github/plugin/marketplace.json`. `plugin.json` reste conforme au schéma Agent Plugins 1.0.0 ; les métadonnées propres à Agent Hub (typologie, visibilité et statut) résident dans `agenthub.json`. Le catalogue Agents est destiné aux agents GitHub Copilot, avec une typologie obligatoire pour chaque profil. Les formats historiques de `applications/` et `agents/` sont encore validés, mais les anciennes entrées non classées et les packages génériques `agents/` ne sont pas affichés. Le workflow GitHub Pages construit l’audience `public`. Le formulaire web peut créer une branche et une pull request à l’aide d’un jeton GitHub fourni par l’utilisateur. Le projet n’a pas de backend applicatif ni de connexion utilisateur dans le code examiné.

Lors de la vérification, le validateur a trouvé **44 entrées sources valides**, mais le site public généré contient actuellement 2 solutions et aucun plugin. Les 42 anciennes entrées d’application n’ont pas de nom d’agent et de typologie valides ; elles restent masquées. Ce chiffre décrit l’état du dépôt, pas une cible de capacité ou un nombre d’agents prévus.

**Point à clarifier avant une évaluation :** le texte de l’interface décrit un catalogue interne, tandis que le workflow de déploiement construit la version publique. La visibilité effective du dépôt et du site n’a pas été vérifiée.

## 1. Contexte et besoin

| Sujet | État connu / information à compléter |
|---|---|
| Problème visé | Le produit vise à centraliser la découverte et la réutilisation de solutions et d’agents Copilot, plutôt que de rechercher les ressources dossier par dossier. Le besoin métier et son ampleur restent à confirmer par les utilisateurs. |
| Utilisateurs visés | Le contenu de l’interface évoque un catalogue d’équipes. Les populations exactes (collaborateurs, clients, administrateurs) sont **à confirmer**. |
| Volume prévu | Nombre d’utilisateurs, d’agents à terme, croissance et limites de capacité : **à renseigner**. |
| Volume actuel | 44 entrées sources valides ; 2 solutions et 0 plugin dans la sortie publique, les 42 applications historiques non classées étant masquées. Usage réel à confirmer. |
| Usage et sensibilité | Usage interne, client ou public ; classification des manifests, profils, README, skills et fichiers : **à confirmer**. |
| Stade | Le dépôt décrit un MVP statique. Le statut opérationnel réel (démo, pilote, production) n’est pas établi par le code. |
| Échéance, équipe, maintenance et budget | **À renseigner** : date cible, responsable métier, responsable technique, support, capacité de maintenance et budget. |
| Alternatives | **À renseigner** : dépôt simple, portail interne existant, marketplace ou autre solution. |
| Réussite | **À définir** : adoption, temps de recherche, réutilisation, qualité des agents, délai de revue, satisfaction et critères de retrait. |

## 2. Code et configuration

### Composants à examiner

Les éléments présents dans le dépôt sont :

- **Frontend :** `frontend/index.html`, `frontend/js/app.js`, `frontend/js/catalog.js`, `frontend/js/vscode.js`, les feuilles CSS et les ressources visuelles.
- **Construction et données :** `scripts/build_site.py`, `scripts/catalog_lib.py`, `scripts/package_content.py`, `scripts/generate_catalog.py` et `scripts/validate_catalog.py`.
- **Contrats :** `schemas/solution.schema.json`, `schemas/application.schema.json` et `schemas/agent.schema.json`.
- **Plugins :** `plugins/<id>/plugin.json`, `plugins/<id>/agenthub.json`, skills et profils Copilot ; `.github/plugin/marketplace.json` est généré et vérifié par la CI.
- **Configuration :** `site.yaml` et `requirements.txt`. Les valeurs de `site.yaml` doivent être expurgées avant partage.
- **CI/CD :** `.github/workflows/validate.yml`, `.github/workflows/deploy-pages.yml` et `.github/workflows/publish-catalog.yml`.
- **Tests :** `tests/test_catalog.py`, `tests/test_packaging.py` et `tests/frontend.test.cjs`.
- **Agents GitHub Copilot :** profils `.agent.md` publiés dans des plugins Copilot CLI ; chaque profil doit avoir une typologie déclarée dans `agenthub.json`.

Aucun fichier `CODEOWNERS` n’a été trouvé. Aucun dossier `reviews/` ni exemple réel de fichier d’avis n’était présent lors de l’inspection. Les scripts historiques avec des noms en tirets (`generate-catalog.py`, `package-agent.py`, `validate-catalog.py`) sont des placeholders ; les scripts avec underscores ci-dessus sont ceux utilisés par les workflows.

### Fonctionnement du formulaire et traitement des données

- Pour proposer un package, l’utilisateur sélectionne un dossier de structure libre et renseigne son nom, sa description, sa typologie et sa visibilité. Les typologies proposées sont **Développement**, **Tests/QA**, **Architecture**, **Data** et **Sécurité**.
- Le site conserve les fichiers originaux sous `source/` et génère les manifests. Avec un unique dossier `.github/`, ses profils directs et skills sont copiés vers les emplacements du plugin Copilot CLI ; les autres fichiers nécessitent une installation manuelle. Sans composant adapté, le package reste dans la vitrine et le ZIP, mais pas dans le marketplace.
- Le formulaire encode les fichiers générés en octets, les ajoute sous `plugins/<id>/` et met à jour `.github/plugin/marketplace.json`.
- Le navigateur appelle directement l’API GitHub : création d’une branche `publication/<id>-…`, envoi des fichiers et du manifest, puis ouverture d’une pull request. Il n’y a pas de service backend intermédiaire.
- Un jeton GitHub fine-grained avec les permissions d’écriture **Contents** et **Pull requests** est saisi dans le navigateur, conservé dans `localStorage` et envoyé à l’API GitHub. La soumission locale en attente et l’URL de pull request sont également conservées. Ce choix et sa durée de conservation doivent être acceptés par la politique de l’organisation.
- Le plugin en attente n’est pas ajouté au navigateur local comme s’il était publié. Il apparaît dans le marketplace et sur le site après fusion de la pull request et reconstruction.
- Le générateur valide les manifestes, profils adaptés, chemins, liens locaux des composants adaptés, liens symboliques et métadonnées des skills. Les liens Markdown des fichiers originaux sous `source/` ne sont pas validés. Il rejette `.github/workflows/`, y compris dans les sous-dossiers. Les fichiers binaires ou dépassant la limite de prévisualisation restent accessibles dans le ZIP.
- Les hooks, scripts et configurations MCP conservés sous `.github/` ne sont pas automatiquement activés ni audités par le portail. Les scripts de skills peuvent être utilisés par un client après installation ; une revue renforcée reste nécessaire.

### Typologie des agents et exemple d’avis

La typologie est obligatoire et se déclare pour chaque profil GitHub Copilot dans `agenthub.json` : **Développement**, **Tests/QA**, **Architecture**, **Data** ou **Sécurité**. Aucun plugin n’étant publié dans le catalogue au moment de la vérification, aucune typologie d’agent effectivement publié ne peut être donnée comme exemple.

Aucun fichier d’avis réel n’a été trouvé. Le JSON suivant est un **gabarit illustratif**, pas un avis existant :

```json
{
  "author": "[LOGIN_ANONYMISE]",
  "rating": 4,
  "comment": "[COMMENTAIRE NEUTRE, SANS NOM NI DONNEE CLIENT]",
  "date": "2026-12-15",
  "verdict": null
}
```

### Résultats de tests connus

Résultats de la vérification locale courante :

| Contrôle | Résultat |
|---|---|
| `python scripts/validate_catalog.py` | 44 entrées historiques valides ; aucun plugin concret n’est encore publié dans `plugins/`. |
| `python -m unittest discover -s tests -v` | 28 tests exécutés : 27 réussis, 1 ignoré car Windows ne permet pas de créer un lien symbolique (`WinError 1314`). |
| `node tests/frontend.test.cjs` | Non exécuté localement : Node.js n’est pas disponible dans l’environnement de vérification. |
| `python -m py_compile ...` | Réussi pour les scripts Python concernés. |
| `git diff --check` | À relancer après la synchronisation finale des sources et de l’annexe. |

Le workflow de validation cible Ubuntu avec Python 3.12. Il faut consulter le résultat CI courant avant de communiquer un statut de tests complet ; les résultats ci-dessus ne remplacent pas une exécution intégrale sur CI.

## 3. GitHub et hébergement

### Faits relevés dans le dépôt

- Le workflow de déploiement GitHub Pages s’exécute lors d’un push sur `main` ou d’un déclenchement manuel.
- Le workflow construit explicitement l’audience `public` et publie le dossier `dist/`.
- Le workflow de validation s’exécute lors des push et pull requests, lance les tests, régénère les index et vérifie que `.github/plugin/marketplace.json` est à jour.
- `site.yaml` configure le dépôt, la branche et une liste d’experts. Les valeurs réelles sont omises ici.
- Le workflow Pages déclare les permissions `contents: read`, `pages: write` et `id-token: write`.
- `publish-catalog.yml` est un placeholder manuel et ne réalise pas actuellement de publication.

### Informations d’administration à obtenir

- Offre GitHub : Team, Enterprise Cloud ou Enterprise Server ; version si Server.
- Visibilité réelle du dépôt et du site Pages ; accès depuis internet ou réseau interne.
- Protection de `main` : pull request obligatoire, nombre d’approbations, contrôles obligatoires, interdiction de push direct et règles de contournement.
- Rôles GitHub, groupes autorisés à écrire, administrateurs et propriétaires techniques.
- Politique de jetons : SSO, durée de vie, approbation des fine-grained PAT, révocation, stockage autorisé sur postes partagés.
- État de secret scanning, push protection, Dependabot et alertes de dépendances.
- Politique de validation des actions GitHub, runners, environnements et secrets de workflow.

Ces paramètres sont des réglages de l’organisation et ne peuvent pas être déduits du code seul.

## 4. Sécurité et conformité

### Éléments techniques observés

- Le catalogue est statique et aucun mécanisme d’authentification applicatif ou contrôle d’accès par rôle n’a été identifié dans le frontend.
- Le build de déploiement produit l’audience publique. Les éléments `private` sont exclus du site public, mais cette propriété ne protège pas des fichiers déjà présents dans un dépôt public ni de l’historique Git.
- Le jeton utilisé par le formulaire est conservé dans le `localStorage` du navigateur et envoyé à l’API GitHub pour créer la branche et la pull request. Il n’est pas inclus dans le code source, mais sa conservation locale doit être validée par la DSI.
- Le traitement des verdicts experts s’appuie sur le champ `author` du fichier d’avis comparé à la liste `experts`. Le dépôt ne montre pas de mécanisme indépendant de preuve d’identité de l’auteur du JSON ; la gouvernance et le contrôle de provenance restent à confirmer.
- Aucun journal applicatif ni outil d’analytique d’usage n’a été identifié dans le frontend.
- Un visuel de marque tiers est présent ; les droits d’usage et la conformité à la charte sont à confirmer.
- Aucun fichier `CODEOWNERS` n’a été trouvé. La présence et le statut des scans de secrets, dépendances et vulnérabilités doivent être vérifiés dans les paramètres GitHub.

### Exigences à faire confirmer

- Exigences de la DSI/RSSI : classification des données, authentification, autorisation, audit, chiffrement, conservation, réponse à incident et exigences de disponibilité.
- Règles internes d’usage de Copilot et des agents IA : données autorisées, consignes, responsabilités et restrictions sur les dépôts clients.
- Exigences juridiques : loi marocaine 09-08, RGPD si des personnes dans l’UE sont concernées, bases légales, information, droits des personnes, durée de conservation et sous-traitants.
- Licences du code, des profils, des skills, des dépendances et des ressources ; propriété des contenus et autorisation d’utilisation des marques.
- Autorisation de publier les noms d’applications, identifiants GitLab, README, profils et fichiers inclus dans le catalogue.

**Aucune conformité réglementaire ou approbation RSSI n’est attestée par ce dossier.**

## 5. Exploitation et gouvernance

| Sujet | État / décision à prendre |
|---|---|
| Revue des agents | Une liste d’experts est configurée dans `site.yaml`, mais les critères d’approbation, la séparation des rôles et les personnes responsables sont à confirmer. |
| Délai de revue | Non documenté ; définir un délai cible et un mécanisme d’escalade. |
| Publication | Pull request GitHub ; le mode effectif dépend de la protection de `main`, à vérifier. |
| Retrait d’un agent | Retirer ou modifier l’entrée source, puis reconstruire et redéployer le site. La suppression du site ne purge pas automatiquement l’historique Git ni les copies déjà téléchargées. |
| Retour à une version précédente | Possible via l’historique Git puis reconstruction ; définir qui peut effectuer le rollback et comment le communiquer. |
| Support et incidents | Responsable, canal, horaires, SLA et procédure de signalement : à renseigner. |
| Indicateurs | Aucun suivi d’usage intégré n’a été repéré. Définir les indicateurs souhaités et valider leur collecte au regard des règles de confidentialité. |

## 6. Expérience utilisateur

### Fonctions présentes dans l’interface

- Navigation entre solutions et agents issus de plugins ; l’onglet Agents présente des cartes de typologie avant d’afficher les profils associés.
- Cartes avec technologies, statut de revue et moyenne des notes lorsqu’elle existe.
- Fiche détaillée avec métadonnées, README, fichiers, aperçu texte, copie de contenu et téléchargement ZIP.
- Soumission d’un dossier de structure libre ; les profils et skills compatibles sont préparés pour le marketplace, les fichiers originaux restent accessibles dans le ZIP.
- Commandes GitHub Copilot CLI affichées sur une fiche pour ajouter le marketplace, installer le plugin et le mettre à jour.
- Dialogues pour le guide, la fiche et la publication ; thème clair/sombre mémorisé localement.
- Ouverture de ressources locales ou clonage dans VS Code, sans lancement automatique de l’agent.

### Couverture de la feuille de route

| Priorité / capacité | État observé |
|---|---|
| Catalogue par typologie et recherche | Présents. L’onglet Agents affiche les profils GitHub Copilot des plugins par typologie. Dans l’état vérifié, les anciennes applications non classées sont masquées et aucun agent n’est encore publié. |
| Filtres dédiés par technologie et équipe | Non présents ; ces valeurs sont recherchables en texte, mais ne sont pas des filtres structurés. |
| Fiche : description, équipe, version | Présents pour les plugins ; cas d’usage, exemple de demande, limites et prérequis structurés restent à ajouter. |
| Package et démarrage | Fiche avec ZIP et commandes officielles `copilot plugin marketplace add`, `copilot plugin install` et `copilot plugin update`. |
| Contribution par pull request | Le formulaire accepte un dossier de structure libre, prépare les composants compatibles et utilise un jeton GitHub stocké dans `localStorage`. |
| Validation automatique | Validation de `plugin.json`, `agenthub.json`, profils, typologies, skills, chemins et liens locaux ; rejet des workflows embarqués ; contrôle CI du marketplace généré. |
| Liste de revue et approbation par gestionnaire | `review_status: pending` et revue par pull request existent ; les critères, approbateurs et protections de branche effectives sont à confirmer. |
| Accès entreprise, protection de `main`, détection de secrets | À configurer ou confirmer dans GitHub ; non garantis par le code du portail. |
| Version, mise à jour, retrait et historique | Version dans `plugin.json`, historique Git et commande de mise à jour Copilot CLI présents ; l’obsolescence et les remplaçants ne sont pas modélisés. |
| Marketplace en une commande | Marketplace officiel généré et commande CLI d’installation affichée ; l’utilisateur doit enregistrer le marketplace une fois dans son environnement Copilot CLI. |
| Signalement et avis | Des avis JSON peuvent être affichés ; un flux de signalement via GitHub Issues n’est pas intégré au site. |
| CHANGELOG visible, nouveautés et recommandations | Les fichiers sont distribuables, mais aucun changelog visible sur la fiche ni sélection récente/recommandée n’est identifié. |
| Indicateurs d’usage et obsolescence/remplaçant | Non implémentés. Définir les indicateurs et le processus avant collecte ou affichage. |
| Authentification sécurisée du formulaire, commentaires intégrés, tests comportementaux d’agents | Non implémentés ; à traiter uniquement si le besoin est démontré et après cadrage sécurité. |

### Éléments de recherche utilisateur à fournir

- Captures expurgées du catalogue, d’une fiche et du formulaire de publication : **non incluses dans ce dossier**.
- Retours des premiers testeurs, date, profil, tâches testées et irritants : **à renseigner**.
- Tests d’accessibilité, compatibilité navigateur/mobile et validation UX : **à confirmer**.

## 7. Liste de vérification avant transmission

- [ ] Confirmer que le code et les contenus peuvent être partagés avec les évaluateurs.
- [ ] Masquer URL privées, identifiants, noms de personnes, noms de clients, ID de projets et données métier dans les exemples et captures.
- [ ] Joindre le snapshot du code et les configurations demandées via un canal approuvé, après expurgation ; ne pas joindre un jeton ni une copie brute de `site.yaml`.
- [ ] Confirmer l’offre et la visibilité GitHub/Pages, les règles de `main`, les rôles et les politiques de jetons.
- [ ] Ajouter les résultats CI complets et récents.
- [ ] Fournir les captures d’écran expurgées et les retours testeurs.
- [ ] Faire valider les exigences sécurité, confidentialité, légales, licences et marques par les interlocuteurs compétents.
- [ ] Compléter les champs « À confirmer » avec les responsables métier, sécurité et exploitation.

## 8. Annexe technique — code expurgé

Les blocs ci-dessous constituent un instantané historique des fichiers au 15 décembre 2026 ; ils ne reflètent pas les modifications ultérieures du formulaire et de la validation. Consultez les fichiers du dépôt pour la version actuelle. Les fins de ligne et l’éventuel BOM sont normalisés pour l’affichage Markdown. Les valeurs de `site.yaml` ne sont pas incluses. L’URL littérale de l’API GitHub dans le frontend est un endpoint public générique, pas l’URL du dépôt.

### `frontend/js/app.js`

```javascript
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
  const isAgent = state.kind === 'agents';
  const values = isAgent ? [...AgentCatalog.agentTypes] : [...new Set(
    state.data.items.filter(item => item.kind === state.kind).map(item => item.category))].sort();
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
$('#pub-plugin-agent-type').replaceChildren(new Option('Choisir une typologie', ''),
  ...AgentCatalog.agentTypes.map(type => new Option(type, type)));
function updateAgentTypeField() {
  const kind = $('#pub-kind').value;
  const isPlugin = kind === 'plugins';
  const required = kind === 'applications';
  $('#publish-title').textContent = isPlugin ? 'Proposer un agent' : 'Proposer une solution partageable';
  $('#pub-metadata-fields').hidden = isPlugin;
  ['#pub-name', '#pub-description', '#pub-owner'].forEach(selector => {
    $(selector).required = !isPlugin;
  });
  $('#plugin-agent-fields').hidden = !isPlugin;
  $('#pub-plugin-agent-type').required = isPlugin;
  $('#pub-plugin-visibility').required = isPlugin;
  $('#pub-agent-file').required = isPlugin;
  $('#pub-files-label').hidden = isPlugin;
  $('#pub-files').hidden = isPlugin;
  $('#pub-files').required = !isPlugin;
  $('#pub-agent-type-field').hidden = !required;
  $('#pub-agent-type').required = required;
  $('#pub-category').required = kind === 'applications' || kind === 'solutions';
  $('#pub-gitlab').hidden = kind !== 'applications';
}
$('#pub-kind').addEventListener('change', updateAgentTypeField);
updateAgentTypeField();
function render() {
  if (!state.data) return;
  const query = $('#search').value;
  const classification = $('#classification').value;
  const typologyHome = state.kind === 'agents' && !classification;
  $('#classification-filter').hidden = typologyHome;
  $('#typology-back').hidden = state.kind !== 'agents' || typologyHome;
  $('#catalog').replaceChildren();
  $('#message').hidden = true;
  if (typologyHome) {
    const groups = AgentCatalog.typologyGroups(state.data.items, query);
    const visibleGroups = query ? groups.filter(group => group.count > 0) : groups;
    $('#result-count').textContent = query ?
      `${visibleGroups.length} typologie(s) correspondante(s)` : `${groups.length} typologie(s) d’agent`;
    if (!visibleGroups.length) {
      showMessage('Aucun résultat', 'Essayez une autre recherche.');
      return;
    }
    for (const group of visibleGroups) {
      const card = node('article', 'card');
      const top = node('div', 'card-top');
      top.append(node('span', 'icon', '◇'), node('span', 'badge', 'Typologie d’agent'));
      const bottom = node('div', 'card-bottom');
      bottom.append(node('span', 'owner', `${group.count} agent(s)`));
      const button = node('button', '', 'Voir les agents ↗');
      button.onclick = () => {
        $('#classification').value = group.type;
        render();
      };
      bottom.append(button);
      card.append(top, node('h2', '', group.type), node('p', '', 'Consulter les agents de cette typologie.'), bottom);
      $('#catalog').append(card);
    }
    return;
  }
  const items = AgentCatalog.filter(state.data.items, state.kind, query, classification);
  $('#result-count').textContent = `${items.length} ${state.kind === 'solutions' ? 'solution(s)' : 'agent(s)'}`;
  if (!items.length) {
    const total = state.kind === 'agents' ?
      AgentCatalog.filter(state.data.items, 'agents').length :
      state.data.items.filter(item => item.kind === state.kind).length;
    showMessage(total ? 'Aucun résultat' : 'Le catalogue est prêt à accueillir vos contenus',
      total ? 'Essayez une autre recherche ou catégorie.' : 'Proposez un plugin Copilot CLI par pull request.');
  }
  for (const item of items) {
    const card = node('article', 'card');
    const top = node('div', 'card-top');
    top.append(node('span', 'icon', state.kind === 'solutions' ? '◇' : '▧'),
      node('span', 'badge', state.kind === 'solutions' ? 'Solution partageable' :
        item.plugin_id ? `Plugin · ${item.agent_type}` : (item.agent_type || AgentCatalog.unclassifiedAgentType)));
    const tags = node('div', 'tags');
    item.technologies.forEach(technology => tags.append(node('span', 'tag', technology)));
    const badge = statusBadge(item);
    if (badge) top.append(badge);
    const mean = average(item);
    if (mean !== null) top.append(node('span', 'stars', `${stars(Math.round(mean))} ${mean.toFixed(1)}`));
    const bottom = node('div', 'card-bottom');
    const owner = node('span', 'owner', `${item.owner} · v${item.version}`);
    const button = node('button', '', state.kind === 'solutions' ? 'Découvrir la solution ↗' :
      item.plugin_id ? 'Découvrir le plugin ↗' : 'Découvrir l’agent ↗');
    button.onclick = () => openDetail(item);
    bottom.append(owner, button);
    card.append(top, node('h2', '', item.kind === 'applications' ? item.agent_name : item.name),
      node('p', '', item.description), tags, bottom);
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
    item.plugin_id ? `PLUGIN COPILOT CLI · ${item.agent_type}` :
      `AGENT · ${item.agent_type || AgentCatalog.unclassifiedAgentType}`;
  $('#detail-title').textContent = item.kind === 'applications' ? item.agent_name : item.name;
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
  const commandPanel = $('#plugin-commands');
  let repositorySlug = '';
  if (state.data.repository_url) {
    try {
      const repository = new URL(state.data.repository_url);
      if (repository.hostname === 'github.com') {
        repositorySlug = repository.pathname.split('/').filter(Boolean).slice(0, 2).join('/');
      }
    } catch { repositorySlug = ''; }
  }
  commandPanel.hidden = !item.plugin_id || !repositorySlug || !state.data.marketplace_name;
  if (item.plugin_id) {
    const marketplace = state.data.marketplace_name;
    $('#marketplace-add-command').textContent = `copilot plugin marketplace add ${repositorySlug}`;
    $('#plugin-install-command').textContent = `copilot plugin install ${item.plugin_id}@${marketplace}`;
    $('#plugin-update-command').textContent = `copilot plugin update ${item.plugin_id}`;
  }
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
  const profileIndex = item.agent_profile ? item.files.findIndex(file => file.path === item.agent_profile) : -1;
  showFile(Math.max(0, profileIndex));
  $('#detail-dialog').showModal();
}
$('#search').addEventListener('input', render);
$('#classification').addEventListener('change', render);
$('#typology-back').addEventListener('click', () => {
  $('#classification').value = '';
  render();
});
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
document.querySelectorAll('[data-copy-command]').forEach(button => button.onclick = async () => {
  try {
    await navigator.clipboard.writeText($(`#${button.dataset.copyCommand}`).textContent);
    toast('Commande copiée');
  } catch { toast('Copie indisponible. Sélectionnez la commande pour la copier.'); }
});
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
  state.data.items.push(...localSubmissions().filter(item => item.kind === 'solutions' || item.plugin_id));
  document.title = state.data.title || 'Agent Hub';
  $('#solutions-count').textContent = state.data.items.filter(item => item.kind === 'solutions').length;
  $('#agents-count').textContent = AgentCatalog.filter(state.data.items, 'agents').length;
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
function saveSubmissions(list) {
  const local = list.map(item => ({ ...item, files: item.files.map(({ base64, ...file }) => file) }));
  window.localStorage.setItem(SUBMISSIONS_KEY, JSON.stringify(local));
}
function b64Bytes(bytes) {
  let binary = '';
  for (let offset = 0; offset < bytes.length; offset += 0x8000) {
    binary += String.fromCharCode(...bytes.subarray(offset, offset + 0x8000));
  }
  return btoa(binary);
}
const b64 = text => b64Bytes(new TextEncoder().encode(text));
async function readFile(file, packagePath) {
  const path = packagePath || AgentCatalog.normalizePackagePath(file.webkitRelativePath, file.name);
  const bytes = new Uint8Array(await file.arrayBuffer());
  let content = null;
  try { content = new TextDecoder('utf-8', { fatal: true }).decode(bytes); }
  catch (error) {
    if (!(error instanceof TypeError)) throw error;
  }
  return { path, content, base64: b64Bytes(bytes), size: file.size };
}
async function buildSubmission() {
  const value = id => $(id).value.trim();
  const kind = $('#pub-kind').value;
  if (kind === 'plugins') {
    const file = $('#pub-agent-file').files[0];
    if (!file) return 'Choisissez votre fichier .agent.md.';
    if (file.size > 200 * 1024) return 'Le fichier doit faire moins de 200 Ko.';
    let uploaded;
    try { uploaded = await readFile(file, 'agent-input.agent.md'); }
    catch (error) { return error.message; }
    if (!uploaded.content) return 'Le fichier d’agent doit être un fichier texte UTF-8.';
    let generated;
    try {
      generated = AgentCatalog.createAgentPlugin({
        fileName: file.name,
        content: uploaded.content,
        agentType: value('#pub-plugin-agent-type'),
        visibility: value('#pub-plugin-visibility'),
        author: state.data.marketplace?.owner?.name || 'Agent Hub',
      });
    } catch (error) { return error.message; }
    const { plugin, metadata } = generated;
    if ((state.data.marketplace_plugins || []).includes(plugin.name)) {
      return `Un agent « ${generated.name} » existe déjà dans le marketplace.`;
    }
    const files = generated.files.map(entry => {
      const bytes = new TextEncoder().encode(entry.content);
      return { ...entry, base64: b64Bytes(bytes), size: bytes.length };
    });
    return {
      id: plugin.name,
      plugin_id: plugin.name,
      name: generated.name,
      description: generated.description,
      owner: plugin.author.name,
      version: plugin.version,
      visibility: metadata.visibility,
      status: metadata.status,
      plugin_manifest: plugin,
      kind: 'plugins',
      technologies: [],
      source_path: `plugins/${plugin.name}`,
      readme: files.find(entry => entry.path === 'README.md').content,
      files,
    };
  }
  const selectedFiles = [...$('#pub-files').files];
  if (!selectedFiles.length) return 'Sélectionnez le dossier racine du package.';
  if (selectedFiles.some(file => file.size > 200 * 1024)) return 'Chaque fichier doit faire moins de 200 Ko.';
  const uploaded = await Promise.all(selectedFiles.map(readFile));
  const id = value('#pub-name').toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-+|-+$/g, '');
  const version = value('#pub-version') || '0.1.0';
  if (!['#pub-name', '#pub-description', '#pub-owner'].every(field => value(field)) ||
      !value('#pub-category')) {
    return 'Renseignez le nom, la description, le propriétaire et la catégorie si nécessaire.';
  }
  if (!/^[a-z][a-z0-9]*(-[a-z0-9]+)*$/.test(id)) return 'Le nom doit commencer par une lettre.';
  if (!/^\d+\.\d+\.\d+$/.test(version)) return 'Version attendue : MAJEUR.MINEUR.CORRECTIF.';
  if (state.data.items.some(item => item.id === id)) return `Un agent « ${id} » existe déjà.`;
  const manifests = ['agent.yaml', 'application.yaml', 'solution.yaml'];
  const stored = uploaded.filter(file => !manifests.includes(file.path.toLocaleLowerCase('en')));
  const readme = stored.find(file => file.path.toLocaleLowerCase('en') === 'readme.md');
  if (!readme) {
    const content = value('#pub-description');
    stored.push({ path: 'README.md', content, base64: b64(content), size: new TextEncoder().encode(content).length });
  }
  try { AgentCatalog.validatePackageFiles(stored); }
  catch (error) { return error.message; }
  if (!stored.some(file => AgentCatalog.isPackageContentPath(file.path))) {
    return 'Le package doit contenir au moins un agent, skill, instruction, prompt ou hook sous .github/.';
  }
  const profile = stored.find(file =>
    file.path.toLocaleLowerCase('en').startsWith('.github/agents/') &&
    file.path.toLocaleLowerCase('en').endsWith('.agent.md'));
  const gitlab = Number(value('#pub-gitlab'));
  const agentType = value('#pub-agent-type');
  if (kind === 'applications' && !AgentCatalog.agentTypes.includes(agentType)) return 'Choisissez une typologie d’agent.';
  return { id, name: value('#pub-name'), description: value('#pub-description'), owner: value('#pub-owner'), version,
    visibility: 'public', status: 'published', review_status: 'pending', kind, local: true,
    technologies: value('#pub-technologies').split(',').map(t => t.trim()).filter(Boolean),
    category: value('#pub-category'),
    ...(profile ? { agent_profile: profile.path } : {}),
    source_path: `${kind}/${id}`, reviews: [], download: null,
    readme: readme?.content || value('#pub-description'), files: stored,
    ...(kind === 'applications' ? { gitlab_project_id: Number.isInteger(gitlab) && gitlab > 0 ? gitlab : 1,
      agent_type: agentType } : {}) };
}
const TOKEN_KEY = 'agent-hub-token';
function fiche(item) {
  const q = value => JSON.stringify(value);
  const lines = [`id: ${item.id}`, `name: ${q(item.name)}`, `description: ${q(item.description)}`, `owner: ${q(item.owner)}`,
    `version: ${item.version}`, 'visibility: public', `technologies: ${q(item.technologies)}`,
    'status: published', 'review_status: pending'];
  if (item.category) lines.push(`category: ${q(item.category)}`);
  if (item.agent_name) lines.push(`agent_name: ${q(item.agent_name)}`);
  if (item.agent_type) lines.push(`agent_type: ${q(item.agent_type)}`);
  if (item.agent_profile) lines.push(`agent_profile: ${item.agent_profile}`);
  if (item.kind === 'applications') {
    lines.push(`gitlab_project_id: ${item.gitlab_project_id}`);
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
  const folder = item.kind === 'plugins' ? `plugins/${item.plugin_id}` : `${item.kind}/${item.id}`;
  const manifest = item.kind === 'solutions' ? 'solution.yaml' : 'application.yaml';
  const entries = item.kind === 'plugins' ? item.files :
    [...item.files, { path: manifest, content: fiche(item), base64: b64(fiche(item)) }];
  for (const file of entries) {
    await api(`contents/${folder}/${file.path.split('/').map(encodeURIComponent).join('/')}`, 'PUT',
      { message: `Publier ${item.id} : ${file.path}`, content: file.base64 || b64(file.content), branch });
  }
  if (item.kind === 'plugins') {
    if (!state.data.marketplace || !item.plugin_manifest) {
      throw new Error('Le catalogue ne contient pas les données nécessaires pour mettre à jour le marketplace.');
    }
    const marketplace = JSON.parse(JSON.stringify(state.data.marketplace));
    if (item.status === 'published' &&
        (state.data.audience === 'private' || item.visibility === 'public')) {
      marketplace.plugins.push({
        name: item.plugin_manifest.name,
        description: item.plugin_manifest.description,
        version: item.plugin_manifest.version,
        source: `./plugins/${item.plugin_manifest.name}`,
        author: item.plugin_manifest.author,
      });
      marketplace.plugins.sort((a, b) => a.name < b.name ? -1 : a.name > b.name ? 1 : 0);
    }
    const path = '.github/plugin/marketplace.json';
    const encodedPath = path.split('/').map(encodeURIComponent).join('/');
    const existing = await api(`contents/${encodedPath}?ref=${encodeURIComponent(branch)}`);
    await api(`contents/${encodedPath}`, 'PUT', {
      message: `Mettre à jour le marketplace pour ${item.plugin_id}`,
      content: b64(JSON.stringify(marketplace, null, 2) + '\n'),
      branch,
      sha: existing.sha,
    });
  }
  const pr = await api('pulls', 'POST', {
    title: item.kind === 'plugins' ? `Proposer l’agent ${item.name}` : `Publier l’agent ${item.name}`,
    head: branch, base,
    body: item.kind === 'plugins' ?
      `Agent proposé depuis la vitrine par ${item.owner}. Les fichiers du plugin Copilot CLI ont été générés automatiquement.\n\nValidez le profil, sa typologie, sa visibilité et le marketplace avant fusion.` :
      `Contenu proposé depuis la vitrine par ${item.owner}.\n\nÀ relire avant fusion.`,
  });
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
  if (result.kind !== 'plugins') {
    try { saveSubmissions([...localSubmissions(), result]); } catch { /* La pull request existe déjà. */ }
  }
  $('#publish-dialog').close();
  await load();
  if (result.kind !== 'plugins') {
    document.querySelector(`[data-kind="${result.kind === 'solutions' ? 'solutions' : 'agents'}"]`).click();
  }
  toast(result.kind === 'plugins' ?
    `Pull request créée. Le plugin sera visible après validation et fusion.` :
    `Pull request créée pour « ${result.name} ».`);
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
```

### `frontend/js/catalog.js`

```javascript
/* Fonctions de recherche testables sans interface. Aucun HTML fourni par les contenus. */
window.AgentCatalog = (() => {
  const agentTypes = ['Développement', 'Tests/QA', 'Architecture', 'Data', 'Sécurité'];
  const unclassifiedAgentType = 'À classifier';

  function normalizePackagePath(relativePath, fileName) {
    let path = (relativePath || fileName).replaceAll('\\', '/');
    let parts = path.split('/');
    if (parts.some(part => !part || part === '.' || part === '..') || path.startsWith('/')) {
      throw new Error(`Chemin de fichier invalide : ${path}`);
    }
    if (relativePath && parts.length > 1 && parts[0] !== '.github') parts = parts.slice(1);
    path = parts.join('/');
    if (!relativePath && path.toLocaleLowerCase('en').endsWith('.agent.md')) {
      path = `.github/agents/${path}`;
    }
    const normalized = path.toLocaleLowerCase('en');
    if (normalized === '.github/workflows' || normalized.startsWith('.github/workflows/')) {
      throw new Error('Les fichiers .github/workflows ne peuvent pas être publiés dans un package.');
    }
    const rootFiles = ['readme.md', 'changelog.md', 'agent.yaml', 'application.yaml', 'solution.yaml',
      'plugin.json', 'agenthub.json'];
    const allowed = rootFiles.includes(normalized) || normalized === '.github/agents.md' ||
      normalized === '.github/copilot-instructions.md' ||
      normalized.startsWith('.github/agents/') || normalized.startsWith('.github/skills/') ||
      normalized.startsWith('.github/instructions/') || normalized.startsWith('.github/prompts/') ||
      normalized.startsWith('.github/hooks/') || normalized.startsWith('skills/') ||
      normalized.startsWith('com.github.copilot/agents/');
    if (!allowed) throw new Error(`Emplacement de fichier non pris en charge : ${path}`);
    if (normalized.startsWith('.github/agents/') && !normalized.endsWith('.agent.md')) {
      throw new Error(`Un fichier sous .github/agents doit se terminer par .agent.md : ${path}`);
    }
    if (normalized.startsWith('.github/instructions/') && !normalized.endsWith('.instructions.md')) {
      throw new Error(`Un fichier sous .github/instructions doit se terminer par .instructions.md : ${path}`);
    }
    if (normalized.startsWith('.github/prompts/') && !normalized.endsWith('.prompt.md')) {
      throw new Error(`Un fichier sous .github/prompts doit se terminer par .prompt.md : ${path}`);
    }
    if (normalized.startsWith('com.github.copilot/agents/') &&
        (path.split('/').length !== 3 || !normalized.endsWith('.agent.md'))) {
      throw new Error(`Un agent de plugin doit être sous com.github.copilot/agents/*.agent.md : ${path}`);
    }
    return path;
  }

  function isPackageContentPath(path) {
    const normalized = path.toLocaleLowerCase('en');
    const parts = normalized.split('/');
    return normalized === '.github/agents.md' || normalized === '.github/copilot-instructions.md' ||
      (normalized.startsWith('.github/agents/') && normalized.endsWith('.agent.md')) ||
      (parts.length >= 4 && normalized.startsWith('.github/skills/') && parts[parts.length - 1] === 'skill.md') ||
      (parts.length >= 3 && normalized.startsWith('skills/') && parts[parts.length - 1] === 'skill.md') ||
      (normalized.startsWith('com.github.copilot/agents/') && normalized.endsWith('.agent.md')) ||
      (normalized.startsWith('.github/instructions/') && normalized.endsWith('.instructions.md')) ||
      (normalized.startsWith('.github/prompts/') && normalized.endsWith('.prompt.md')) ||
      (normalized.startsWith('.github/hooks/') && parts.length > 2);
  }

  function validatePackageFiles(files) {
    const skillDirectories = new Map();
    for (const file of files) {
      const path = file.path.toLocaleLowerCase('en');
      const prefix = path.startsWith('.github/skills/') ? '.github/skills/' :
        path.startsWith('skills/') ? 'skills/' : '';
      if (!prefix || path === '.github/skills/.gitkeep') continue;
      const parts = path.split('/');
      const minimumParts = prefix === 'skills/' ? 3 : 4;
      if (parts.length < minimumParts) {
        throw new Error(`Une ressource de skill doit être sous ${prefix}<nom>/ : ${file.path}`);
      }
      const directory = parts.slice(0, prefix === 'skills/' ? 2 : 3).join('/');
      skillDirectories.set(directory, skillDirectories.get(directory) || false);
      if (parts.length === minimumParts && parts[parts.length - 1] === 'skill.md') {
        skillDirectories.set(directory, true);
      }
    }
    const missing = [...skillDirectories].find(([, hasSkillFile]) => !hasSkillFile);
    if (missing) throw new Error(`Le dossier ${missing[0]} doit contenir un fichier SKILL.md.`);
  }

  function validatePluginPackage(files) {
    const byPath = new Map();
    for (const file of files) {
      const path = file.path.toLocaleLowerCase('en');
      if (byPath.has(path)) throw new Error(`Chemin de fichier dupliqué : ${file.path}`);
      byPath.set(path, file);
      if (path === '.github/workflows' || path.startsWith('.github/workflows/')) {
        throw new Error('Les fichiers .github/workflows ne peuvent pas être publiés dans un plugin.');
      }
      const rootFile = ['plugin.json', 'agenthub.json', 'readme.md', 'changelog.md',
        'license', 'license.md', 'license.txt'].includes(path);
      if (!rootFile && !path.startsWith('skills/') &&
          !path.startsWith('com.github.copilot/agents/')) {
        throw new Error(`Chemin non pris en charge dans un plugin : ${file.path}`);
      }
    }
    const requiredFiles = ['plugin.json', 'agenthub.json', 'readme.md'];
    if (requiredFiles.some(file => !byPath.has(file) || byPath.get(file).content === null)) {
      throw new Error('Un plugin doit contenir plugin.json, agenthub.json et README.md en texte UTF-8.');
    }
    let plugin;
    let metadata;
    try {
      plugin = JSON.parse(byPath.get('plugin.json').content);
      metadata = JSON.parse(byPath.get('agenthub.json').content);
    } catch {
      throw new Error('plugin.json et agenthub.json doivent être des fichiers JSON valides.');
    }
    if (!plugin || typeof plugin !== 'object' ||
        plugin.$schema !== 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json' ||
        typeof plugin.name !== 'string' || !/^(?!.*(?:--|\.\.))[a-z0-9](?:[a-z0-9.-]*[a-z0-9])?$/.test(plugin.name) ||
        typeof plugin.description !== 'string' || !plugin.description.trim() ||
        typeof plugin.version !== 'string' || !/^\d+\.\d+\.\d+$/.test(plugin.version) ||
        !plugin.author || typeof plugin.author.name !== 'string' || !plugin.author.name.trim()) {
      throw new Error('Le manifeste plugin.json doit définir le nom, la description, la version et author.name.');
    }
    if (!metadata || typeof metadata !== 'object' || !['draft', 'published'].includes(metadata.status) ||
        !['public', 'private'].includes(metadata.visibility) || !Array.isArray(metadata.agents)) {
      throw new Error('agenthub.json doit définir status, visibility et la liste agents.');
    }
    const profiles = files.filter(file => {
      const path = file.path.toLocaleLowerCase('en');
      return path.startsWith('com.github.copilot/agents/') && path.endsWith('.agent.md');
    }).map(file => file.path);
    const declared = new Set();
    for (const agent of metadata.agents) {
      if (!agent || typeof agent.profile !== 'string' || !agentTypes.includes(agent.agent_type) ||
          !profiles.includes(agent.profile) || declared.has(agent.profile)) {
        throw new Error('Chaque profil doit être présent une fois dans agents avec une typologie valide.');
      }
      declared.add(agent.profile);
    }
    if (declared.size !== profiles.length) {
      throw new Error('Déclarez chaque fichier com.github.copilot/agents/*.agent.md dans agenthub.json.');
    }
    if (!metadata.agents.length && (!agentTypes.includes(metadata.agent_type) || profiles.length)) {
      throw new Error('Un plugin sans profil d’agent doit déclarer agent_type et contenir au moins un skill.');
    }
    validatePackageFiles(files);
    if (!files.some(file => isPackageContentPath(file.path))) {
      throw new Error('Ajoutez au moins un profil d’agent ou un skill au plugin.');
    }
    return { plugin, metadata };
  }

  function agentFrontmatterValue(lines, key) {
    const index = lines.findIndex(line => line.startsWith(`${key}:`));
    if (index < 0) throw new Error(`Le frontmatter de l’agent doit définir « ${key} ».`);
    const raw = lines[index].slice(key.length + 1).trim();
    if (raw === '|' || raw === '|-' || raw === '|+' || raw === '>' || raw === '>-' || raw === '>+') {
      const block = [];
      for (let cursor = index + 1; cursor < lines.length; cursor += 1) {
        const line = lines[cursor];
        if (line.trim() && !/^\s/.test(line)) break;
        block.push(line.trim());
      }
      const value = raw.startsWith('>') ? block.join(' ').trim() : block.join('\n').trim();
      if (!value) throw new Error(`Le frontmatter de l’agent doit définir « ${key} ».`);
      return value;
    }
    if (raw.startsWith('"')) {
      try { return JSON.parse(raw); }
      catch { throw new Error(`Valeur entre guillemets invalide pour « ${key} » dans le frontmatter.`); }
    }
    if (raw.startsWith("'")) {
      if (!raw.endsWith("'")) throw new Error(`Valeur entre guillemets invalide pour « ${key} » dans le frontmatter.`);
      return raw.slice(1, -1).replace(/''/g, "'");
    }
    const value = raw.replace(/\s+#.*$/, '').trim();
    if (!value) throw new Error(`Le frontmatter de l’agent doit définir « ${key} ».`);
    return value;
  }

  function createAgentPlugin({ fileName, content, agentType, visibility, author }) {
    if (typeof fileName !== 'string' || !fileName.toLocaleLowerCase('en').endsWith('.agent.md')) {
      throw new Error('Choisissez un fichier d’agent terminé par .agent.md, pas un fichier .prompt.md.');
    }
    if (typeof content !== 'string' || !content.trim()) {
      throw new Error('Le fichier d’agent doit être un fichier texte UTF-8 non vide.');
    }
    if (!agentTypes.includes(agentType)) throw new Error('Choisissez une typologie d’agent.');
    if (!['public', 'private'].includes(visibility)) throw new Error('Choisissez une visibilité.');
    if (typeof author !== 'string' || !author.trim()) throw new Error('L’équipe propriétaire du marketplace est manquante.');
    const frontmatter = content.match(/^(?:\uFEFF)?---\r?\n([\s\S]*?)\r?\n---(?:\r?\n|$)/);
    if (!frontmatter) {
      throw new Error('Le fichier doit commencer par un frontmatter YAML contenant name et description.');
    }
    const lines = frontmatter[1].split(/\r?\n/);
    const name = agentFrontmatterValue(lines, 'name');
    const description = agentFrontmatterValue(lines, 'description');
    if (typeof name !== 'string' || !name.trim() || typeof description !== 'string' || !description.trim()) {
      throw new Error('Le frontmatter doit définir un nom et une description non vides.');
    }
    const pluginName = name.normalize('NFKD').replace(/[\u0300-\u036f]/g, '')
      .toLocaleLowerCase('en').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');
    if (!pluginName || pluginName.length > 64) {
      throw new Error('Le nom de l’agent doit produire un identifiant de plugin de 1 à 64 caractères.');
    }
    const profile = `com.github.copilot/agents/${pluginName}.agent.md`;
    const plugin = {
      $schema: 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json',
      name: pluginName,
      description,
      version: '1.0.0',
      author: { name: author.trim() },
    };
    const metadata = {
      status: 'published',
      visibility,
      agents: [{ profile, agent_type: agentType }],
    };
    const files = [
      { path: 'plugin.json', content: JSON.stringify(plugin, null, 2) + '\n' },
      { path: 'agenthub.json', content: JSON.stringify(metadata, null, 2) + '\n' },
      { path: 'README.md', content: `# ${name}\n\n${description}\n` },
      { path: profile, content },
    ];
    validatePluginPackage(files);
    return { name, description, plugin, metadata, files };
  }

  function searchText(item) {
    if (item._search === undefined) {
      const contents = (item.files || []).map(file => `${file.path} ${file.content || ''}`);
      const name = item.kind === 'applications' ? item.agent_name || '' : item.name;
      Object.defineProperty(item, '_search', { value: [name, item.description, item.owner,
        String(item.gitlab_project_id || ''), ...item.technologies, item.readme || '', ...contents]
        .join(' ').toLocaleLowerCase('fr'), enumerable: false });
    }
    return item._search;
  }
  function filter(items, kind, query = '', classification = '') {
    const normalized = query.trim().toLocaleLowerCase('fr');
    return items.filter(item => {
      const itemIsAgent = kind === 'agents' &&
        ((item.kind === 'agents' && item.plugin_id) || (item.kind === 'applications' && item.agent_name &&
          agentTypes.includes(item.agent_type)));
      const itemMatchesKind = kind === 'agents' ? itemIsAgent : item.kind === kind;
      const itemClassification = kind === 'agents' ?
        item.agent_type : item.category;
      return itemMatchesKind && (!classification || itemClassification === classification) &&
        searchText(item).includes(normalized);
    });
  }
  function typologyGroups(items, query = '') {
    return agentTypes.map(type => ({ type, count: filter(items, 'agents', query, type).length }));
  }
  function validate(payload) {
    if (!payload || !Array.isArray(payload.items)) throw new Error('Format du catalogue invalide.');
    for (const item of payload.items) {
      if (!['solutions', 'applications', 'agents'].includes(item.kind) || typeof item.id !== 'string' ||
          !Array.isArray(item.files) || !Array.isArray(item.technologies) ||
          typeof item.name !== 'string' || typeof item.readme !== 'string' ||
          typeof item.download !== 'string' || !/^downloads\/[a-z0-9.-]+\.zip$/.test(item.download)) {
        throw new Error('Une fiche du catalogue est invalide.');
      }
    }
    return payload;
  }
  return { agentTypes, unclassifiedAgentType, normalizePackagePath, isPackageContentPath,
    validatePackageFiles, validatePluginPackage, createAgentPlugin, filter, typologyGroups, validate };
})();
```

### `scripts/build_site.py`

```python
from catalog_lib import arguments, build

if __name__ == '__main__':
    args = arguments('Construire le site statique')
    print(build(audience=args.audience))
```

### `scripts/catalog_lib.py`

```python
"""Validation et génération du catalogue, sans accès réseau."""
import argparse
import json
import re
import shutil
import time
import zipfile
from pathlib import Path, PurePosixPath

import yaml

ROOT = Path(__file__).resolve().parents[1]
STATUS_LABELS = {'pending': 'En attente de revue', 'validated': 'Validé', 'needs_work': 'À améliorer',
                 'published': 'Publié'}
AGENT_TYPES = ('Développement', 'Tests/QA', 'Architecture', 'Data', 'Sécurité')
AGENT_PLUGIN_SCHEMA = 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json'


def load_yaml(path):
    data = yaml.safe_load(path.read_text(encoding='utf-8'))
    if not isinstance(data, dict):
        raise ValueError(f'{path}: objet YAML attendu')
    return data


def validate_schema(data, schema):
    """Sous-ensemble JSON Schema employé par les deux schémas de ce projet."""
    if not isinstance(data, dict):
        raise ValueError('Objet attendu')
    for key in schema['required']:
        if key not in data:
            raise ValueError(f'Champ obligatoire manquant : {key}')
    if schema.get('additionalProperties') is False:
        unknown = set(data) - set(schema['properties'])
        if unknown:
            raise ValueError(f'Champs inconnus : {sorted(unknown)}')
    for key, value in data.items():
        rule = schema['properties'][key]
        kind = rule['type']
        valid = {'string': lambda v: isinstance(v, str),
                 'integer': lambda v: type(v) is int,
                 'array': lambda v: isinstance(v, list)}[kind](value)
        if not valid:
            raise ValueError(f'{key}: type attendu {kind}')
        if 'enum' in rule and value not in rule['enum']:
            raise ValueError(f'{key}: valeur interdite')
        if isinstance(value, str):
            if len(value) < rule.get('minLength', 0):
                raise ValueError(f'{key}: valeur vide')
            if 'pattern' in rule and not re.fullmatch(rule['pattern'], value):
                raise ValueError(f'{key}: format invalide')
        if kind == 'integer' and value < rule.get('minimum', value):
            raise ValueError(f'{key}: valeur trop petite')
        if kind == 'array' and any(not isinstance(x, str) or not x.strip() for x in value):
            raise ValueError(f'{key}: liste de textes non vides attendue')


def safe_relative(value):
    p = PurePosixPath(value)
    if not value or p.is_absolute() or '..' in p.parts or '\\' in value:
        raise ValueError(f'Chemin relatif invalide : {value}')
    return p


def files_in(folder):
    for path in sorted(folder.rglob('*')):
        if path.is_symlink():
            raise ValueError(f'Lien symbolique interdit : {path}')
        if path.is_file():
            yield path


def folder_id(folder_name):
    return re.sub(r'[^a-z0-9]+', '-', folder_name.lower()).strip('-')


def validate_package_path(path, relative):
    normalized = relative.casefold()
    if not normalized.startswith('.github/'):
        return
    parts = normalized.split('/')
    section = parts[1]
    if section == 'workflows':
        raise ValueError(f'{path}: .github/workflows est interdit dans un package')
    if normalized in ('.github/agents.md', '.github/copilot-instructions.md'):
        return
    if section not in ('agents', 'skills', 'instructions', 'prompts', 'hooks'):
        raise ValueError(f'{path}: contenu .github non pris en charge')
    if section == 'agents' and not normalized.endswith('.agent.md'):
        raise ValueError(f'{path}: un fichier agent doit se terminer par .agent.md')
    if section == 'instructions' and not normalized.endswith('.instructions.md'):
        raise ValueError(f'{path}: une instruction doit se terminer par .instructions.md')
    if section == 'prompts' and not normalized.endswith('.prompt.md'):
        raise ValueError(f'{path}: un prompt doit se terminer par .prompt.md')
    if section == 'skills' and normalized != '.github/skills/.gitkeep' and len(parts) < 4:
        raise ValueError(f'{path}: une ressource de skill doit être sous .github/skills/<nom>/')


def parse_frontmatter(path):
    parts = path.read_text(encoding='utf-8').split('---', 2)
    if len(parts) != 3 or parts[0].strip():
        raise ValueError(f'{path}: frontmatter YAML manquant')
    metadata = yaml.safe_load(parts[1])
    if not isinstance(metadata, dict):
        raise ValueError(f'{path}: objet YAML attendu dans le frontmatter')
    return metadata


def validate_plugin_files(folder, paths):
    skill_directories = set()
    profiles = {}
    normalized_paths = [path.relative_to(folder).as_posix().casefold() for path in paths]
    if len(normalized_paths) != len(set(normalized_paths)):
        raise ValueError(f'{folder}: chemins dupliqués sans tenir compte de la casse')
    for path in paths:
        relative = path.relative_to(folder).as_posix()
        normalized = relative.casefold()
        if '.github/workflows/' in normalized or normalized.startswith('.github/workflows/'):
            raise ValueError(f'{path}: .github/workflows est interdit dans un plugin')
        if normalized in ('plugin.json', 'agenthub.json', 'readme.md', 'changelog.md',
                          'license', 'license.md', 'license.txt'):
            pass
        elif normalized.startswith('skills/'):
            parts = relative.split('/')
            if len(parts) < 3:
                raise ValueError(f'{path}: une ressource de skill doit être sous skills/<nom>/')
            skill_directory = folder.joinpath(*parts[:2])
            skill_directories.add(skill_directory)
            if path.name.casefold() == 'skill.md':
                metadata = parse_frontmatter(path)
                if (path.parent != skill_directory or not isinstance(metadata.get('description'), str) or
                        not metadata['description'].strip() or
                        metadata.get('name') != path.parent.name):
                    raise ValueError(f'{path}: nom ou description du skill invalide')
        elif normalized.startswith('com.github.copilot/agents/'):
            if len(relative.split('/')) != 3 or not normalized.endswith('.agent.md'):
                raise ValueError(f'{path}: agent attendu sous com.github.copilot/agents/*.agent.md')
            metadata = parse_frontmatter(path)
            if not isinstance(metadata.get('name'), str) or not metadata['name'].strip() or \
                    not isinstance(metadata.get('description'), str) or not metadata['description'].strip():
                raise ValueError(f'{path}: nom ou description de l’agent manquant')
            profiles[relative] = metadata
        else:
            raise ValueError(f'{path}: chemin non pris en charge dans un plugin')
        if path.suffix.lower() == '.md':
            text = path.read_text(encoding='utf-8')
            for target in re.findall(r'\]\(([^\s)]+)\)', text):
                if target.startswith(('https://', 'http://', '#', 'mailto:')):
                    continue
                target = target.split('#')[0]
                resolved = (path.parent / target).resolve()
                if not resolved.is_relative_to(folder.resolve()) or not resolved.exists():
                    raise ValueError(f'{path}: référence locale invalide {target}')
    for skill_directory in skill_directories:
        if not any(path.parent == skill_directory and path.name.casefold() == 'skill.md' for path in paths):
            raise ValueError(f'{skill_directory}: SKILL.md manquant')
    if not profiles and not skill_directories:
        raise ValueError(f'{folder}: ajoutez au moins un profil d’agent ou un skill')
    return profiles


def read_plugins(root=ROOT):
    base = root / 'plugins'
    if base.is_symlink():
        raise ValueError(f'Lien symbolique interdit : {base}')
    if base.exists() and not base.is_dir():
        raise ValueError(f'{base}: dossier attendu')
    marketplace_plugins = []
    agent_entries = []
    marketplace_name = marketplace_settings(root)['name']
    if not base.is_dir():
        return marketplace_plugins, agent_entries
    for folder in sorted(base.iterdir()):
        if folder.is_symlink():
            raise ValueError(f'Lien symbolique interdit : {folder}')
        if not folder.is_dir():
            continue
        paths = list(files_in(folder))
        plugin_path = folder / 'plugin.json'
        catalog_path = folder / 'agenthub.json'
        if not plugin_path.is_file() or not catalog_path.is_file():
            raise ValueError(f'{folder}: plugin.json et agenthub.json sont obligatoires')
        if not (folder / 'README.md').is_file():
            raise ValueError(f'{folder}: README.md obligatoire')
        plugin = json.loads(plugin_path.read_text(encoding='utf-8'))
        if not isinstance(plugin, dict):
            raise ValueError(f'{plugin_path}: objet JSON attendu')
        allowed_plugin_fields = {'$schema', 'name', 'description', 'version', 'author', 'homepage',
                                 'repository', 'license', 'keywords', 'extensions'}
        if set(plugin) - allowed_plugin_fields:
            raise ValueError(f'{plugin_path}: champs inconnus {sorted(set(plugin) - allowed_plugin_fields)}')
        plugin_name = plugin.get('name')
        if (plugin.get('$schema') != AGENT_PLUGIN_SCHEMA or not isinstance(plugin_name, str) or
                not re.fullmatch(r'[a-z0-9](?:[a-z0-9.-]{0,62}[a-z0-9])?', plugin_name) or
                '--' in plugin_name or '..' in plugin_name or plugin_name != folder.name):
            raise ValueError(f'{plugin_path}: schéma ou nom de plugin invalide')
        if not isinstance(plugin.get('description'), str) or not plugin['description'].strip():
            raise ValueError(f'{plugin_path}: description obligatoire')
        version = plugin.get('version')
        if not isinstance(version, str) or not re.fullmatch(r'\d+\.\d+\.\d+', version):
            raise ValueError(f'{plugin_path}: version MAJEUR.MINEUR.CORRECTIF attendue')
        author = plugin.get('author')
        if not isinstance(author, dict) or not isinstance(author.get('name'), str) or not author['name'].strip():
            raise ValueError(f'{plugin_path}: author.name obligatoire')
        if set(author) - {'name', 'email', 'url'} or any(not isinstance(value, str) for value in author.values()):
            raise ValueError(f'{plugin_path}: champs author invalides')
        for field in ('homepage', 'repository', 'license'):
            if field in plugin and not isinstance(plugin[field], str):
                raise ValueError(f'{plugin_path}: {field} doit être une chaîne')
        if 'keywords' in plugin and (not isinstance(plugin['keywords'], list) or
                                     any(not isinstance(word, str) for word in plugin['keywords'])):
            raise ValueError(f'{plugin_path}: keywords doit être une liste de chaînes')
        if 'extensions' in plugin and (not isinstance(plugin['extensions'], dict) or
                                       any(not isinstance(value, dict) for value in plugin['extensions'].values())):
            raise ValueError(f'{plugin_path}: extensions doit contenir des objets par namespace')
        catalog = json.loads(catalog_path.read_text(encoding='utf-8'))
        if not isinstance(catalog, dict) or set(catalog) - {'status', 'visibility', 'agents', 'agent_type'}:
            raise ValueError(f'{catalog_path}: métadonnées de vitrine invalides')
        if catalog.get('status') not in ('draft', 'published') or catalog.get('visibility') not in ('public', 'private'):
            raise ValueError(f'{catalog_path}: status ou visibility invalide')
        agent_specs = catalog.get('agents')
        if not isinstance(agent_specs, list):
            raise ValueError(f'{catalog_path}: agents doit être une liste')
        profiles = validate_plugin_files(folder, paths)
        seen_profiles = set()
        plugin_agents = []
        for spec in agent_specs:
            if not isinstance(spec, dict) or set(spec) != {'profile', 'agent_type'}:
                raise ValueError(f'{catalog_path}: chaque agent doit définir profile et agent_type')
            profile = safe_relative(spec['profile'])
            profile_path = str(profile)
            if (not profile_path.startswith('com.github.copilot/agents/') or
                    profile_path not in profiles or profile_path in seen_profiles):
                raise ValueError(f'{catalog_path}: profil d’agent invalide ou dupliqué : {profile_path}')
            if spec['agent_type'] not in AGENT_TYPES:
                raise ValueError(f'{catalog_path}: agent_type invalide pour {profile_path}')
            seen_profiles.add(profile_path)
            frontmatter = profiles[profile_path]
            agent_id = folder_id(f'{plugin_name}-{Path(profile_path).name[:-len(".agent.md")]}')
            plugin_agents.append({
                'id': agent_id,
                'name': frontmatter['name'],
                'description': frontmatter['description'],
                'owner': author['name'],
                'version': version,
                'visibility': catalog['visibility'],
                'status': catalog['status'],
                'agent_type': spec['agent_type'],
                'agent_profile': profile_path,
                'agent_name': frontmatter['name'],
                'plugin_id': plugin_name,
                'plugin_name': plugin_name,
                'plugin_description': plugin['description'],
                'marketplace_name': marketplace_name,
                'technologies': [],
                'kind': 'agents',
                'source_path': f'plugins/{folder.name}',
                '_folder': folder,
                '_files': paths,
            })
        if seen_profiles != set(profiles):
            raise ValueError(f'{catalog_path}: chaque profil d’agent doit être déclaré dans agents')
        if not agent_specs:
            agent_type = catalog.get('agent_type')
            if agent_type not in AGENT_TYPES:
                raise ValueError(f'{catalog_path}: agent_type requis pour un plugin sans profil d’agent')
            plugin_agents.append({
                'id': folder_id(plugin_name),
                'name': plugin_name,
                'description': plugin['description'],
                'owner': author['name'],
                'version': version,
                'visibility': catalog['visibility'],
                'status': catalog['status'],
                'agent_type': agent_type,
                'agent_name': plugin_name,
                'plugin_id': plugin_name,
                'plugin_name': plugin_name,
                'plugin_description': plugin['description'],
                'marketplace_name': marketplace_name,
                'technologies': [],
                'kind': 'agents',
                'source_path': f'plugins/{folder.name}',
                '_folder': folder,
                '_files': paths,
            })
        if catalog['status'] == 'published':
            marketplace_plugins.append({'folder': folder, 'manifest': plugin, 'catalog': catalog})
            agent_entries.extend(plugin_agents)
    agent_ids = [entry['id'] for entry in agent_entries]
    if len(agent_ids) != len(set(agent_ids)):
        raise ValueError('Deux profils de plugins produisent le même identifiant d’agent')
    return marketplace_plugins, agent_entries


def marketplace_settings(root=ROOT):
    config = load_yaml(root / 'site.yaml')
    name = config.get('marketplace_name', folder_id(config.get('title', 'Agent Hub')))
    owner = config.get('marketplace_owner', config.get('title', 'Agent Hub'))
    description = config.get('marketplace_description', 'Plugins Copilot de l’équipe')
    version = config.get('marketplace_version', '1.0.0')
    if not isinstance(name, str) or not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?', name):
        raise ValueError('marketplace_name doit être un slug kebab-case')
    if not isinstance(owner, str) or not owner.strip():
        raise ValueError('marketplace_owner doit être renseigné')
    if not isinstance(description, str) or not description.strip():
        raise ValueError('marketplace_description doit être renseigné')
    if not isinstance(version, str) or not version.strip():
        raise ValueError('marketplace_version doit être renseigné')
    return {'name': name, 'owner': owner, 'description': description, 'version': version}


def marketplace_document(root=ROOT, audience='public'):
    if audience not in ('public', 'private'):
        raise ValueError('Audience inconnue')
    plugin_records, _ = read_plugins(root)
    settings = marketplace_settings(root)
    plugins = []
    for record in plugin_records:
        if audience == 'public' and record['catalog']['visibility'] != 'public':
            continue
        manifest = record['manifest']
        plugins.append({
            'name': manifest['name'],
            'description': manifest['description'],
            'version': manifest['version'],
            'source': f"./plugins/{record['folder'].name}",
            'author': manifest['author'],
        })
    return {
        'name': settings['name'],
        'owner': {'name': settings['owner']},
        'metadata': {'description': settings['description'], 'version': settings['version']},
        'plugins': plugins,
    }


def generate_marketplace(root=ROOT, audience='public'):
    marketplace = marketplace_document(root, audience)
    target = root / '.github' / 'plugin' / 'marketplace.json'
    if any(path.is_symlink() for path in (root / '.github', target.parent, target)):
        raise ValueError(f'Lien symbolique interdit dans le chemin du marketplace : {target}')
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(marketplace, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    return target


def read_entries(root=ROOT):
    entries = []
    for kind, filename in [('solutions', 'solution.yaml'), ('applications', 'application.yaml'),
                           ('agents', 'agent.yaml')]:
        base = root / kind
        if base.is_symlink():
            raise ValueError(f'Lien symbolique interdit : {base}')
        schema = json.loads((root / 'schemas' / filename.replace('.yaml', '.schema.json'))
                            .read_text(encoding='utf-8'))
        for folder in sorted(base.iterdir()):
            if folder.is_symlink():
                raise ValueError(f'Lien symbolique interdit : {folder}')
            if not folder.is_dir():
                continue
            meta_path = folder / filename
            if not meta_path.is_file():
                if not any(path.is_file() or path.is_symlink() for path in folder.rglob('*')):
                    continue
                raise ValueError(f'{folder}: {filename} manquant')
            meta = load_yaml(meta_path)
            status = meta.get('status', 'published')
            if status not in ('draft', 'published'):
                raise ValueError(f'{folder}: status doit être draft ou published')
            if status == 'draft':
                continue
            try:
                paths = validate_entry(folder, meta, schema)
            except ValueError as error:
                if meta.get('review_status') == 'pending':
                    print(f'Soumission ignorée ({folder.name}) : {error}')
                    continue
                raise
            if kind == 'applications':
                meta.setdefault('agent_type', 'À classifier')
            if 'agent_profile' not in meta:
                profiles = [path.relative_to(folder).as_posix() for path in paths
                            if path.relative_to(folder).as_posix().casefold().startswith('.github/agents/')
                            and path.name.casefold().endswith('.agent.md')]
                if profiles:
                    meta['agent_profile'] = profiles[0]
            entries.append({**meta, 'kind': kind, 'source_path': f'{kind}/{folder.name}',
                            '_folder': folder, '_files': paths})
    _, plugin_agents = read_plugins(root)
    entries.extend(plugin_agents)
    return entries


def validate_entry(folder, meta, schema):
    paths = list(files_in(folder))
    validate_schema(meta, schema)
    if 'gitlab_project_id' in schema['properties'] and 'agent_type' in meta and not meta.get('agent_name'):
        raise ValueError(f'{folder}: agent_name est requis pour classer un agent d’application')
    if meta['id'] != folder_id(folder.name):
        raise ValueError(f'{folder}: id différent du slug du dossier')
    if 'agent_profile' in meta:
        profile = safe_relative(meta['agent_profile'])
        profile_path = str(profile).casefold()
        if not profile_path.startswith('.github/agents/') or not profile_path.endswith('.agent.md'):
            raise ValueError(f'{folder}: profil attendu sous .github/agents/*.agent.md')
        if not (folder / str(profile)).is_file():
            raise ValueError(f'{folder}: profil manquant')
    if not (folder / 'README.md').is_file():
        raise ValueError(f'{folder}: README manquant')
    has_supported_content = False
    skill_directories = set()
    for path in paths:
        relative = path.relative_to(folder).as_posix()
        normalized = relative.casefold()
        validate_package_path(path, relative)
        if normalized in ('.github/agents.md', '.github/copilot-instructions.md'):
            has_supported_content = True
        elif normalized.startswith('.github/agents/') and normalized.endswith('.agent.md'):
            has_supported_content = True
        elif normalized.startswith('.github/skills/') and normalized != '.github/skills/.gitkeep':
            parts = relative.split('/')
            skill_directory = folder.joinpath(*parts[:3])
            skill_directories.add(skill_directory)
            if len(parts) >= 4 and path.name.casefold() == 'skill.md' and path.parent == skill_directory:
                has_supported_content = True
        elif normalized.startswith('.github/instructions/') and normalized.endswith('.instructions.md'):
            has_supported_content = True
        elif normalized.startswith('.github/prompts/') and normalized.endswith('.prompt.md'):
            has_supported_content = True
        elif normalized.startswith('.github/hooks/') and len(normalized.split('/')) > 2:
            has_supported_content = True
        if path.suffix.lower() == '.md':
            text = path.read_text(encoding='utf-8')
            for target in re.findall(r'\]\(([^\s)]+)\)', text):
                if target.startswith(('https://', 'http://', '#', 'mailto:')):
                    continue
                target = target.split('#')[0]
                resolved = (path.parent / target).resolve()
                if not resolved.is_relative_to(folder.resolve()) or not resolved.exists():
                    raise ValueError(f'{path}: référence locale invalide {target}')
        if path.name.casefold() == 'skill.md':
            parts = path.read_text(encoding='utf-8').split('---', 2)
            if len(parts) != 3 or parts[0].strip():
                raise ValueError(f'{path}: frontmatter YAML manquant')
            skill = yaml.safe_load(parts[1])
            if not isinstance(skill, dict) or not skill.get('description') or skill.get('name') != path.parent.name:
                raise ValueError(f'{path}: nom ou description du skill invalide')
    for skill_directory in skill_directories:
        if not any(path.parent == skill_directory and path.name.casefold() == 'skill.md' for path in paths):
            raise ValueError(f'{skill_directory}: SKILL.md manquant')
    if not has_supported_content:
        raise ValueError(f'{folder}: ajoutez au moins un agent, skill, instruction, prompt ou hook dans .github')
    return paths


def read_reviews(root=ROOT, experts=()):
    """Avis déposés par le site sous reviews/<id>/*.json ; seuls les experts déclarés rendent un verdict."""
    result = {}
    base = root / 'reviews'
    if not base.is_dir():
        return result
    for path in sorted(base.glob('*/*.json')):
        try:
            raw = json.loads(path.read_text(encoding='utf-8'))
            rating = raw.get('rating')
            if rating is not None and (type(rating) is not int or not 1 <= rating <= 5):
                rating = None
            login = str(raw.get('author', '')).strip()[:60] or 'Anonyme'
            expert = login in experts
            verdict = raw.get('verdict') if expert and raw.get('verdict') in ('validated', 'needs_work') else None
            result.setdefault(path.parent.name, []).append({
                'author': login, 'expert': expert, 'rating': rating, 'verdict': verdict,
                'comment': str(raw.get('comment', ''))[:2000], 'date': str(raw.get('date', ''))[:30]})
        except (ValueError, AttributeError):
            continue
    return result


def selected_entries(root=ROOT, audience='public'):
    if audience not in ('public', 'private'):
        raise ValueError('Audience inconnue')
    return [e for e in read_entries(root)
            if (e['kind'] == 'solutions' or e.get('plugin_id') or
                (e['kind'] == 'applications' and e.get('agent_name') and e.get('agent_type') in AGENT_TYPES)) and
            (audience == 'private' or e['visibility'] == 'public')]


def public_record(entry):
    return {k: v for k, v in entry.items() if not k.startswith('_')}


def generate(root=ROOT, audience='public'):
    data = [public_record(e) for e in selected_entries(root, audience)]
    target = root / 'catalog' / 'catalog.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps({'items': data}, ensure_ascii=False, indent=2), encoding='utf-8')
    generate_marketplace(root, audience)
    return target


def package(entry, output):
    output.mkdir(parents=True, exist_ok=True)
    filename = f"{entry['kind']}-{entry['id']}-{entry['version']}.zip"
    target = output / filename
    with zipfile.ZipFile(target, 'w', zipfile.ZIP_DEFLATED) as archive:
        for path in entry['_files']:
            relative = path.relative_to(entry['_folder']).as_posix()
            archive.write(path, f"{entry['id']}/{relative}")
        workspace = {'folders': [{'path': '.'}], 'settings': {}}
        archive.writestr(f"{entry['id']}/{entry['id']}.code-workspace", json.dumps(workspace, indent=2))
    return filename


def build(root=ROOT, audience='public'):
    config = load_yaml(root / 'site.yaml')
    url = config.get('repository_url', '')
    if url and not re.fullmatch(r'https://github\.com/[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+', url):
        raise ValueError('repository_url doit être une URL de dépôt GitHub HTTPS, sans token')
    generate_marketplace(root, audience)
    entries = selected_entries(root, audience)
    marketplace_name = marketplace_settings(root)['name']
    plugin_records, _ = read_plugins(root)
    visible_plugins = [record['manifest']['name'] for record in plugin_records
                       if audience == 'private' or record['catalog']['visibility'] == 'public']
    dist = root / 'dist'
    if dist.exists():
        shutil.rmtree(dist)
    shutil.copytree(root / 'frontend', dist)
    data_dir = dist / 'data'
    data_dir.mkdir()
    experts = [str(e) for e in config.get('experts') or []]
    reviews = read_reviews(root, experts)
    records = []
    for entry in entries:
        record = public_record(entry)
        entry_reviews = reviews.get(entry['id'], [])
        verdicts = [r['verdict'] for r in entry_reviews if r['verdict']]
        record['review_status'] = verdicts[-1] if verdicts else entry.get('review_status', 'published')
        record['reviews'] = entry_reviews
        record['download'] = 'downloads/' + package(entry, dist / 'downloads')
        record['readme'] = (entry['_folder'] / 'README.md').read_text(encoding='utf-8')
        record['files'] = []
        for path in entry['_files']:
            relative = path.relative_to(entry['_folder']).as_posix()
            raw = path.read_bytes()
            try:
                content = raw.decode('utf-8') if len(raw) <= 200_000 else None
            except UnicodeDecodeError:
                content = None
            record['files'].append({'path': relative, 'content': content, 'size': len(raw)})
        records.append(record)
    payload = {'title': config.get('title', 'Agent Hub'), 'repository_url': url,
               'branch': config.get('branch', 'main'), 'experts': experts,
               'status_labels': STATUS_LABELS, 'audience': audience,
               'marketplace_name': marketplace_name, 'marketplace_plugins': visible_plugins,
               'marketplace': marketplace_document(root, audience),
               'items': records}
    (data_dir / 'catalog.json').write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding='utf-8')
    (dist / '.nojekyll').touch()
    stamp = str(int(time.time()))
    index = dist / 'index.html'
    index.write_text(re.sub(r'((?:src|href)="(?:js|css)/[^"?]+\.(?:js|css))"', rf'\1?v={stamp}"',
                            index.read_text(encoding='utf-8')), encoding='utf-8')
    return dist


def arguments(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument('--audience', choices=['public', 'private'], default='public')
    return parser.parse_args()
```

### `.github/workflows/validate.yml`

```yaml
name: Validate

on:
  push:
  pull_request:

jobs:
  validate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with:
          python-version: "3.12"
      - run: pip install -r requirements.txt
      - run: python -m unittest discover -s tests -v
      - run: python scripts/generate_catalog.py
      - run: git diff --exit-code -- .github/plugin/marketplace.json
      - run: python scripts/validate_catalog.py
```

### `.github/workflows/deploy-pages.yml`

```yaml
name: Deploy catalog site

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  build:
    runs-on: ubuntu-latest
    steps:
      - name: Récupérer le dépôt
        uses: actions/checkout@v4

      - name: Configurer Python
        uses: actions/setup-python@v5
        with:
          python-version: "3.12"

      - name: Installer les dépendances Python
        run: python -m pip install -r requirements.txt

      - name: Valider le catalogue
        run: python scripts/validate_catalog.py

      - name: Construire le site
        run: python scripts/build_site.py --audience public

      - name: Configurer GitHub Pages
        uses: actions/configure-pages@v5

      - name: Préparer le site pour publication
        uses: actions/upload-pages-artifact@v3
        with:
          path: dist

  deploy:
    needs: build
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - name: Publier sur GitHub Pages
        id: deployment
        uses: actions/deploy-pages@v4
```

### `.github/plugin/marketplace.json` — état généré actuel

Le dépôt ne contient pas encore de plugin publié ; le marketplace généré est donc vide :

```json
{
  "name": "agent-hub",
  "owner": {
    "name": "Agent Hub"
  },
  "metadata": {
    "description": "Plugins Copilot de l’équipe",
    "version": "1.0.0"
  },
  "plugins": []
}
```

