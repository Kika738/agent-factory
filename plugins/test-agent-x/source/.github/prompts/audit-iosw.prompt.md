---
description: "Effectuer un audit complet du codebase pour recenser toutes les dépendances, endpoints, en-têtes et configurations liés à la passerelle IOSW."
agent: "Gat'Ape Codebase Auditor"
---

Effectuez un audit exhaustif de ce projet afin d'identifier l'ensemble des éléments liés à la passerelle IOSW et de préparer la migration vers Gat'Ape v2 NNC.

Veuillez analyser :
1. Les fichiers de configuration (`application.yml`, `application.properties`, XML Spring, WSDL/XSD).
2. Les classes Java de consommation SOAP (`WebServiceTemplate`, CXF, JaxWsProxy, `RestTemplate`, etc.) ou d'exposition.
3. Les en-têtes HTTP spécifiques utilisés (`X-IOSW-AUTH`, `X-IOSW-WSSE`, `Authorization`).
4. La présence de certificats SSL, keystores ou truststores.
5. La version de Java et de Spring / Spring Boot.

Produisez un rapport d'audit détaillé avec les recommandations de migration (mode SOAP vs REST).
