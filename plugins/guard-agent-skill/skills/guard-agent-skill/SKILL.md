---
name: guard-agent-skill
description: "guard_agent_skill"
---

# AI Agents Hub — Cadrage complet et conception cible

**Statut :** document de synthèse de nos échanges, à valider avec les équipes et les administrateurs GitHub.  
**Version :** 1.0  
**Périmètre :** agents GitHub Copilot (`.agent.md`), Agent Skills (`SKILL.md`), gouvernance, intelligence métier et intégration MCP.

## 1. Vision et décision structurante

Construire une plateforme interne qui permet aux équipes de **découvrir, comparer, réutiliser, auditer, améliorer et créer** des agents et skills GitHub Copilot, en capitalisant sur les connaissances techniques et métier de l'entreprise.

**Décision d'architecture clarifiée en fin de discussion : GitHub Copilot Chat est l'interface principale.** Les développeurs conversent dans Copilot ; celui-ci appelle des outils exposés par un **serveur MCP** ; le serveur appelle le backend AI Agents Hub. Il n'est donc pas nécessaire de développer un chatbot ou un frontend React dans le MVP.

**Principe :** enrichir GitHub Copilot, pas le remplacer. GitHub Enterprise reste la source de vérité pour les fichiers et les versions.

## 2. Contexte et problème business

Plusieurs équipes produisent des agents et skills pour le développement, les tests, la revue de code, le refactoring, la documentation, l'analyse technique et la maintenance applicative. Le besoin de mutualisation et de découverte entre équipes est confirmé dans nos échanges ; son ampleur économique reste à mesurer.

| Problème | Impact métier potentiel | Résultat attendu |
|---|---|---|
| Agents/skills dispersés et peu visibles | Recherche longue, faible adoption | Trouver rapidement la ressource adaptée |
| Créations similaires entre équipes | Efforts et maintenance redondants | Réutiliser avant de recréer |
| Fiabilité et maintenance difficiles à apprécier | Risque d'adoption d'agents inadaptés | Afficher preuves de qualité, propriétaire et statut |
| Connaissances métier cloisonnées | Agents génériques, perte de contexte | Adapter et évaluer avec un contexte autorisé |
| Manque de mesures d'usage | ROI incertain | Mesurer le gain réel par rapport à GitHub seul |

**Business problem statement :** comment maximiser le retour sur investissement de GitHub Copilot en facilitant la réutilisation d'agents et skills fiables, adaptés aux besoins et aux connaissances de l'entreprise ?

## 3. Ce que GitHub fournit déjà et ce qu'il faut vérifier

GitHub Copilot et GitHub Enterprise disposent déjà, selon le plan, la configuration et l'environnement, de mécanismes de personnalisation : custom agents, Agent Skills, custom instructions, partage à différents niveaux, gestion des dépôts, permissions, Pull Requests, protections et règles de gouvernance. Il ne faut **pas** recréer un simple dépôt, un éditeur Markdown, une distribution de fichiers ou une interface générique sans avantage démontré.

À confirmer avec les administrateurs : plan exact GitHub Copilot (Business ou Enterprise), fonctionnalités d'agents organisationnels/entreprise réellement activées, support des serveurs MCP personnalisés, politiques d'accès, capacités de distribution et APIs disponibles. **GitHub Enterprise et GitHub Copilot sont des produits/licences distincts.**

Les opportunités de différenciation, à mesurer et non à présumer, sont : découverte sémantique interéquipes, recommandations contextualisées, détection de doublons, évaluations sur scénarios métier internes, capitalisation documentaire gouvernée et mesure de la réutilisation.

## 4. Proposition de valeur

**Discover :** trouver le bon agent ou skill en langage naturel.  
**Reuse :** comparer et éviter les développements redondants.  
**Evaluate / Trust :** évaluer qualité, sécurité, compatibilité et maintenance avec des preuves.  
**Generate / Adapt :** créer ou spécialiser une ressource à partir du contexte applicatif et métier.  
**Measure :** démontrer l'amélioration par rapport aux outils GitHub natifs.

La plateforme doit permettre le parcours : **Besoin → Recherche → Comparaison → Réutilisation ou adaptation → Validation → Contribution GitHub → Retour d'expérience**.

