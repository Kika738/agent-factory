# Matrice d'Authentification : IOSW vers Gat'Ape v2 NNC

## Synthèse de Correspondance des Modes d'Authentification

| Mode Historique IOSW | Mode Cible Gat'Ape v2 (SOAP) | Mode Cible Gat'Ape v2 (REST) | Configuration Requis |
|----------------------|-------------------------------|------------------------------|----------------------|
| **mTLS (Certificat)** | **mTLS NNC Privé/Public** | **mTLS + JWT Okapi v2** | Déclaration du cert public PEM sur ODI. Gat'Ape valide le **CN** du certificat. |
| **Basic Auth (`X-IOSW-AUTH`)** | **Basic Auth Custom Header (`X-IOSW-AUTH`)** | **OAuth2 Client Credentials (Okapi v2)** | Nécessite une dérogation sécurité pour Basic Auth sur Gat'Ape. Injection de `X-IOSW-AUTH`. |
| **WSSE / UsernameToken** | **mTLS / JWT Okapi v2** | **OAuth2 Client Credentials** | Remplacement du header WSSE par un jeton Bearer JWT Okapi v2. |

## En-têtes HTTP Propagés par Gat'Ape
Lorsqu'une requête traverse Gat'Ape, la passerelle enrichit la requête transmise au service backend avec les en-têtes suivants :

- `X-GATAPE-Client-Id` : Identifiant de l'application cliente dans Gat'Ape.
- `X-GATAPE-Authenticated-Application` : Identifiant / Username extrait de `X-IOSW-AUTH`.
- `X-IOSW-WSSE` (Optionnel) : Transmis pour rétrocompatibilité ascendante avec les contrôles IOSW.

> **Règle de sécurité** : Les applications clientes ne doivent JAMAIS envoyer d'en-tête `X-GATAPE-*`. Gat'Ape les supprime automatiquement si un client tente de les injecter.
