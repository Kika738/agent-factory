# Directives Générales de Migration IOSW vers Gat'Ape (v2 NNC - Privé & XL)

Ce dépôt est configuré pour l'automatisation de la migration des services SOAP IOSW vers les passerelles **Gat'Ape v2 NNC (Privé & XL)** d'Orange France.

## 1. Objectif Strict, Périmètre et Passerelles Cibles
- **Périmètre exclusif** : Migration technique (exposition/fournisseur WSP et consommation/client WSC) d'API décommissionnées sur IOSW vers **Gat'Ape v2 NNC**.
- **Typologie des Passerelles Cibles** :
  - **Gat'Ape Privé** (`*.private.gatape.api.intraorange`) : Pour les expositions internes Orange (< 5 Mo).
  - **Gat'Ape XL** (`*.xl.gatape.api.intraorange`) : Pour les expositions internes Orange avec volumétrie importante (> 5 Mo) **ou** authentification Basic Auth / mTLS.
  - **Gat'Ape Public** (`*.gatape.orangeapi.com`) : Pour les expositions sur Internet.
- **Non-Régression Fonctionnelle & Clean Code** : Aucune modification des règles métier ou contrats fonctionnels. Le code généré ou réfractoré doit respecter strictement les principes Clean Code (SOLID, DRY, typage fort, séparation des responsabilités, gestion thread-safe des jetons).
- **Multi-Langage & Multi-Framework** : Support universel des langages du SI Orange (Java Spring/Spring Boot 1.x/2.x/3.x, C# .NET Core / .NET Framework, PHP, Node.js, Python).
- **Hébergement BRMC & Cloud** : Prise en compte des règles de flux spécifiques (ex: hébergement BRMC nécessitant l'ouverture des flux sortants SGIC vers les IPs NNC `10.114.37.67`, `10.114.196.34`, `10.114.122.193` sur le port 443 pour Privé, et `10.114.37.68`, `10.114.196.35`, `10.114.122.194` pour XL).

## 2. Déclinaison des Cas de Migration & Architectures Hybrides

### A. Rôle Applicatif & Granularité Multi-Partenaires / Multi-Services
1. **Consommateur Multi-Partenaires (Client / WSC)** :
   - Un même projet peut consommer plusieurs partenaires/APIs distincts.
   - **Bascule Granulaire** : L'analyse doit qualifier le protocole cible partenaire par partenaire. Un partenaire A peut exiger de **rester en SOAP** (Gat'Ape SOAP) tandis qu'un partenaire B exige la **migration vers REST** (Gat'Ape REST).
   - **Multi-API / Multi-Scope** : La gestion des tokens (`client_id`, `client_secret`, `scope`) doit être **multi-instance / multi-scope** avec un cache thread-safe dédié par API/scope.
2. **Expositeur Multi-Services (Fournisseur / WSP)** :
   - Un même projet peut exposer plusieurs services web.
   - **Exposition Hybride** : L'application peut exposer simultanément certains services en **SOAP** (conservation des WSDLs) et d'autres services refactorisés en **REST** (contrôleurs HTTP JSON).
   - Validation de la sécurité : vérification du jeton JWT Okapi v2 via JWKS NNC (`https://okapi-v2.private.gatape.api.intraorange/v2/jwks`) ou exploitation des en-têtes HTTP injectés par la passerelle (`X-GATAPE-Client-Id`, `X-GATAPE-Authenticated-Application`).

### B. Mode de Protocole (Par API / Service)
- **SOAP vers SOAP (Maintien du contrat WSDL)** : Conservation des schémas XML/WSDL, endpoints mis à jour vers FQDN NNC, authentification adaptée (`X-IOSW-AUTH` ou mTLS CN).
- **SOAP vers REST (Refactoring)** : Restructuration en endpoints HTTP/JSON respectant les Recommandations REST Orange, documentés OpenAPI 3.0 et sécurisés par jeton OAuth2 Okapi v2 (Client Credentials avec `scope`).

## 3. Exemple de Récupération de Jeton Okapi v2 (Consommateur M2M)
Pour chaque API consommée via Okapi v2, l'obtention du token doit respecter le protocole OAuth2 Client Credentials avec gestion obligatoire du `scope` :

```bash
curl --location 'https://okapi-v2.private.gatape.api.intraorange/v2/token' \
--header 'Accept: application/json;charset=utf-8' \
--header 'Content-Type: application/x-www-form-urlencoded' \
--data-urlencode 'grant_type=client_credentials' \
--data-urlencode 'client_id=<YOUR_CLIENT_ID>' \
--data-urlencode 'client_secret=<YOUR_CLIENT_SECRET>' \
--data-urlencode 'scope=<TARGET_API_SCOPE>'
```

Exemple de réponse JSON Okapi v2 (`expires_in` en secondes) :
```json
{
    "access_token": "eyJ0eXAiOiJKV1QiLC...",
    "token_type": "bearer",
    "expires_in": 1800,
    "scope": "<TARGET_API_SCOPE>"
}
```

## 4. Validation Post-Migration & Couches Applicatives
Après chaque modification de code, réaliser une analyse exhaustive de l'ensemble des couches applicatives (Contrôleurs, Services, Clients HTTP/SOAP, Mappers, Repositories) afin de s'assurer qu'aucune référence legacy IOSW ne subsiste et que la passerelle Gat'Ape est correctement intégrée dans toutes les couches impactées.

## 5. Agents & Prompts Dédiés
Pour lancer la migration, utilisez l'un des agents ou prompts Copilot dédiés :
- `@gatape-migration` : Agent orchestrateur principal de migration.
- `@gatape-auditor` : Agent d'audit approfondi du codebase.
- `@gatape-soap-migrator` : Agent de migration conservant le contrat SOAP.
- `@gatape-rest-migrator` : Agent de transformation SOAP vers REST.
- `@gatape-tester` : Agent de validation et tests de non-régression.