## 5. Personas

- **Développeur :** rechercher, comparer, réutiliser et donner un retour.
- **Créateur/contributeur :** proposer un agent/skill ou une amélioration.
- **Tech Lead / propriétaire :** maintenir, revoir et approuver.
- **Security reviewer :** analyser les alertes et risques.
- **Administrateur :** gérer indexation, politiques, intégrations et observabilité.

Les droits effectifs doivent rester alignés sur les autorisations GitHub et documentaires.

## 6. Architecture cible : Copilot comme interface

```text
Développeur
    |
    v
GitHub Copilot Chat (interface conversationnelle)
    |
    | appels d'outils MCP, si autorisés/configurés
    v
AI Agents Hub MCP Server
    |  authentification, validation d'entrées, contrôles d'accès,
    |  contrats d'outils, confirmations des actions
    v
Spring Boot Backend (API et orchestration métier)
    |
    +--> Agent & Skill Registry / GitHub Connector
    +--> Intelligent Discovery / Retrieval Engine
    +--> Duplicate Detection / Recommendation Engine
    +--> Quality & Security Evaluation Engine
    +--> Context-Aware Agent Factory (phase ultérieure)
    +--> Knowledge Hub / RAG (phase ultérieure)
    +--> Analytics / Feedback / Audit Logs
    |
    +--> GitHub Enterprise (fichiers, PR, versions, permissions)
    +--> PostgreSQL + pgvector (métadonnées, embeddings)
    +--> LLM et modèles d'embeddings approuvés
    +--> Documentation et connaissances métier autorisées
```

Le serveur MCP expose des capacités métier **sans concentrer toute la logique IA**. Le backend est testable indépendamment de Copilot. Préférer un monolithe modulaire Spring Boot et des workers asynchrones au départ. React était envisagé initialement, mais est **retiré du MVP** après clarification de l'interface cible.

## 7. Catalogue et source de vérité

- Indexer les fichiers `.agent.md`, `SKILL.md` et ressources associées depuis les dépôts GitHub autorisés.
- Conserver : ID stable, type, titre, description, capacités, technologies, domaine, propriétaire, équipe, repository, chemin, commit, version, dépendances, outils, statut et visibilité.
- Synchroniser ajouts, modifications, suppressions et renommages via webhook ou polling.
- Fournir liens vers GitHub, historique et procédure de réutilisation.
- Ne jamais afficher ni utiliser dans les modèles un contenu que l'utilisateur n'a pas le droit de lire.
- États proposés : Draft, Under Review, Approved, Deprecated, Rejected. Un statut « Approved » exige une preuve de validation selon une politique définie.

## 8. Intelligent Discovery et recommandations

**Exemple :** « Trouve un agent pour générer des tests Spring Boot avec JUnit et Mockito. »

Pipeline AI Engineering :
1. Extraire tâche, technologies et contraintes de la requête.
2. Vérifier le périmètre de visibilité du demandeur.
3. Combiner recherche lexicale/full-text et embeddings/vector search (`pgvector`).
4. Fusionner les candidats (par exemple RRF) et appliquer un reranking.
5. Tenir compte de la compatibilité, de la qualité vérifiée, de la fraîcheur et du domaine.
6. Retourner 3 à 5 résultats avec preuves, propriétaire, statut, lien source et limites.
7. Recommander si utile une combinaison **agent + skill**.

Les justifications doivent être ancrées dans les métadonnées et fichiers sources, sans inventer de compatibilité.

## 9. Duplicate Detection / Reuse-First

Lorsqu'un développeur souhaite créer un nouvel agent ou skill :
1. Rechercher les ressources proches par embeddings.
2. Comparer capacités, instructions, responsabilités, outils, dépendances et cas d'usage.
3. Utiliser éventuellement un LLM pour classifier `similar`, `partial` ou `distinct` avec preuves.
4. Proposer **réutiliser**, **étendre**, **créer une variante** ou **créer un nouveau**.
5. Conserver la justification et permettre une décision humaine.

Un score cosinus (par exemple 0,89) est un **indice de proximité**, pas une probabilité de doublon. Ne pas bloquer automatiquement toute création sur ce seul score.

