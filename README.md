# Agent Hub — code du MVP

Portail de découverte des **solutions partageables** et des **agents d’application classés par typologie**, utilisables avec GitHub Copilot. Interface française, palette bleue et logo Capgemini, sans tableau de bord d’administration.

Ce livrable contient le **code de la plateforme**, ses scripts, ses tests et ses workflows. Les manifests fournis dans `solutions/` et `applications/` sont des brouillons et ne sont pas inclus dans le catalogue. Le portail affiche un état vide propre tant qu’aucune entrée n’est publiée.

## Prérequis

- Python 3.10 ou supérieur (3.12 dans les workflows).
- Node.js 18 ou supérieur pour les tests frontend uniquement ; aucun npm install nécessaire.
- Un compte GitHub pour publier. Aucun token GitHub dans le frontend.

## Démarrage local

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
python scripts/build_site.py --audience public
python -m http.server 8000 --directory dist
```

Ouvrir <http://localhost:8000>. Ne pas ouvrir index.html par double-clic : le frontend charge le catalogue JSON via HTTP.

## Statuts, avis et revue

Aucune connexion dans la vitrine pour l’instant.

- **Publier un agent** : le formulaire de la page envoie l’agent dans le dépôt via l’API GitHub (nouvelle branche `publication/<id>-…`, fiche `review_status: pending`, fichiers) et ouvre une **pull request** à relire par un admin. Le jeton GitHub (fine-grained, limité à ce dépôt, Contents + Pull requests en écriture) est saisi par l’utilisateur et gardé dans son `localStorage` ; il n’est jamais dans le code. Les droits GitHub s’appliquent : sans accès en écriture, GitHub refuse. L’agent apparaît aussitôt **En attente de revue** (non vérifié) chez son auteur, et chez tous après fusion de la PR. Pour une branche `main` protégée, la PR est obligatoire, ce qui impose la revue admin.
- **Avis** : tout fichier `reviews/<id>/*.json` (`author`, `rating` de 1 à 5, `comment`, `date`) est affiché sur la fiche ; la moyenne s’affiche sur la carte.
- **Verdict expert** : seuls les logins listés dans `experts` de `site.yaml` peuvent rendre un verdict (`verdict: validated` ou `needs_work`) ; celui des autres comptes est ignoré au build.

## Organisation

| Dossier | Rôle |
|---|---|
| `frontend/` | HTML, CSS, JavaScript et logo. |
| `solutions/` | Vos futurs dossiers de solutions partageables. |
| `applications/` | Vos futurs dossiers d’applications et agents personnalisés. |
| `schemas/` | Structure attendue des métadonnées YAML. |
| `scripts/` | Validation, catalogue, packaging et construction du site. |
| `tests/` | Tests Python et JavaScript ; fixtures temporaires créées uniquement pendant les tests. |
| `.github/workflows/` | Contrôles sur pull request et publication GitHub Pages. |
| `catalog/` | Index généré par generate_catalog.py, ignoré par Git. |
| `dist/` | Site généré par build_site.py, ignoré par Git. |

## Relier le dépôt GitHub

Dans `site.yaml`, renseigner l’URL du vrai dépôt, sans suffixe `.git` :

```yaml
title: Agent Hub
repository_url: https://github.com/VOTRE-COMPTE/agent-factory
```

Si l’URL est vide, le site explique que le dépôt doit être configuré et ne propose pas de faux bouton de clonage.

## Ajouter les métadonnées de vos contenus

Les contrats de données sont définis dans `schemas/solution.schema.json` et `schemas/application.schema.json`. Les métadonnées sont obligatoires dans chaque dossier ajouté.

| Champ | Usage |
|---|---|
| `id` | Identifiant en minuscules avec tirets, correspondant au slug du nom de dossier. |
| `name`, `description`, `owner` | Informations affichées sur la fiche. |
| `version` | Version courante au format MAJEUR.MINEUR.CORRECTIF. |
| `visibility` | `public` ou `private`, choix explicite obligatoire. |
| `status` | `draft` pour exclure un brouillon du catalogue, `published` pour valider et inclure l’entrée. Sans valeur, l’entrée est considérée publiée. |
| `category` | Catégorie de recherche pour les solutions. |
| `agent_type` | Typologie à choisir lors d’une nouvelle publication d’application : `Développement`, `Tests/QA`, `Architecture`, `Data` ou `Sécurité`. Les anciennes fiches sans typologie apparaissent sous « À classifier ». |
| `technologies` | Liste de technologies. |
| `agent_profile` | Chemin relatif `.github/agents/<nom>.agent.md`. |
| `gitlab_project_id` | Entier positif, uniquement pour une application. |

Une solution utilise `solutions/<id>/solution.yaml`. Une application utilise `applications/<id>/application.yaml`. Les dossiers en brouillon doivent définir `status: draft`; les entrées publiées nécessitent tous les champs du schéma, un README et le profil indiqué. Les skills et leurs ressources sont optionnels. Leur structure est conservée dans les ZIP. Le validateur rejette les liens symboliques et les références Markdown vers des fichiers extérieurs au dossier.

La validation JSON Schema du MVP est implémentée dans `validate_schema()` avec le sous-ensemble utilisé par ces deux schémas : types, champs requis, propriétés supplémentaires, formats par expression régulière, minimum, longueur et enums. Si vous enrichissez les schémas avec d’autres règles, enrichissez ce validateur ou utilisez une bibliothèque JSON Schema complète.

## Publication sur GitHub Pages

1. Créer le dépôt GitHub puis y pousser **tous** les fichiers, y compris `.github/` et les `.gitkeep` des dossiers vides.
2. Renseigner `repository_url` dans `site.yaml`.
3. Dans GitHub, ouvrir **Settings → Pages → Build and deployment → Source → GitHub Actions**.
4. Fusionner ou pousser sur `main`. Le workflow `deploy-pages.yml` valide, teste et construit le site, puis publie uniquement `dist/`.
5. L’URL publiée est visible dans l’environnement `github-pages` et dans le workflow.

Le site fonctionne également sous un chemin de dépôt (`/agent-factory/`) : les assets et données utilisent des chemins relatifs.

### Confidentialité

Le workflow fourni construit **toujours l’audience publique**. Une entrée marquée `private` est exclue du JSON, des prévisualisations et des ZIP publiés. Toute entrée marquée `public` est publiée intégralement, README et ressources compris. La publication de ces données nécessite donc votre choix explicite dans les métadonnées.

Un dépôt GitHub privé ne rend pas automatiquement son site Pages privé. Pour une publication interne, configurer réellement les restrictions d’accès de l’hébergement. Les sites Pages privés nécessitent une organisation GitHub Enterprise Cloud et la configuration d’accès appropriée. La valeur `--audience private` **ne crée aucune authentification** ; elle inclut les contenus privés dans une construction locale, à ne déposer que sur un hébergement protégé.

La propriété visibility ne protège pas les fichiers déjà commités dans un dépôt public. Conserver le dépôt privé pour les ressources internes.

## Fonctionnement des scripts

```bash
# Valider toutes les entrées, même celles exclues de la publication publique
python scripts/validate_catalog.py

# Générer seulement un index léger (sans contenu des fichiers)
python scripts/generate_catalog.py --audience public

# Préparer les ZIP séparément, sous build/downloads/
python scripts/package_content.py --audience public

# Construire frontend + catalogue détaillé + ZIP sous dist/
python scripts/build_site.py --audience public
```

Le build lit directement les dossiers sources : inutile de lancer les deux commandes précédentes avant build_site.py. Un nouveau build recrée dist/ pour supprimer les anciennes données, y compris celles d’une éventuelle construction privée précédente.

## Ouvrir dans VS Code

- Avec un dépôt configuré : le bouton propose le clonage via le protocole natif VS Code. Il récupère **le dépôt complet**. VS Code peut demander l’emplacement de destination et la connexion GitHub.
- Après clonage : ouvrir le sous-dossier de la solution ou de l’application indiqué dans la fiche. Le clonage ne sélectionne pas automatiquement le profil Copilot.
- Avec une copie déjà installée : renseigner son chemin local complet pour ouvrir le profil ou le dossier.
- Le ZIP reste une alternative ; il contient un fichier `.code-workspace` permettant d’ouvrir le dossier extrait.
- Pour utiliser l’agent sur le code d’une application GitLab, ajouter ses profils et skills au projet local approprié, puis sélectionner le profil dans Copilot Chat. L’ID GitLab est une référence, pas un chemin ni un droit d’accès.

Le MVP ne promet pas une installation silencieuse dans un projet local : cette opération nécessiterait un composant local supplémentaire. Aucun lien n’installe automatiquement un agent ni ne lance ses scripts.

## Limites du MVP

- Catalogue statique reconstruit à chaque publication, pas de backend ni d’authentification applicative.
- Version courante seulement dans le catalogue ; l’historique reste dans Git et les CHANGELOG des entrées.
- Les README et fichiers sont affichés en texte brut pour empêcher l’injection de HTML provenant des contenus.
- Prévisualisation des fichiers UTF-8 limitée à 200 Ko par fichier. Les fichiers binaires et les fichiers plus grands restent disponibles dans les ZIP.
- Pas de contenu d’agent fourni ; les tests utilisent uniquement des fichiers temporaires synthétiques.

## Documentation de référence

- [Workflows GitHub Pages](https://docs.github.com/en/pages/getting-started-with-github-pages/using-custom-workflows-with-github-pages)
- [Accès privé à GitHub Pages](https://docs.github.com/en/enterprise-cloud@latest/pages/getting-started-with-github-pages/changing-the-visibility-of-your-github-pages-site)
- [Liens d’ouverture VS Code](https://code.visualstudio.com/docs/configure/command-line#_opening-vs-code-with-urls)

Le logo inclus provient du site Capgemini ; utiliser cet habillage dans le cadre de votre projet autorisé. Aucun lien officiel avec Capgemini n’est affirmé par ce code.
