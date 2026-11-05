export async function loadCatalog() {
  for (const url of ["catalog/catalog.json", "../catalog/catalog.json"]) {
    const response = await fetch(url);
    if (response.ok) {
      return response.json();
    }
  }
  throw new Error("Impossible de charger le catalogue.");
}

export function flattenCatalog(catalog) {
  return ["agents", "applications", "solutions"].flatMap((kind) =>
    (Array.isArray(catalog[kind]) ? catalog[kind] : []).map((item) => ({ ...item, kind })),
  );
}