## 10. Agent & Skill Quality Evaluation

Trois couches complémentaires :

1. **Validation déterministe :** Markdown/YAML, champs requis, liens, références, secrets apparents, scripts et dépendances des skills, outils déclarés.
2. **AI Review :** clarté, contradictions, ambiguïtés, spécialisation, standards internes, permissions, maintenabilité ; rapport JSON structuré avec preuves et recommandations.
3. **Behavioral Evaluation :** scénarios métier et techniques, jeux de tests versionnés, tests en environnement isolé, comparaison de versions et détection de régressions.

Auditeurs spécialisés possibles : Security, Quality, Compliance, Duplication, Skill et Knowledge Auditor. Le LLM-as-a-Judge n'est **pas** une certification de sécurité : combiner tests statiques, évaluations, sandbox et revue humaine.

Champs de rapport possibles : `resource_id`, `version_sha`, `checks[]`, `severity`, `finding`, `evidence_span`, `remediation`, `evaluator_version`, `overall_status`, `evaluated_at`.

## 11. Context-Aware Agent & Skill Factory

**Exemple :** « Crée un agent de maintenance pour mon application Java/Spring Boot en architecture hexagonale. »

Workflow :
1. Identifier le repository et les droits de l'utilisateur.
2. Récupérer documentation, structure applicative, standards, stratégie de tests et contraintes métier.
3. Rechercher d'abord les agents/skills existants et proposer leur réutilisation.
4. Construire le contexte pertinent via RAG si nécessaire.
5. Générer une proposition `.agent.md` ou `SKILL.md` conforme aux conventions.
6. Exécuter validation, audit et tests disponibles.
7. Proposer une Pull Request GitHub, **sans merge ni publication automatique**.

GitHub Copilot peut déjà aider à générer ces fichiers. La valeur spécifique du Hub doit venir de la réutilisation, du contexte autorisé, des standards, des évaluations et de la traçabilité.

## 12. Knowledge Hub métier

Sources possibles :
- **Entreprise :** standards de sécurité, architecture, conventions de développement.
- **Domaine métier :** télécom, règles métier, procédures, documentation fonctionnelle.
- **Application :** APIs, architecture, incidents, runbooks, tests et documentation technique (par exemple VDK/VODCA si autorisé).

Pipeline : ingestion autorisée → classification/ACL → versionnement → découpage → embeddings/index → récupération filtrée → citations et provenance → génération ou analyse.

**Deux usages distincts :**
- Contexte de **création/évaluation** des agents via le backend.
- Contexte disponible **pendant l'utilisation** des agents GitHub Copilot, qui requiert une intégration compatible, par exemple des outils MCP de recherche documentaire.

Un `.agent.md` n'obtient pas automatiquement l'accès à la base vectorielle. Les permissions doivent être vérifiées à chaque requête et propagées jusqu'aux outils et modèles.

## 13. Intelligent Assistant dans GitHub Copilot Chat

Pas de chatbot généraliste concurrent. GitHub Copilot Chat reste l'interface. Le Hub expose des outils spécialisés via MCP ; Copilot choisit les outils selon la demande et la configuration disponible.

| Outil MCP proposé | Fonction backend |
|---|---|
| `search_agents` | Recherche d'agents |
| `search_skills` | Recherche de skills |
| `recommend_resources` | Recommandation agent + skill |
| `compare_agents` | Comparaison structurée |
| `detect_duplicates` | Recherche de doublons |
| `audit_agent` | Contrôles et audit d'agent |
| `audit_skill` | Contrôles et audit de skill |
| `get_business_context` | Recherche documentaire autorisée |
| `generate_agent` | Proposition d'agent contextualisé |
| `generate_skill` | Proposition de skill contextualisé |
| `propose_pull_request` | Préparation d'une contribution GitHub |

Ces noms sont des **outils à implémenter**, pas des commandes natives garanties. L'invocation `@agent-hub` citée dans les échanges est illustrative, pas une syntaxe à présumer fonctionnelle. Les outils qui modifient GitHub exigent authentification, autorisation et confirmation.

## 14. Cas d'utilisation de bout en bout

