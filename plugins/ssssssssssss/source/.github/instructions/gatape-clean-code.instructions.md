---
name: gatape-clean-code-instructions
description: "Principes Clean Code, multi-langage, multi-API et contrôle d'architectures pour la migration Gat'Ape v2 NNC"
applyTo: "**/*"
---

# Directives Clean Code & Multi-API pour Migration Gat'Ape v2 NNC

## 1. Principes Clean Code et Responsabilité Unique (SOLID)
- **Séparation des Couches** : Séparer strictement la couche d'accès réseau/passerelle (Clients HTTP, Proxies SOAP) de la couche métier (Services) et de la couche d'exposition (Contrôleurs REST / Endpoints SOAP).
- **Gestion Thread-Safe & Multi-API des Jetons OAuth2** :
  - Lorsqu'une application consomme **plusieurs APIs**, la gestion des jetons doit impérativement supporter **plusieurs instances de credentials et de scopes**.
  - Ne jamais utiliser de singleton global à jeton unique si l'application consomme des services différents ayant des scopes ou des `client_id` distincts.
  - Le cache de jetons doit être thread-safe avec un verrouillage (Lock/ReentrantLock/Mutex/Semaphore) lors du rafraîchissement.

## 2. Expositeur (Provider WSP) : Validation des Jetons & En-têtes
- **Validation du Token JWT Okapi v2** : Si l'API valide elle-même le jeton client, charger et valider les clés publiques JWKS NNC (`https://okapi-v2.private.gatape.api.intraorange/v2/jwks`).
- **En-têtes Injectés par Gat'Ape** : L'API fournisseur peut exploiter les en-têtes HTTP de la passerelle :
  - `X-GATAPE-Client-Id`
  - `X-GATAPE-Authenticated-Application`

## 3. Règle d'Analyse Post-Migration Globale
Après la modification du code source :
1. Analyser l'ensemble des couches applicatives (Contrôleurs, Services métier, Repositories, Client HTTP/SOAP, DTOs, configurations).
2. Valider qu'aucune ancienne URL (`*.api.hbx.geo.infra.ftgroup`, `apigw.orange.fr`, etc.) ni aucun identifiant IOSW legacy ne subsiste dans le projet.
3. Vérifier que toutes les couches applicatives nécessaires intègrent la nouvelle passerelle Gat'Ape Privé ou XL.
