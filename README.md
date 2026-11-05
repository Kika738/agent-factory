# Agent Factory

Agent Factory regroupe les agents, applications et solutions, avec un catalogue statique consultable dans `frontend/`.

## Structure

- `solutions/`: solutions réutilisables, dont `soap-to-rest/`.
- `applications/`: packages applicatifs, dont `gestion-commandes/`.
- `schemas/`: schémas des manifests.
- `scripts/`: génération et validation du catalogue, packaging et build du site.
- `tests/`: tests unitaires des scripts.
- `frontend/`: site statique du catalogue.

## Commandes

```bash
pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/generate_catalog.py
python scripts/validate_catalog.py
python scripts/build_site.py
```