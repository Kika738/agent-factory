# Check-List d'Audit Applicatif de Non-Régression

Utilisez cette check-list lors de l'analyse initiale et lors du contrôle final post-migration.

## 1. Inventaire Technique
- [ ] Version Java du projet identifiée (`java.version` dans `pom.xml` ou `build.gradle`).
- [ ] Version Spring / Spring Boot identifiée (`spring-boot.version`).
- [ ] Imports vérifiés : `javax.servlet` / `javax.xml` vs `jakarta.servlet` / `jakarta.xml`.
- [ ] Dépendances SOAP identifiées (Apache CXF, Spring WebServices, JAX-WS, Axis, Metro).

## 2. Cartographie des Endpoints & Propriétés
- [ ] Toutes les propriétés contenant des URLs SBM/IOSW sont recensées (`application*.yml`, `properties`).
- [ ] Recherche globale du terme `iosw`, `hbx.geo.infra.ftgroup`, `apigw.orange.fr` effectuée.
- [ ] URLs d'environnement (Dev, Intégration, Préprod, Prod NNC) externalisées.

## 3. Sécurité & Authentification
- [ ] Mode d'authentification identifié (Basic Auth `X-IOSW-AUTH`, mTLS, Okapi v2 JWT).
- [ ] Si mTLS : Certificats publics PEM enregistrés sur ASAP4Provider / ODI avec validation du CN.
- [ ] Aucune clé secrète, aucun mot de passe n'est commité en clair dans les fichiers source.
- [ ] Les jetons JWT Okapi v2 sont gérés avec mise en cache et renouvellement automatique avant expiration.

## 4. Tests et Validation
- [ ] Tests unitaires exécutés avant toute modification et 100% passants.
- [ ] WireMock ou Mocks configurés pour simuler la passerelle Gat'Ape NNC et le serveur d'authentification Okapi.
- [ ] Aucune altération des payloads ni des codes d'erreur métier dans les réponses.
- [ ] Tests d'intégration et de non-régression exécutés post-migration et 100% passants.
