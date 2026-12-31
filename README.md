# Agent Hub

Portail statique en français pour découvrir des **solutions partageables** et des **plugins GitHub Copilot CLI classés par typologie**. Les plugins de `plugins/` alimentent à la fois la vitrine et le marketplace officiel dans `.github/plugin/marketplace.json`.

Les anciennes entrées `applications/` et `agents/` restent validées pour compatibilité. Une application n’apparaît que si son `agent_name` et sa typologie sont valides ; elle n’est pas ajoutée au Marketplace Copilot. Les anciens packages `agents/` ne sont pas affichés.

## Fonctionnalités

- Basculer entre solutions et plugins. L’onglet Agents affiche d’abord les typologies — **Développement**, **Tests/QA**, **Architecture**, **Data** et **Sécurité** — puis les agents et plugins correspondants.
- Proposer un dossier de structure libre ; Agent Hub conserve ses fichiers et prépare les composants Copilot CLI compatibles lorsqu’un seul dossier `.github/` est présent.
- Générer le marketplace Copilot CLI depuis les plugins publiés ; la CI vérifie que `.github/plugin/marketplace.json` est à jour.
- Copier depuis une fiche les commandes Copilot CLI pour ajouter le marketplace, installer le plugin et le mettre à jour.
- Rechercher dans les noms, descriptions, propriétaires, identifiants GitLab, technologies, README et contenus texte des fichiers.
- Parcourir des cartes avec technologies, statut de revue et moyenne des notes lorsqu’elles existent ; afficher un message adapté quand le catalogue est vide ou qu’aucun résultat ne correspond.
- Ouvrir une fiche détaillée avec ses métadonnées, son README, la liste des fichiers et leur aperçu texte. Copier le contenu d’un fichier texte depuis l’aperçu.
- Consulter les avis et les verdicts experts ; les entrées en attente de revue affichent un avertissement.
- Télécharger le dossier complet en ZIP, avec un fichier `.code-workspace`.
- Ouvrir le dépôt à cloner dans VS Code, ou saisir un chemin local pour ouvrir le package et, s’il existe, son profil d’agent. Ces liens ouvrent des ressources ; ils n’exécutent pas l’agent.
- Utiliser le guide intégré et basculer entre les thèmes clair et sombre ; le choix du thème est conservé dans le navigateur.
- Soumettre un package depuis le formulaire web sans préparer de plugin ; la validation Python/CI vérifie les profils, skills et chemins avant fusion.
- Préparer localement un brief de création et tester l’interface de discussion avec des exemples de questions sur la création, le catalogue et les audits. Le chatbot et ses recommandations ne sont pas encore connectés à une IA, au catalogue ou aux rapports d’audit ; aucun message n’est envoyé.
- L’interface indique Capgemini Generative Engine comme API envisagée, sans connexion ni clé configurée. L’intégration nécessitera la spécification de l’API et un backend pour protéger les identifiants.
- Les solutions et anciennes entrées d’application gardent leur flux de pull request historique ; les plugins ne sont visibles qu’après revue et fusion.

Le site ne possède ni backend applicatif ni authentification utilisateur. GitHub héberge le code, les pull requests et, si activé, le site statique.

## Prérequis

- Python 3.10 ou supérieur (3.12 dans les workflows).
- Node.js 18 ou supérieur uniquement pour le test JavaScript du frontend ; aucun `npm install` n’est nécessaire.
- Un compte GitHub avec droits d’écriture pour soumettre un agent depuis le site.
- Un dépôt GitHub configuré pour publier avec GitHub Pages.

## Installation et démarrage local

À la racine du projet :

```bash
python -m venv .venv
```

Activer l’environnement :

```bash
# macOS / Linux
source .venv/bin/activate
```

```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1
```

Puis :

```bash
python -m pip install -r requirements.txt
python scripts/validate_catalog.py
python -m unittest discover -s tests -v
node tests/frontend.test.cjs
python scripts/build_site.py
python -m http.server 8000 --directory dist
```

Ouvrir <http://localhost:8000>. Ne pas ouvrir `index.html` par double-clic : le frontend charge `data/catalog.json` via HTTP.

### Tests seuls

