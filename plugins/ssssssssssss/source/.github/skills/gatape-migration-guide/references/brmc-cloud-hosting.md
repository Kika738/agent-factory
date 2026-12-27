# Gestion de l'Hébergement : BRMC vs Cloud Journey (Move To Cloud)

## 1. Applicatif Hébergé sur BRMC
Pour les applications hébergées sur les infrastructures **BRMC**, l'accès aux passerelles Gat'Ape v2 NNC nécessite des ouvertures de flux explicites sur le firewall applicatif (SGIC).

### Flux Sortants Consommateur (WSC) depuis BRMC :
L'application doit demander l'ouverture du flux sortant HTTPS (Port 443) vers les adresses IP NNC :

- **Gat'Ape Privé NNC** :
  - `10.114.37.67` (Chartres - CH1)
  - `10.114.196.34` (Normandie 1 - ND1)
  - `10.114.122.193` (Normandie 2 - ND2)
- **Gat'Ape XL NNC** :
  - `10.114.37.68` (Chartres - CH1)
  - `10.114.196.35` (Normandie 1 - ND1)
  - `10.114.122.194` (Normandie 2 - ND2)

## 2. Applicatif Hébergé sur le Cloud (SoIaaS, SoPaaS, SoCaaS, Digital Factory)
Pour les applications hébergées dans les zones Cloud (IAC) :

- Utiliser l'outil **Cloud Journey** (`https://cloudjourney.si.fr.intraorange/mySpace`) ou **Oasis / FluxaaS**.
- Références GREF pour les ouvertures de flux :
  - **Flux Sortant Client (Privé / XL)** : `1AI_ALL_ZSA_VIP_OP_GAA_PRIV` (Port 443)
  - **Flux Entrant Provider (Privé / XL)** : `1AI_ALL_ZSA_NAT_OP_GAA_PRIV` (Port 443 / 8443)