### UC-01 — Trouver une ressource
Utilisateur : « Je cherche un agent pour les tests Spring Boot/Mockito. »  
Copilot → MCP `recommend_resources` → recherche hybride/reranking → réponse sourcée avec agents/skills autorisés.

### UC-02 — Éviter un doublon
Utilisateur : « Je veux créer un agent Java Code Reviewer. »  
Copilot → MCP `detect_duplicates` → similarités, différences, choix de réutilisation ou adaptation.

### UC-03 — Auditer
Utilisateur : « Audite mon agent d'analyse des logs Tomcat. »  
Copilot → MCP `audit_agent` → contrôles statiques + revue LLM + rapport ; aucune garantie de sécurité absolue.

### UC-04 — Créer avec contexte métier
Utilisateur : « Propose un agent de maintenance adapté à mon application. »  
Copilot → recherche d'existant → récupération documentaire autorisée → génération → validation → proposition de PR après confirmation.

### UC-05 — Évaluer une nouvelle version
Une PR modifie un agent. Le pipeline exécute des tests prédéfinis, compare les résultats à la version précédente et publie un rapport pour revue humaine.

## 15. Stack technique indicative

| Couche | Choix proposé |
|---|---|
| Interface | GitHub Copilot Chat |
| Intégration | MCP Server |
| Backend métier | Java / Spring Boot |
| AI Engineering | Spring AI ; LangGraph seulement si orchestration complexe nécessaire |
| Catalogue | PostgreSQL |
| Recherche vectorielle | pgvector |
| Sources et versioning | GitHub Enterprise |
| Contrôles CI | GitHub Actions ; CodeQL, Semgrep, Gitleaks selon besoin et autorisation |
| Knowledge | RAG, indexation documentaire, outils MCP |
| Authentification | SSO d'entreprise / Microsoft Entra ID si retenu |
| Observabilité | OpenTelemetry, traces d'appels LLM, métriques et coûts |

Choix à valider selon les contraintes d'entreprise, la politique LLM, les licences, la compatibilité MCP et l'hébergement.

## 16. AI Engineering : exigences techniques

- **Embeddings :** versionner modèle, dimension, date, hash et source ; réindexer lors d'un changement de modèle.
- **Retrieval :** comparer recherche lexicale, vectorielle et hybride ; mesurer la pertinence.
- **Reranking :** classer les candidats autorisés et contrôler la latence.
- **Structured Outputs :** valider les réponses LLM par schéma JSON.
- **Tool Calling :** outils à paramètres typés, validation stricte, permissions, confirmations.
- **RAG :** provenance, citations, ACL, version et gestion des contextes insuffisants.
- **Evaluation :** datasets versionnés, tests reproductibles, détection de régressions.
- **Observabilité :** modèle, version de prompt, latence, tokens, coût, erreurs et décisions.
- **Guardrails :** séparation instructions/données, protection contre prompt injection, validation humaine des actions sensibles.
- **Fallback :** si le LLM est indisponible, conserver la recherche lexicale et les liens GitHub.

## 17. Sécurité et gouvernance

- Ne jamais révéler un dépôt privé ou un extrait documentaire à un utilisateur non autorisé, même dans les résultats de recherche ou les prompts.
- Contrôler les permissions avant récupération, reranking et appel LLM ; invalider les caches après changements de droits.
- Traiter les fichiers agents, skills et documents récupérés comme des **entrées non fiables**.
- Exécuter les scripts de skills uniquement en sandbox isolée, avec réseau, secrets et permissions limités.
- Ne pas donner aux agents auditeurs le pouvoir d'approuver leurs propres modifications.
- Utiliser les Pull Requests, branch protections, CODEOWNERS et règles GitHub existantes quand approprié.
- Journaliser les décisions, versions de règles, rapports et approbations.
- Minimiser les données transmises aux fournisseurs LLM et utiliser uniquement les services approuvés.

## 18. MVP et roadmap révisés

