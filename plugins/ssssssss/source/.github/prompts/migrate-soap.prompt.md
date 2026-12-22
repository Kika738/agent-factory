---
description: "Exécuter une migration technique conservant le contrat SOAP de l'application vers la passerelle Gat'Ape v2 NNC."
agent: "Gat'Ape SOAP Migrator"
---

Migrez les services SOAP de cette application de l'ancienne passerelle IOSW vers **Gat'Ape v2 NNC** en conservant intégralement le contrat SOAP/WSDL.

Veuillez effectuer les actions suivantes :
1. Mettre à jour toutes les URLs d'endpoints vers les FQDN NNC (`*.private.gatape.api.intraorange`, `*.xl.gatape.api.intraorange` ou `*.gatape.orangeapi.com`).
2. Mettre à jour l'authentification :
   - Configurer l'en-tête `X-IOSW-AUTH` pour la passerelle si l'application utilise l'authentification Basic Auth IOSW.
   - S'assurer de la compatibilité mTLS (CN de certificat) ou Okapi v2 JWT le cas échéant.
3. Ne modifier aucun schéma XML/XSD ni aucune structure de contrat WSDL.
4. Mettre à jour les propriétés dans les fichiers de configuration (`application.yml` ou `application.properties`).
5. Valider qu'aucune modification de la logique métier n'a été introduite.
