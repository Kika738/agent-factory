# Spécifications Techniques Gat'Ape v2 (Datacenters NNC)

## 1. Déclinaisons de la Passerelle Gat'Ape v2
Gat'Ape est l'enabler de sécurité standard d'Orange France (SLA Or 24/7). Elle existe sous trois déclinaisons :
- **Gat'Ape Privé** : Pour les expositions et accès internes Orange (tailles de requêtes et réponses < 5 Mo).
- **Gat'Ape XL** : Pour les expositions internes Orange nécessitant des tailles de requêtes et/ou réponses importantes (> 5 Mo jusqu'à 100 Mo) **ou** avec authentification Basic Auth / mTLS.
- **Gat'Ape Public** : Pour les expositions sur Internet (applications Orange accessibles hors réseau interne).

## 2. Cartographie des URLs & FQDN (Migrés vers NNC)

| Instance Gat'Ape | Ancienne URL SBM (Dépréciée) | Nouvelle URL Cible NNC |
|------------------|------------------------------|------------------------|
| **Gat'Ape Privé** | `*.api.hbx.geo.infra.ftgroup` | `*.private.gatape.api.intraorange` |
| **Gat'Ape XL** | `*.api.xl.hbx.geo.infra.ftgroup` | `*.xl.gatape.api.intraorange` |
| **Gat'Ape Public** | `*.apigw.orange.fr` / `apigw-staging` | `*.gatape.orangeapi.com` |

## 3. Serveurs d'Autorisation (Authorization Servers)

| Serveur | Usage / Grant Type | Ancienne URL SBM | Nouvelle URL Target NNC |
|---------|-------------------|------------------|--------------------------|
| **Okapi Privé Token** | M2M / Client Credentials | `https://okapi-v2.api.hbx.geo.infra.ftgroup/v2/token` | `https://okapi-v2.private.gatape.api.intraorange/v2/token` |
| **Okapi Privé JWKS** | Signature JWT Key Set | `https://okapi-v2.api.hbx.geo.infra.ftgroup/v2/jwks` | `https://okapi-v2.private.gatape.api.intraorange/v2/jwks` |
| **Okapi Public Token** | M2M Public Internet | `https://okapi-v2-public.apigw.orange.fr/v2/token` | `https://okapi-v2.gatape.orangeapi.com/v2/token` |
| **Paprica Token** | U2M / Auth Code PKCE | `https://paprica.api.hbx.geo.infra.ftgroup/oidc/token` | `https://paprica.private.gatape.api.intraorange/oidc/token` |

## 4. IP Datacenters NNC et Ouverture de Flux (Port 443 / 8443)

### Adresses IP NNC Côté Client (Consommateur Sortant)
- **Gat'Ape Privé** :
  - CH1 (Chartres) : `10.114.37.67`
  - ND1 (Normandie 1) : `10.114.196.34`
  - ND2 (Normandie 2) : `10.114.122.193`
- **Gat'Ape XL** :
  - CH1 : `10.114.37.68`
  - ND1 : `10.114.196.35`
  - ND2 : `10.114.122.194`

### Groupes GREF pour Cloud Journey / FluxaaS
- **Consommateur Sortant (Gat'Ape Privé / XL)** : `1AI_ALL_ZSA_VIP_OP_GAA_PRIV` (Port 443)
- **Service Entrant (Gat'Ape Privé / XL)** : `1AI_ALL_ZSA_NAT_OP_GAA_PRIV` (Port 443, 8443)
- **Service Entrant (Gat'Ape Public)** : `1AI_ALL_ZSA_NAT_OP_GAA_PUB` (Port 443)
