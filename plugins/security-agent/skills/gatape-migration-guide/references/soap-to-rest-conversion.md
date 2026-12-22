# Guide de Refactoring SOAP vers REST Gat'Ape

## Principes de Conversion
Lors de la migration d'un contrat WSDL/SOAP vers une API REST HTTP/JSON sur Gat'Ape v2 NNC, suivez cette méthode structurée :

## 1. Mapping des Opérations WSDL vers les Verbes REST HTTP

| Opération WSDL / SOAP | Verbe HTTP | URI REST Recommandée | Format Body | Status Code Nominal |
|-----------------------|------------|----------------------|-------------|---------------------|
| `get...` / `find...` / `search...` | `GET` | `/v1/resources?param=val` | Aucun (Query params) | `200 OK` |
| `get...ById` / `consult...` | `GET` | `/v1/resources/{id}` | Aucun | `200 OK` / `404 Not Found` |
| `create...` / `add...` | `POST` | `/v1/resources` | JSON Body | `201 Created` |
| `update...` / `modify...` | `PUT` / `PATCH` | `/v1/resources/{id}` | JSON Body | `200 OK` / `204 No Content` |
| `delete...` / `remove...` | `DELETE` | `/v1/resources/{id}` | Aucun | `204 No Content` |
| Traitement complexe non-CRUD | `POST` | `/v1/resources/{id}/actions/process` | JSON Body | `200 OK` |

## 2. Traduction des Objets de Données (XSD vers DTO Java / JSON)
- Conserver les mêmes noms de propriétés métier en convertissant la casse XML (ex: `CamelCase` ou `snake_case`) en **camelCase JSON standard**.
- Utiliser Jackson pour le parsing JSON (`@JsonProperty`).
- Remplacer les types XML (`XMLGregorianCalendar`) par des types Java 8+ modernes (`java.time.Instant`, `java.time.LocalDate`, `java.time.OffsetDateTime`).

## 3. Gestion Uniforme des Erreurs (SOAP Fault vers Error DTO JSON)
Remplacer les enveloppes `soapenv:Fault` par une réponse d'erreur JSON structurée gérée par un `@RestControllerAdvice` Spring :

```json
{
  "code": "RESOURCE_NOT_FOUND",
  "message": "La ressource demandée n'existe pas.",
  "details": [
    {
      "field": "customerId",
      "issue": "Identifiant client inconnu"
    }
  ],
  "timestamp": "2026-09-14T10:15:30Z"
}
```

## 4. Documentation OpenAPI 3.0 (Springdoc)
Annoter le `@RestController` pour générer automatiquement la spec OpenAPI 3.0 :
```java
@Operation(summary = "Consultation du contrat client", description = "Migré depuis le service SOAP ConsultContractWS")
@ApiResponses(value = {
    @ApiResponse(responseCode = "200", description = "Contrat trouvé"),
    @ApiResponse(responseCode = "404", description = "Contrat non trouvé"),
    @ApiResponse(responseCode = "500", description = "Erreur interne")
})
```