```bash
python scripts/validate_catalog.py
python -m unittest discover -s tests -v
node tests/frontend.test.cjs
```

Le test JavaScript utilise uniquement les modules intégrés à Node.js ; aucune dépendance npm n’est requise.

## Organisation

| Dossier | Rôle |
|---|---|
| `frontend/` | Interface : `index.html`, styles, scripts JavaScript et logo. |
| `solutions/` | Solutions partageables ; une entrée par dossier avec `solution.yaml`. |
| `applications/` | Agents associés à des applications ; une entrée par dossier avec `application.yaml`. |
| `agents/` | Ancien format YAML conservé pour compatibilité et validation ; les nouvelles publications utilisent `plugins/`. |
| `plugins/` | Plugins Copilot CLI : un dossier par plugin avec `plugin.json`, `agenthub.json`, `README.md`, des skills et/ou profils d’agents. |
| `.github/plugin/marketplace.json` | Catalogue officiel des plugins Copilot CLI, généré depuis `plugins/`. |
| `schemas/` | Schémas JSON des manifests historiques de solutions, applications et packages d’agents. |
| `scripts/` | Validation, génération de l’index, packaging ZIP et construction du site. |
| `tests/` | Tests Python et JavaScript ; les fixtures sont créées dans des répertoires temporaires. |
| `reviews/` | Avis JSON associés aux identifiants des entrées, si le dossier est présent. |
| `.github/workflows/` | Validation continue, déploiement GitHub Pages et un workflow de publication encore placeholder. |
| `site.yaml` | Titre, URL et branche du dépôt, ainsi que les logins experts. |
| `catalog/` | Index léger généré par `scripts/generate_catalog.py` et suivi dans Git. |
| `dist/` | Site prêt à publier généré par `scripts/build_site.py` ; ignoré par Git. |
| `build/` | Archives créées séparément par `scripts/package_content.py` ; ignoré par Git. |

### Architecture

1. `scripts/catalog_lib.py` valide les entrées historiques et les plugins de `plugins/`, puis associe les profils aux typologies via `agenthub.json`.
2. `scripts/generate_catalog.py` produit `catalog/catalog.json` et `.github/plugin/marketplace.json` depuis les mêmes dossiers.
3. `scripts/package_content.py` prépare les ZIP séparément dans `build/downloads/`.
4. `scripts/build_site.py` reconstruit `dist/` à partir de `frontend/`, des entrées valides, de leurs avis et de leurs archives. Le site charge ensuite `dist/data/catalog.json`.

Le frontend est statique : il ne lit pas les dossiers sources à l’exécution et n’a pas besoin d’un serveur API.

## Créer et installer un plugin Copilot CLI

Un plugin est un dossier autonome. L’arborescence est préservée dans les ZIP et dans les soumissions :

```text
plugins/review-tools/
├── plugin.json
├── agenthub.json
├── README.md
├── com.github.copilot/
│   └── agents/
│       └── reviewer.agent.md
└── skills/
    └── review-checklist/
        ├── SKILL.md
        └── references/
            └── checklist.md
```

`plugin.json` suit le manifeste Agent Plugins 1.0.0 utilisé par Copilot CLI. Le schéma standard est fermé ; les typologies propres à Agent Hub se trouvent séparément dans `agenthub.json` :

```json
{
  "$schema": "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json",
  "name": "review-tools",
  "description": "Outils de revue de code.",
  "version": "1.0.0",
  "author": { "name": "Équipe plateforme" }
}
```

Pour associer un ou plusieurs profils `.agent.md` à leurs typologies :

```json
{
  "status": "published",
  "agents": [
    {
      "profile": "com.github.copilot/agents/reviewer.agent.md",
      "agent_type": "Sécurité"
    }
  ]
}
```

Un package sans profil peut utiliser `"agents": []` et définir une typologie au niveau du package, par exemple `"agent_type": "Tests/QA"`. Les valeurs reconnues sont `Développement`, `Tests/QA`, `Architecture`, `Data` et `Sécurité`. Il faut au moins un profil, un skill avec son `SKILL.md` ou un fichier dans `.github/`. Sans profil ni skill compatible, le package est disponible dans la vitrine et en ZIP, mais pas dans le marketplace Copilot CLI. Les hooks, scripts et configurations MCP conservés sous `.github/` ne sont pas automatiquement activés par le plugin ; `.github/workflows/` est interdit. `status: draft` exclut le package du marketplace et de la vitrine.

