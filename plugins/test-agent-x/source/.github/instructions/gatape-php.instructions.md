---
name: gatape-php-instructions
description: "Directives de migration PHP (Symfony / Laravel / Legacy) vers Gat'Ape v2 NNC"
applyTo: "**/*.php, **/composer.json, **/.env*"
---

# Directives de Migration PHP vers Gat'Ape v2 NNC

## 1. Scope Passerelles
Cibles exclusives : **Gat'Ape Privé** (`*.private.gatape.api.intraorange`) et **Gat'Ape XL** (`*.xl.gatape.api.intraorange`).

## 2. Consommation d'API (Client Guzzle / Curl)
- Pour la consommation M2M Okapi v2, effectuer la requête OAuth2 `client_credentials` avec le paramètre `scope`.
- Mettre en cache le jeton (`PSR-6` ou `PSR-16` / Symfony Cache / Laravel Cache) avec une clé par scope (`gatape_token_<scope>`).
- En mode SOAP PHP (`SoapClient`), modifier l'URL du WSDL/endpoint vers NNC et ajouter les en-têtes HTTP via `stream_context_create`.

## 3. Expositeur PHP
- Pour les applications PHP exposant un service (Provider) :
  - Vérifier la présence des headers transmis par Gat'Ape (`HTTP_X_GATAPE_CLIENT_ID`, `HTTP_X_GATAPE_AUTHENTICATED_APPLICATION`) ou valider le jeton Bearer JWT Okapi v2 via la clé publique JWKS NNC.
