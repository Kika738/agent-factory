---
name: gatape-spring-instructions
description: "Directives de migration Java Spring / Spring Boot vers Gat'Ape v2 NNC"
applyTo: "**/*.java, **/pom.xml, **/build.gradle, **/application*.yml, **/application*.properties, **/wsdl/*.wsdl, **/xsd/*.xsd"
---

# Directives Techniques de Code : Migration IOSW -> Gat'Ape v2

## 1. Respect des Versions Java & Spring Framework
- **Spring Boot 1.x / 2.x** : Utiliser le package `javax.servlet.*`, `javax.xml.ws.*`.
- **Spring Boot 3.x / Java 17+** : Utiliser le package `jakarta.servlet.*`, `jakarta.xml.ws.*`.
- Conserver la compatibilité du code existant sans introduire de montées de version majeures non demandées.

## 2. Modification des URLs d'Infrastructures (Move To Cloud NNC)
Remplacez systématiquement les anciennes URLs SBM et IOSW par les endpoints NNC correspondants :

| Environnement / Ressource | Ancienne FQDN SBM / IOSW | Nouvelle FQDN Target NNC |
|---------------------------|--------------------------|---------------------------|
| **Gat'Ape Privé** | `*.api.hbx.geo.infra.ftgroup` | `*.private.gatape.api.intraorange` |
| **Gat'Ape XL (> 5MB)** | `*.api.xl.hbx.geo.infra.ftgroup` | `*.xl.gatape.api.intraorange` |
| **Gat'Ape Public** | `*.apigw.orange.fr` | `*.gatape.orangeapi.com` |
| **Okapi Privé Token** | `https://okapi-v2.api.hbx.geo.infra.ftgroup/v2/token` | `https://okapi-v2.private.gatape.api.intraorange/v2/token` |
| **Okapi Privé JWKS** | `https://okapi-v2.api.hbx.geo.infra.ftgroup/v2/jwks` | `https://okapi-v2.private.gatape.api.intraorange/v2/jwks` |
| **Paprica OIDC Token** | `https://paprica.api.hbx.geo.infra.ftgroup/oidc/token` | `https://paprica.private.gatape.api.intraorange/oidc/token` |

## 3. Gestion des En-têtes HTTP et Sécurité
- **Authentification Basic avec En-tête Spécifique (`X-IOSW-AUTH`)** :
  - Pour les consommateurs SOAP migrés depuis IOSW en Basic Auth, passer le login/password de la passerelle dans l'en-tête HTTP `X-IOSW-AUTH` pour ne pas écraser l'en-tête `Authorization` à destination du backend.
- **En-têtes Réservés Passerelle** :
  - Ne jamais envoyer manuellement d'en-têtes de type `X-GATAPE-*` côté client. Gat'Ape injecte automatiquement `X-GATAPE-Authenticated-Application` et `X-GATAPE-Client-Id`.
- **Authentification mTLS** :
  - Gat'Ape valide le client par le **Common Name (CN)** de son certificat SSL public PEM. Ne pas modifier l'accès aux keystores / truststores Java sans s'assurer de la présence des certificats racines/intermédiaires PKI Orange.

## 4. Règles de Non-Régression
- Ne modifier aucun nom de champ JSON/XML, aucune structure de réponse, ni aucun statut HTTP métier.
- Conserver les exceptions métier et leurs codes d'erreur d'origine.
- S'assurer que les délais de réponse (timeouts HTTP/SOAP) sont configurés correctement (`connectTimeout`, `readTimeout`).