### Gouvernance des plugins

Chaque plugin peut déclarer dans `agenthub.json` une gouvernance commune à tous ses agents :

```json
"governance": {
  "business_owner": "Équipe produit",
  "technical_owner": "Équipe plateforme",
  "criticality": "medium",
  "review_due": "2027-12-31"
}
```

Les responsables sont des noms d'équipes ou de personnes ; la criticité vaut `low`, `medium` ou `high`. La date indique l'échéance de la prochaine revue, au format `AAAA-MM-JJ`. Elle est considérée dépassée à partir du lendemain, selon la date locale de la machine exécutant le contrôle. Ne renseignez pas de responsables ou de dates fictifs.

La validation rejette les champs inconnus ou les valeurs mal formées. La CI produit un rapport des champs manquants et des revues échues pour les plugins `published`. Pendant la migration, ces écarts ne bloquent pas la publication et les soumissions existantes restent compatibles. Pour imposer le contrôle après renseignement des données :

```bash
python scripts/audit_agent_governance.py --strict
```

Cette commande échoue si un plugin publié présente un écart ; remplacez la commande sans option dans `validate.yml` par cette variante une fois le catalogue régularisé. Les brouillons ne sont pas signalés dans le rapport. Les métadonnées sont déclaratives : elles ne prouvent ni qu'une revue a eu lieu ni qu'une personne a approuvé le plugin. Configurez les règles de protection de branche et les approbations GitHub séparément.

Avant la pull request, lancer :

```bash
python scripts/validate_catalog.py
python scripts/generate_catalog.py
python -m unittest discover -s tests -v
```

Inclure le fichier `.github/plugin/marketplace.json` généré dans la même pull request. La CI échoue si ce fichier ne correspond pas aux plugins sources. Après approbation et fusion, ajouter le marketplace une seule fois dans GitHub Copilot CLI, puis utiliser les commandes affichées sur chaque fiche :

```bash
copilot plugin marketplace add OWNER/REPOSITORY
copilot plugin install review-tools@agent-hub
copilot plugin update review-tools
```

Le nom du marketplace est `marketplace_name` dans `site.yaml`, ou le slug du titre du site par défaut. L’installation Copilot CLI est gérée par le client Copilot ; elle ne copie pas le plugin dans le `.github/` du dépôt applicatif.

## Relier le dépôt GitHub

Dans `site.yaml`, renseigner l’URL du vrai dépôt, sans suffixe `.git` :

```yaml
title: Agent Hub
repository_url: https://github.com/VOTRE-COMPTE/agent-factory
```

Si l’URL est vide, le site explique que le dépôt doit être configuré et ne propose pas de faux bouton de clonage.

## Ajouter les métadonnées de vos contenus

Les schémas YAML historiques sont définis dans `schemas/solution.schema.json`, `schemas/application.schema.json` et `schemas/agent.schema.json`. Les nouveaux plugins suivent `plugin.json` et `agenthub.json`, décrits dans la section précédente.

| Champ | Usage |
|---|---|
| `id` | Identifiant en minuscules avec tirets, correspondant au slug du nom de dossier. |
| `name`, `description`, `owner` | Informations affichées sur la fiche. |
| `version` | Version courante au format MAJEUR.MINEUR.CORRECTIF. |
| `status` | `draft` pour exclure un brouillon du catalogue, `published` pour valider et inclure l’entrée. Sans valeur, l’entrée est considérée publiée. |
| `category` | Catégorie métier des solutions et applications. |
| `agent_type` | Typologie des anciens formats YAML : `Développement`, `Tests/QA`, `Architecture`, `Data` ou `Sécurité`. Pour les plugins, la typologie est déclarée dans `agenthub.json`. |
| `agent_name` | Champ historique des entrées d’application. Ces entrées ne sont pas publiées dans l’onglet Marketplace. |
| `technologies` | Liste de technologies. |
| `agent_profile` | Chemin relatif vers un profil `.github/agents/<nom>.agent.md`, facultatif si un autre contenu pris en charge est présent. |
| `gitlab_project_id` | Entier positif, uniquement pour une application. |

