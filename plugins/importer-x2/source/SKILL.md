---
name: gatape-migration-guide
description: "Guider et réaliser la migration technique d'applications Java Spring de la passerelle IOSW vers Gat'Ape v2 NNC (expositions/consommations SOAP ou REST)."
user-invocable: true
---

# Compétence de Migration IOSW vers Gat'Ape v2 NNC

Cette compétence fournit à l'agent l'ensemble du savoir technique, des références d'infrastructure Orange, des matrices d'authentification et des modèles de code nécessaires pour exécuter une migration sans régression d'IOSW vers Gat'Ape v2 NNC.

## Quand Utiliser Cette Compétence
- Migration de la consommation ou de l'exposition d'un service web SOAP hébergé sur IOSW.
- Bascule des endpoints SBM/IOSW vers les datacenters NNC de Gat'Ape v2 (`*.private.gatape.api.intraorange`, etc.).
- Refactoring d'un contrat SOAP/WSDL vers une API REST Spring Boot sous Gat'Ape.
- Configuration des flux réseau NNC, du jeton OAuth2 JWT Okapi v2 ou du mode `X-IOSW-AUTH`.

## Procédure Générale de Migration

1. **Phase 1 : Audit Initial du Projet**
   - Consulter le [Guide de Check-List d'Audit](./references/audit-checklist.md).
   - Consulter la [Spécification Legacy IOSW](./references/iosw-legacy-specs.md) pour repérer toutes les configurations existantes.

2. **Phase 2 : Sélection des Spécifications Gat'Ape Cibles**
   - Consulter la [Spécification Gat'Ape NNC](./references/gatape-nnc-specs.md) pour obtenir les bonnes URLs, FQDNs et adresses IP.
   - Sélectionner le mode d'authentification approprié avec la [Matrice d'Authentification](./references/auth-matrix.md).

3. **Phase 3 : Migration Technique (Code & Configuration)**
   - **Mode SOAP** : Modifier les URLs et injecter les en-têtes HTTP requis (`X-IOSW-AUTH`, certificats mTLS CN).
   - **Mode REST** : Suivre le [Guide de Conversion SOAP vers REST](./references/soap-to-rest-conversion.md).
   - Intégrer les composants modèles :
     - [Composant Token Client Okapi v2 Java](./assets/OkapiTokenService.java.template)
     - [Intercepteur HTTP d'Authentification Gat'Ape](./assets/GatapeAuthInterceptor.java.template)

4. **Phase 4 : Validation des Flux & Non-Régression**
   - Tester l'ouverture des flux vers les adresses IP NNC sur le port 443 / 8443.
   - Exécuter la suite de tests automatisés.

## Documents de Référence
- [Spécifications Legacy IOSW](./references/iosw-legacy-specs.md)
- [Spécifications Gat'Ape v2 NNC](./references/gatape-nnc-specs.md)
- [Matrice des Modes d'Authentification](./references/auth-matrix.md)
- [Gestion d'un Consommateur Multi-API / Multi-Scope](./references/multi-api-consumer.md)
- [Validation de Sécurité Expositeur (WSP)](./references/provider-token-validation.md)
- [Règles d'Hébergement BRMC & Cloud Journey](./references/brmc-cloud-hosting.md)
- [Guide de Conversion SOAP vers REST](./references/soap-to-rest-conversion.md)
- [Check-List d'Audit Applicatif](./references/audit-checklist.md)
