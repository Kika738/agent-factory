---
description: "Transformer un service SOAP IOSW en API REST modernisée pour Gat'Ape v2 NNC."
agent: "Gat'Ape REST Migrator"
---

Transformez le service SOAP IOSW de ce projet en une **API REST Spring Boot** exposée sur la passerelle **Gat'Ape v2 NNC**.

Veuillez effectuer les opérations suivantes :
1. Analyser le contrat WSDL/SOAP existant (opérations, requêtes, réponses, exceptions).
2. Concevoir les endpoints REST HTTP (`GET`, `POST`, `PUT`, `DELETE`) en suivant les recommandations Orange REST.
3. Générer les DTOs JSON (annotés Jackson) et les `@RestController` Spring Boot.
4. Mettre en place un gestionnaire d'exceptions global (`@RestControllerAdvice`) pour traduire les SOAP Faults en réponses d'erreur JSON normalisées.
5. Intégrer la sécurisation OAuth2 avec validation/émission de jetons JWT Okapi v2 (`https://okapi-v2.private.gatape.api.intraorange`).
6. Documenter l'API avec OpenAPI 3.0 (`springdoc-openapi`).
7. Vérifier que la logique métier sous-jacente reste strictement inchangée.