Les solutions utilisent `solutions/<id>/solution.yaml`. Les anciens formats `applications/<id>/application.yaml` et `agents/<id>/agent.yaml` restent lisibles pour faciliter la transition. Les solutions et plugins alimentent les catalogues ; une application historique n’est publiée sur le site que si son nom d’agent et sa typologie sont valides. Les packages autonomes historiques sous `agents/` ne sont pas publiés.

Les emplacements pris en charge comprennent `.github/agents/*.agent.md`, `.github/skills/<nom>/SKILL.md` et ses ressources, `.github/instructions/*.instructions.md`, `.github/prompts/*.prompt.md`, `.github/hooks/`, `.github/AGENTS.md` et `.github/copilot-instructions.md`. Les dossiers non nécessaires peuvent être absents. `.github/workflows/` est interdit dans un package. Les hooks et scripts sont empaquetés comme fichiers ; le site ne les exécute pas et ne réalise pas leur audit de sécurité.

L’identifiant `id` doit correspondre au slug du nom de dossier. Un `agent_profile` indiqué doit pointer vers un fichier existant sous `.github/agents/` et se terminer par `.agent.md`. Les fichiers et sous-dossiers sont conservés dans le catalogue et les archives ZIP avec leurs chemins relatifs.

Exemple historique d’entrée d’application (compatibilité seulement, pas une contribution Marketplace) :

```yaml
id: mon-agent
name: Mon application
agent_name: Assistant de modernisation
description: Aide à analyser et faire évoluer le projet.
owner: Équipe plateforme
version: 1.0.0
category: Modernisation
agent_type: Développement
technologies:
  - Python
agent_profile: .github/agents/mon-agent.agent.md
gitlab_project_id: 123
status: published
```

Les solutions utilisent `solutions/<id>/solution.yaml`. Une pull request peut encore contenir une entrée `applications/` pour maintenir les anciennes données, mais les nouveaux agents doivent être ajoutés sous `plugins/`.

Exemple historique de manifest de package autonome sans profil `.agent.md` :

```yaml
id: verifier-commandes
name: Vérificateur de commandes
description: Vérifie les cas de test associés aux commandes.
owner: Équipe plateforme
version: 1.0.0
agent_type: Tests/QA
technologies:
  - Python
status: published
```

Le dossier correspondant doit contenir `README.md` et au moins un fichier reconnu. Pour un nouveau plugin skill-only, utilisez plutôt `plugins/<nom>/skills/<nom>/SKILL.md` et ajoutez `agent_type` dans `agenthub.json`.

La validation JSON Schema du MVP est implémentée dans `validate_schema()` avec le sous-ensemble utilisé par les schémas : types, champs requis, propriétés supplémentaires, formats par expression régulière, minimum, longueur et enums. Si vous enrichissez les schémas avec d’autres règles, enrichissez ce validateur ou utilisez une bibliothèque JSON Schema complète.

## Publication sur GitHub Pages

1. Créer le dépôt GitHub puis y pousser **tous** les fichiers, y compris `.github/` et les `.gitkeep` des dossiers vides.
2. Renseigner `repository_url` dans `site.yaml`.
3. Dans GitHub, ouvrir **Settings → Pages → Build and deployment → Source → GitHub Actions**.
4. Fusionner ou pousser sur `main`. Le workflow `deploy-pages.yml` valide les entrées, construit le site, puis publie uniquement `dist/`. Les tests sont exécutés séparément par `validate.yml`.
5. L’URL publiée est visible dans l’environnement `github-pages` et dans le workflow.

Le site fonctionne également sous un chemin de dépôt (`/agent-factory/`) : les assets et données utilisent des chemins relatifs.

Le workflow `validate.yml` vérifie les changements lors des push et pull requests. `deploy-pages.yml` construit le catalogue sur `main` ou à la demande, puis publie `dist/`. `publish-catalog.yml` est actuellement un placeholder manuel et n’effectue pas de publication.

### Porte qualité des agents

