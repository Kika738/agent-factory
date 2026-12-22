# Gestion d'un Consommateur Multi-API (Multi-Scope & Multi-Token)

## Contexte
Dans le SI Orange, une application cliente (WSC) peut consommer **plusieurs API distinctes** exposées sur Gat'Ape v2. Chaque API cible requiert un contrat de souscription propre, associé à un `client_id`, `client_secret` et un `scope` spécifique (ex: `scope=api-facade_business_cuivre_qpm1-v1-int:access`).

## Principes de Conception Clean Code
1. **Cache Thread-Safe Multi-Scope** :
   Le gestionnaire de jetons OAuth2 Okapi v2 ne doit pas stocker un unique jeton statique. Il doit maintenir une carte/dictionary thread-safe indexée par la combinaison `client_id:scope`.
2. **Renouvellement Anticipé** :
   Chaque jeton doit être renouvelé en tâche de fond ou avant son expiration (`expires_in` retourné par Okapi v2, généralement 1800 secondes / 30 min, avec une marge de sécurité de 60 secondes).

## Exemple de Requête OAuth2 M2M (Curl Okapi v2 NNC)
```bash
curl --location 'https://okapi-v2.private.gatape.api.intraorange/v2/token' \
--header 'Accept: application/json;charset=utf-8' \
--header 'Content-Type: application/x-www-form-urlencoded' \
--data-urlencode 'grant_type=client_credentials' \
--data-urlencode 'client_id=cli-myapp-v1-acc' \
--data-urlencode 'client_secret=<SECRET>' \
--data-urlencode 'scope=api-facade_business_cuivre_qpm1-v1-int:access'
```

Exemple de Réponse JSON :
```json
{
    "access_token": "eyJ0eXAiOiJKV1QiLC...",
    "token_type": "bearer",
    "expires_in": 1800,
    "scope": "api-facade_business_cuivre_qpm1-v1-int:access"
}
```

## Structure Recommandée du Cache Multi-API (Pseudo-Code)
```text
class TokenCacheEntry {
    String accessToken;
    Instant expirationTime;
}

ConcurrentHashMap<String, TokenCacheEntry> tokenCache;
```
La clé de la map est `<client_id>:<scope>`.
