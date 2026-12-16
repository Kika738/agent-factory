# Configuration des Agents Copilot pour la Migration IOSW vers Gat'Ape

Ce projet utilise des agents et compétences GitHub Copilot spécialisés pour automatiser la migration technique vers la passerelle de sécurité Orange **Gat'Ape v2 (NNC)**.

## Agents Spécialisés Disponibles (`.github/agents/`)

| Agent | Rôle & Usage |
|-------|--------------|
| `@gatape-migration` | **Orchestrateur principal**. Pilote l'analyse, le choix du scénario (SOAP vs REST), l'exécution de la migration et la validation des tests. |
| `@gatape-auditor` | **Auditeur de Code**. Réalise l'inventaire complet des endpoints IOSW, WSDL, en-têtes HTTP (`X-IOSW-*`), harcodages d'URL, beans CXF/RestTemplate, et certificats SSL. |
| `@gatape-soap-migrator` | **Migrateur SOAP**. Met à jour les URLs vers NNC, adapte l'authentification (Basic Auth `X-IOSW-AUTH`, mTLS CN, Okapi v2), et conserve le contrat WSDL/SOAP. |
| `@gatape-rest-migrator` | **Migrateur REST**. Re-conçoit les interfaces SOAP en endpoints Spring Boot REST respectant les normes Orange, avec sécurisation Okapi v2 / Paprica (OAuth2 JWT). |
| `@gatape-tester` | **Validateur de Non-Régression**. Génère et exécute les suites de tests unitaires et d'intégration (JUnit 5, WireMock, Spring Boot Test) pour garantir la parité fonctionnelle. |

## Guide d'Utilisation Rapide

1. **Lancer un audit initial du projet** :
   ```text
   @gatape-auditor Analysez l'intégralité du projet pour lister les dépendances IOSW.
   ```
2. **Exécuter la migration en mode SOAP** :
   ```text
   @gatape-soap-migrator Migrez l'application vers Gat'Ape en conservant le protocole SOAP.
   ```
3. **Exécuter la migration en mode REST** :
   ```text
   @gatape-rest-migrator Transformez les services SOAP IOSW en contrôleurs Spring Boot REST pour Gat'Ape.
   ```
4. **Vérifier l'absence de régression** :
   ```text
   @gatape-tester Créez et lancez la suite de tests de validation pour comparer l'ancien et le nouveau comportement.
   ```