Sur chaque pull request, le job **Agent Quality Gate** vérifie les packages modifiés (`plugins/`, `solutions/`, `applications/`, `agents/`), y compris les brouillons, en appliquant le script et les règles de la branche cible. Le rapport est visible dans **Checks → Agent Quality Gate → Summary**, avec le critère, le fichier et la ligne lorsqu’elle est disponible. Le job est en **mode informatif** : ses erreurs, ses avertissements et ses éventuelles erreurs d'exécution ne bloquent pas la PR. Les mentions « publication bloquée » dans le rapport indiquent des erreurs à corriger, mais ne bloquent pas la fusion dans ce mode. Le contrôle statique ne teste pas le comportement de l’agent et ne remplace pas la revue humaine.

Pour rendre ce contrôle bloquant, supprimer `continue-on-error: true` au niveau du job dans `.github/workflows/agent-quality-gate.yml`, puis configurer une règle GitHub sur `main` (**Settings → Rules → Rulesets**) : exiger une pull request, les checks `validate` et **Agent Quality Gate** sur une branche à jour, ainsi que l’approbation d’un propriétaire du code déclaré dans [`.github/CODEOWNERS`](.github/CODEOWNERS). Éviter les contournements et ajouter un deuxième expert habilité si le propriétaire actuel soumet lui-même une PR.

Avant de soumettre un nouveau package, on peut lancer le même contrôle localement :

```bash
python scripts/agent_quality_gate.py --entries plugins/mon-plugin
```

Les seuils, listes d’autorisation et sévérités sont définis dans [`quality-gate.yaml`](quality-gate.yaml).

Les règles de sécurité (vol d’identifiants, exfiltration, obfuscation, persistance, désactivation de protections, abus d’autonomie, chaîne d’approvisionnement, exécution de code, injection SQL) sont des expressions régulières déclarées dans la section `security.rules` de `quality-gate.yaml` : chaque règle a un identifiant, une catégorie, une sévérité (`error` ou `warning`) et, avec `judge: false`, peut être exclue du juge. Elles s’appliquent à tous les fichiers texte de l’entrée, en plus des contrôles d’injection de prompt et de commandes dangereuses du script.

En CI, le contrôle est lancé avec `--llm-judge` : le juge LLM Agent Hub ([scripts/llm_judge.py](scripts/llm_judge.py)) relit les **erreurs jugeables** (injection de prompt, commandes dangereuses, règles `security` avec `judge: true`), regroupées par fichier et par règle : un seul appel par groupe, au plus `judge.max_findings` appels par analyse, avec `temperature` 0. Il reçoit toujours le **fichier complet** (lignes numérotées) et les lignes signalées ; un fichier de plus de 600 lignes ou de 60 000 caractères, ou un constat sans numéro de ligne, n’est pas jugé et reste bloquant. Il répond « menace réelle » ou « faux positif », avec une confiance de 1 à 5 et une raison. Un constat est **rétrogradé en avertissement** seulement si le juge conclut à un faux positif avec une confiance d’au moins `judge.min_confidence` (5 par défaut). Le contributeur contrôle le fichier jugé et peut tenter de manipuler le modèle : le rapport signale chaque rétrogradation (« Revue CODEOWNER requise »), qu’un propriétaire déclaré dans `.github/CODEOWNERS` doit valider avant la fusion. Cette validation n’est **pas imposée** par le dépôt : tant que le ruleset de `main` n’active pas **Require review from Code Owners** (et que le job reste informatif), une rétrogradation abusive peut être fusionnée sans revue. Secrets, données personnelles et caractères Unicode invisibles ne sont jamais jugés. Une réponse invalide ou tronquée, une erreur d’API ou la limite atteinte laissent le constat bloquant ; après une erreur d’API, le juge n’envoie plus d’appel. Le contenu, traité comme donnée non fiable, est envoyé directement à l’API Capgemini. Sans `--llm-judge`, le script n’accède pas au réseau. Le workflow utilise l’environnement GitHub `agent-supervision` : configurez-y le secret `CAPGEMINI_API_KEY`, la variable `CAPGEMINI_MODEL` et des approbations requises pour que le job accède au secret. Le contenu de la PR reste traité comme donnée ; seuls les scripts et les règles de la branche cible sont exécutés. Ce contrôle est best-effort, pas une certification de sécurité.

