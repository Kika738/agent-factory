---
description: "Vérifier la non-régression applicative après la migration vers Gat'Ape v2 NNC en créant ou exécutant la suite de tests."
agent: "Gat'Ape Non-Regression Tester"
---

Vérifiez qu'aucune régression n'a été introduite dans le projet suite à la migration vers Gat'Ape v2 NNC.

Veuillez :
1. Examiner les tests automatisés existants dans `src/test`.
2. Générer ou compléter les tests d'intégration avec WireMock pour valider les nouveaux endpoints Gat'Ape NNC et la transmission des en-têtes HTTP / jetons JWT Okapi.
3. Exécuter la suite de tests (`mvn test` ou `./gradlew test`).
4. Confirmer que 100% des cas nominaux et d'erreur métier fonctionnent exactement comme avant la migration.
5. Fournir un rapport de validation de non-régression.
