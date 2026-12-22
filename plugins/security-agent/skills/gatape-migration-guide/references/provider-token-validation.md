# Validation de la Sécurité Côté Expositeur (Fournisseur WSP)

## Contexte
Lorsqu'un service est exposé (WSP) derrière la passerelle Gat'Ape v2 NNC, l'authentification et l'autorisation sont gérées en premier niveau par la passerelle. Cependant, l'application fournisseur peut également effectuer des contrôles de sécurité complémentaires.

## 1. Validation du Jeton JWT Okapi v2 via JWKS NNC
Si le service backend vérifie lui-même la signature et la validité des jetons Bearer JWT transmis par le client :

- **URL JWKS Gat'Ape Privé NNC** : `https://okapi-v2.private.gatape.api.intraorange/v2/jwks`
- **URL JWKS Gat'Ape XL NNC** : `https://okapi-v2.xl.gatape.api.intraorange/v2/jwks`

### Éléments à vérifier dans le JWT :
- **Algorithme & Signature** : Vérification de la clé publique via l'URL JWKS.
- **Expiration (`exp`)** : Le timestamp `exp` doit être supérieur au temps présent.
- **Issuer (`iss`)** : Doit correspondre au serveur d'autorisation Okapi (`okapi2`).
- **Scope (`scope`)** : Vérifier que le tableau de scopes contient le droit d'accès requis pour l'opération.

## 2. Exploitation des En-têtes HTTP de la Passerelle Gat'Ape
Gat'Ape enrichit les requêtes transmises au service fournisseur avec des en-têtes HTTP sécurisés. L'application backend peut lire :

- `X-GATAPE-Client-Id` : Identifiant unique de l'application cliente ayant appelé Gat'Ape.
- `X-GATAPE-Authenticated-Application` : Username / application authentifiée par Gat'Ape (par exemple via `X-IOSW-AUTH`).

> **Sécurité** : Gat'Ape supprime systématiquement ces en-têtes de la requête entrante si le client essaie de les envoyer directement. Le backend peut donc faire confiance à leur valeur.