### Supervision agentique locale

`scripts/agent_supervision.py` exécute Agent Quality Gate (sans juge LLM) sur un package présent localement, puis transmet leurs résultats, les fichiers texte UTF-8 du package et `quality-gate.yaml` à trois agents IA (sécurité, conformité et qualité). Un quatrième appel consolide leurs réponses et les constats statiques, sans renvoyer les fichiers ni les règles. Le rapport JSON conserve séparément les constats statiques et les analyses IA ; il reste informatif et nécessite une revue humaine. Le superviseur ne modifie ni ne masque les constats statiques et ne fusionne aucune PR.

La commande utilise l’API OpenAI-compatible Capgemini avec une authentification Bearer supposée. Il faut Python 3.11 ou supérieur et les dépendances de `requirements.txt`. Configurer `CAPGEMINI_MODEL` et `CAPGEMINI_API_KEY` dans l’environnement local, sans placer la clé dans le dépôt. Par exemple, sous PowerShell :

```powershell
$env:CAPGEMINI_MODEL = "IDENTIFIANT_DU_MODELE"
$cle = Read-Host "Clé API" -AsSecureString
$env:CAPGEMINI_API_KEY = [System.Net.NetworkCredential]::new("", $cle).Password
python scripts\agent_supervision.py --entry plugins\mon-plugin --report build\supervision.json --autoriser-envoi
```

En cas de HTTP 429 ou 503, le script réessaie en respectant `Retry-After` si l’API l’indique. Si le délai demandé dépasse 60 secondes, il arrête l’analyse et demande de relancer plus tard plutôt que de rappeler l’API trop tôt.

Le rapport doit être un nouveau fichier situé hors du package ; un échec produit un rapport `incomplet` et un code de sortie non nul. Il peut contenir des informations sensibles : ne pas le publier sans revue. Les fichiers binaires ou non UTF-8 sont signalés comme non analysés par les agents IA ; le contenu texte au-delà de 100 Ko interrompt le traitement.

**Confidentialité :** `--autoriser-envoi` confirme l’envoi externe du contenu et des règles à l’API, après vérification de leur autorisation. Même si Agent Quality Gate signale un secret, une donnée personnelle ou un domaine/IP interne, ses constats sont conservés dans le contexte et la supervision continue vers l’API : vérifier impérativement les fichiers avant l’envoi. Tester d’abord avec des données fictives. Les règles de conformité disponibles se limitent à `quality-gate.yaml` ; aucune base documentaire n’est connectée. Cette commande ne met pas en place de backend web et n’est pas connectée à l’interface.

### Supervision agentique dans GitHub Actions

Le workflow `.github/workflows/agent-supervision.yml` est prévu pour les PR modifiant les dossiers de contenu. Après approbation de l’environnement GitHub, il analyse chaque package ajouté ou modifié avec les règles, les scripts et les messages système de la branche cible. Le contenu de la PR est traité comme donnée, sans exécuter ses scripts. Les SHA de la base et de la contribution sont vérifiés après approbation : s’ils ont changé, il faut un nouvel événement de PR avant de relancer.

**Configuration obligatoire avant de déposer une clé :**

1. Dans **Settings → Environments**, créer `agent-supervision` et configurer des **required reviewers** pour exiger une approbation avant le démarrage du job. Limiter les branches autorisées à la branche cible de confiance.
2. Vérifier que le plan GitHub et la visibilité du dépôt permettent effectivement cette protection. Si les approbations ne sont pas disponibles, ne pas configurer le secret : le YAML seul ne garantit pas une approbation.
3. Ajouter le secret `CAPGEMINI_API_KEY` **dans cet environnement uniquement**, et la variable d’environnement GitHub `CAPGEMINI_MODEL`. Ne pas ajouter la clé au code ni aux secrets généraux du dépôt.
4. Protéger la branche cible et exiger une revue des propriétaires de code pour les workflows, scripts et règles de supervision. Les entrées `CODEOWNERS` ne suffisent pas sans règle de protection GitHub.
5. Avant chaque approbation, examiner les fichiers et confirmer qu’ils peuvent être transmis à l’API Capgemini. Les détecteurs sont incomplets et les contenus peuvent contenir des instructions malveillantes.