| Phase | Livrables | AI Engineering |
|---|---|---|
| 0. Validation | Interviews, inventaire, baseline GitHub native, datasets annotés | Définition des benchmarks |
| 1. Intelligent Discovery | Connecteur GitHub, index, outils MCP de recherche, recommandations | Embeddings, hybrid search, reranking |
| 2. Reuse Intelligence | Détection de similarité, comparaison et parcours reuse-first | Vector similarity, LLM classification |
| 3. Trust Intelligence | Contrôles statiques, audit IA, rapport de qualité | Structured outputs, LLM-as-a-Judge |
| 4. Pilote | Feedback, métriques, comparaison à GitHub seul | Evals, observabilité et optimisation |
| 5. Extension | Factory, Knowledge Hub, outils MCP de création | RAG, context engineering, orchestration |
| 6. Optimisation | Évaluations comportementales, adoption, maintenance | Evals continues, analyses de régression |

Le **MVP n'inclut pas un portail React ni un chatbot séparé**. Il expose en priorité les fonctions intelligentes à GitHub Copilot via MCP.

## 19. Critères d'acceptation et tests

- **Découverte :** sur 30 à 50 demandes annotées, mesurer Recall@3, MRR et nDCG@5 ; comparer au mode de recherche GitHub seul.
- **Doublons :** sur 30 à 50 paires annotées, mesurer précision, rappel, F1 et faux positifs.
- **Audit :** sur 20 à 30 ressources comportant des cas sains et des défauts connus, mesurer détection par sévérité et accord des reviewers.
- **Sécurité :** vérifier qu'un utilisateur non autorisé ne reçoit aucune fiche, extrait, citation ou recommandation issue d'un dépôt privé.
- **Synchronisation :** mesurer la fraîcheur de l'index après modifications GitHub ; cible pilote indicative : moins de 15 minutes.
- **Performance :** cible initiale indicative de recherche p95 < 3 secondes sur le périmètre pilote, à valider.
- **Génération future :** tester sur des projets représentatifs, vérifier format, conformité, tests et revue Tech Lead.

Les volumes de datasets et seuils ci-dessus sont des hypothèses de pilote à ajuster après baseline.

## 20. KPI business et ROI

- Temps médian pour trouver une ressource pertinente.
- Taux de réussite de découverte.
- Taux de réutilisation interéquipes confirmé.
- Nombre de créations redondantes évitées ou transformées en adaptations.
- Temps de création et d'adaptation des agents.
- Pourcentage de ressources maintenues, documentées et évaluées.
- Satisfaction des développeurs.
- Coût d'exploitation des modèles, de l'index et de la plateforme.

**ROI estimé :** (heures réellement économisées × coût horaire validé) − (coûts de développement + exploitation). Ne pas assimiler un clic ou une installation à une utilisation réelle. Les chiffres discutés précédemment (ex. 20 équipes, 8 développeurs, 30 minutes/mois, 50 €/h) étaient purement illustratifs, non des données d'entreprise.

## 21. Questions et décisions encore ouvertes

1. Quelle édition GitHub Copilot est effectivement utilisée, et quels outils MCP sont autorisés ?
2. Où sont les agents et skills existants, combien y en a-t-il et quelles sont leurs permissions ?
3. Quels mécanismes natifs GitHub sont déjà activés et suffisants ?
4. Quelles règles internes définissent un agent/skill « approuvé » ?
5. Qui possède les ressources et qui valide les audits ?
6. Quel modèle LLM/embeddings et quel hébergement sont approuvés ?
7. Quelles sources documentaires métier sont accessibles et avec quels droits ?
8. Les données d'utilisation réelles sont-elles disponibles légalement et techniquement ?
9. Quel gain mesurable justifierait le déploiement au-delà du pilote ?
10. Faut-il exposer uniquement des outils MCP ou aussi des ressources/prompts MCP selon le client supporté ?

## 22. Conclusion et positionnement

**AI Agents Hub est un backend d'intelligence, de mutualisation et de gouvernance des agents et skills pour GitHub Copilot, exposé à travers MCP.**

Son avantage n'est ni de refaire Copilot Chat ni d'héberger un dépôt Markdown supplémentaire. Sa valeur doit être démontrée par la **découverte intelligente**, la **réutilisation interéquipes**, l'**évaluation sur des standards internes** et, à terme, la **création contextualisée par les connaissances métier**.

**Règle de décision :** ne développer une fonctionnalité que si elle répond à un problème confirmé et apporte un bénéfice mesurable au-delà de la configuration GitHub existante.
