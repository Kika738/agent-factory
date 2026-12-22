# Spécifications de la Passerelle Historique IOSW (Legacy)

## Contexte
IOSW est la passerelle SOAP historique d'Orange (déployée depuis 2007). Son décommissionnement définitif est fixé à **2027**.

## Caractéristiques Principales d’IOSW
- **Protocole exclusif** : SOAP / WSDL (HTTP / HTTPS).
- **Limites de taille** :
  - Taille maximale des requêtes/réponses : **<= 2 Mo**.
  - Attachements (ex: MTOM) : **<= 5 Mo**.
- **Volumétrie standard** : <= 20 req/s par consommateur.
- **Gestion via Portail WDM** (Web Directory Management) :
  - Inscription des applications fournies (WSP).
  - Inscription des applications consommatrices (WSC).
  - Gestion des souscriptions contrat client/fournisseur.

## Modes d'Authentification Historiques IOSW
1. **Basic Auth via `X-IOSW-AUTH`** :
   - En-tête HTTP spécifique `X-IOSW-AUTH: Basic <credentials_base64>` utilisé pour authentifier le client auprès d'IOSW tout en laissant l'en-tête standard `Authorization` libre pour le backend provider.
2. **WS-Security (`X-IOSW-WSSE` ou jeton UsernameToken)** :
   - En-tête XML WSSE ou en-tête HTTP `X-IOSW-WSSE`.
3. **mTLS (Certificat Client)** :
   - Authentification mutuelle via certificats PKI Orange.

## Fichiers Applicatifs Typiques Contenant des Références IOSW
- `src/main/resources/application.yml` ou `application.properties`
- `src/main/resources/spring/spring-ws-config.xml` ou `cxf-config.xml`
- Declarations WSDL/XSD sous `src/main/resources/wsdl/`
- Pom.xml : dépendances `cxf-rt-frontend-jaxws`, `spring-boot-starter-web-services`, `wsdl4j`, `axis`, `jaxb-runtime`.