Le job reste **non bloquant** en mode test et s’exécute sur un runner `self-hosted` (avec `shell: python`, compatible Windows et Linux) ayant accès au réseau autorisé pour joindre l’API Capgemini ; les erreurs sont visibles dans ses étapes et son résumé. Pour chaque package, le résumé affiche les synthèses et constats des agents, avec leurs preuves et recommandations ; le JSON complet, analyses statiques comprises, est dépliable séparément. Si le résumé dépasse la limite GitHub de 1 Mio par étape, il indique explicitement les omissions : consulter alors l’artefact JSON. Les rapports JSON sont également publiés comme artefact GitHub pendant sept jours. Le résumé et l’artefact peuvent contenir des données sensibles : vérifier les accès du dépôt et ne pas utiliser de données confidentielles dans un dépôt public. L’approbation n’est pas une certification de sécurité. Le workflow `pull_request_target` et les scripts sont chargés depuis la branche cible : la PR qui les introduit ne les exécutera qu’après leur fusion et lors d’un nouvel événement ou d’une nouvelle PR.

### Confidentialité

Le site inclut les entrées publiées, avec leurs README et ressources. Les anciens champs `visibility`, lorsqu’ils existent, sont ignorés et ne limitent plus la publication.

Un dépôt GitHub privé ne rend pas automatiquement son site Pages privé. Configurez les restrictions d’accès de l’hébergement si nécessaire et vérifiez les contenus avant publication.

## Fonctionnement des scripts

```bash
# Valider les entrées
python scripts/validate_catalog.py

# Générer le catalogue léger et le manifeste Marketplace
python scripts/generate_catalog.py

# Préparer les ZIP séparément, sous build/downloads/
python scripts/package_content.py

# Construire frontend + catalogue détaillé + ZIP sous dist/
python scripts/build_site.py
```

Le build lit directement les dossiers sources : inutile de lancer les deux commandes précédentes avant `build_site.py`. Un nouveau build recrée entièrement `dist/` pour supprimer les anciennes données. Les scripts avec un nom historique en tirets (`generate-catalog.py`, `package-agent.py`, `validate-catalog.py`) sont des placeholders, pas les commandes actives.

### Statuts et revue

- `status: draft` exclut l’entrée du catalogue ; `status: published` permet son inclusion après validation.
- `review_status: pending` signale une soumission en attente de revue. Les avis peuvent contenir `author`, `rating` (de 1 à 5), `comment`, `date` et, pour les experts autorisés, `verdict` (`validated` ou `needs_work`).
- Les logins autorisés à rendre un verdict sont définis dans `experts` de `site.yaml`.
- Les anciennes fiches `applications/` et packages `agents/` ne sont pas affichés dans l’onglet des plugins.

Le contrôle des champs des manifests est un sous-ensemble de JSON Schema implémenté dans `validate_schema()`. Les références Markdown des composants adaptés doivent rester dans le dossier de l’entrée ; les fichiers originaux sous `source/` sont conservés sans validation de leurs liens Markdown. Aucun lien symbolique n’est accepté. Les skills adaptés doivent avoir un `SKILL.md` avec un frontmatter YAML dont le nom correspond au dossier du skill.

### Soumission depuis le site

Pour proposer un agent, sélectionnez un dossier, puis renseignez le nom, la description et la typologie. Ses fichiers et leurs chemins relatifs sont conservés sous `source/` dans le package, même lorsqu’ils se trouvent à la racine ou dans des sous-dossiers. Les dossiers vides ne sont pas transmis par la sélection de fichiers du navigateur. Les fichiers `.github/workflows/` restent interdits, même dans un sous-dossier. Le README UTF-8 situé à la racine, ou unique dans le dossier sélectionné, est affiché sur la fiche ; sinon une notice est affichée et les README originaux restent dans le ZIP.

Lorsqu’un seul dossier `.github/` est présent dans l’arborescence, ses profils directement sous `agents/*.agent.md` sont copiés sous `com.github.copilot/agents/` et les dossiers de skills ayant un fichier `SKILL.md` sont copiés sous `skills/`. Les dossiers sans `SKILL.md` restent uniquement sous `source/`. Les références locales des composants adaptés doivent être vérifiées après copie. La CI exige pour chaque profil adapté un frontmatter YAML `name` et `description`, et un `SKILL.md` valide pour chaque skill. Si plusieurs dossiers `.github/` sont présents, aucune adaptation automatique n’est faite afin d’éviter les conflits.

