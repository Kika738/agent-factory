import { flattenCatalog, loadCatalog } from "./catalog.js";

const status = document.querySelector("#catalog-status");
const list = document.querySelector("#catalog-list");
const search = document.querySelector("#catalog-search");
let entries = [];

function renderCatalog() {
  const query = search.value.trim().toLocaleLowerCase();
  const matches = entries.filter((entry) =>
    `${entry.name ?? ""} ${entry.description ?? ""} ${entry.kind}`.toLocaleLowerCase().includes(query),
  );
  list.replaceChildren(...matches.map((entry) => {
    const article = document.createElement("article");
    article.className = "catalog-item";
    const kind = document.createElement("p");
    kind.className = "catalog-kind";
    kind.textContent = entry.kind;
    const title = document.createElement("h2");
    title.textContent = entry.name ?? "Sans nom";
    const description = document.createElement("p");
    description.textContent = entry.description ?? "Aucune description disponible.";
    article.append(kind, title, description);
    return article;
  }));
  status.textContent = matches.length ? `${matches.length} élément(s)` : "Aucun élément dans le catalogue.";
}

search.addEventListener("input", renderCatalog);

try {
  entries = flattenCatalog(await loadCatalog());
  renderCatalog();
} catch (error) {
  status.textContent = error.message;
}
