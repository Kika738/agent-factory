---
name: gatape-dotnet-instructions
description: "Directives de migration C# .NET / .NET Core vers Gat'Ape v2 NNC"
applyTo: "**/*.cs, **/*.csproj, **/appsettings*.json, **/web.config"
---

# Directives de Migration .NET (C#) vers Gat'Ape v2 NNC

## 1. Scope Passerelles
Les passerelles cibles sont **Gat'Ape Privé** (`*.private.gatape.api.intraorange`) et **Gat'Ape XL** (`*.xl.gatape.api.intraorange`).

## 2. HTTP Client & Injection de Jetons Okapi v2
- Utiliser `IHttpClientFactory` ou `HttpClient` avec un handler personnalisé `DelegatingHandler` pour injecter automatiquement le jeton JWT Bearer Okapi v2.
- **Cache de Jeton Multi-API** : Si plusieurs API sont consommées, stocker les jetons via `IMemoryCache` indexés par la clé `api_name:scope`.
- Expirer le jeton en cache avant sa fin de validité (`expires_in` moins 60 secondes).

## 3. Services SOAP WCF / Web References
- Pour les clients WCF / SOAP legacy, modifier les `EndpointAddress` dans `appsettings.json` ou `web.config` vers la FQDN NNC.
- Si authentification `X-IOSW-AUTH` : Injecter l'en-tête HTTP dans la requête WCF via `HttpRequestMessageProperty`.

## 4. Exposition REST (ASPNET Core Controller)
- Si refactoring d'un service SOAP en REST .NET :
  - Créer des `[ApiController]` avec routes explicites (`[Route("v1/[controller]")]`).
  - Validation JWT Okapi v2 via `AddJwtBearer` avec l'URL JWKS `https://okapi-v2.private.gatape.api.intraorange/v2/jwks`.