Les autres fichiers, notamment prompts, instructions, hooks et configurations MCP, restent sous `source/` pour récupération et installation manuelles via le ZIP ; ils ne sont pas activés automatiquement par le plugin. Sans composant adapté, le package n’est pas ajouté au marketplace et aucune commande Copilot CLI n’est affichée. Les scripts des skills peuvent être utilisés par un client après installation : tous les scripts, hooks et serveurs MCP nécessitent une revue renforcée. Agent Hub génère les manifests et un `CHANGELOG.md` initial, crée une branche `publication/<id>-…` contenant tous les fichiers en un seul commit, puis ouvre une pull request ; la CI ne voit donc jamais un package partiellement envoyé. La publication intervient après revue et fusion.

Le formulaire demande un jeton GitHub fine-grained limité au dépôt, avec les permissions **Contents** et **Pull requests** en écriture. Le jeton est conservé dans le `localStorage` de ce navigateur et envoyé à l’API GitHub pour créer la branche et la pull request ; il n’est pas inclus dans le code source. Ne pas utiliser un jeton partagé ou trop permissif ; le supprimer du stockage après usage. Chaque fichier est limité à 200 Ko. Les solutions et anciennes entrées d’application utilisent encore leur flux de pull request historique.

## Ouvrir dans VS Code

- Pour un plugin : préférer les commandes `copilot plugin marketplace add`, `copilot plugin install` et `copilot plugin update` affichées sur sa fiche.
- Avec un dépôt configuré : le bouton VS Code propose le clonage du dépôt complet, pas l’installation d’un plugin.
- Après clonage : ouvrir le sous-dossier de la solution ou du plugin indiqué dans la fiche. Le clonage ne sélectionne pas automatiquement le profil Copilot.
- Avec une copie déjà installée : renseigner son chemin local complet pour ouvrir le profil ou le dossier.
- Le ZIP reste une alternative ; il contient un fichier `.code-workspace` permettant d’ouvrir le dossier extrait.
- Le ZIP est une archive de consultation des fichiers du plugin ; l’installation et la mise à jour officielles se font avec Copilot CLI.

Le MVP ne promet pas une installation silencieuse dans un projet local : cette opération nécessiterait un composant local supplémentaire. Aucun lien n’installe automatiquement un agent ni ne lance ses scripts.

## Limites du MVP

- Catalogue statique reconstruit à chaque publication, pas de backend ni d’authentification applicative.
- L’installation dans un projet destinataire, la détection et la résolution de conflits de fichiers, la mise à jour et la désinstallation d’un package ne sont pas encore fournies.
- Les hooks et scripts inclus dans les packages ne sont pas exécutés par le portail ; leur revue approfondie et les règles spécifiques aux configurations MCP restent à définir.
- Version courante seulement dans le catalogue ; l’historique reste dans Git et les CHANGELOG des entrées.
- Les README et fichiers sont affichés en texte brut pour empêcher l’injection de HTML provenant des contenus.
- Prévisualisation des fichiers UTF-8 limitée à 200 Ko par fichier. Les fichiers binaires et les fichiers plus grands restent disponibles dans les ZIP.
- Certaines entrées sont des démonstrations ou attendent encore leurs métadonnées et instructions définitives ; les relire avant utilisation réelle. Les tests utilisent des fixtures synthétiques temporaires.

## Documentation de référence

- [Workflows GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [Accès privé à GitHub Pages](https://docs.github.com/en/enterprise-cloud@latest/pages/getting-started-with-github-pages/changing-the-visibility-of-your-github-pages-site)
- [Liens d’ouverture VS Code](https://code.visualstudio.com/docs/configure/command-line#_opening-vs-code-with-urls)

Le logo inclus provient du site Capgemini ; utiliser cet habillage dans le cadre de votre projet autorisé. Aucun lien officiel avec Capgemini n’est affirmé par ce code.
