# AGENTS.md — GearShare

Plateforme de prêt de matériel entre étudiants. Source de vérité pour tout outil agentique
(Copilot, Claude Code, Codex) travaillant sur ce dépôt.

## Stack et arborescence

- **Backend** : FastAPI + SQLAlchemy 2.0 + Alembic + PostgreSQL, dans `backend/`.
  - `app/routers/` — routes HTTP, aucun SQL, aucune règle métier.
  - `app/services/` — règles métier, aucun `HTTPException` (seulement des exceptions de
    `app/core/exceptions.py`), aucun `commit()`.
  - `app/repositories/` — accès SQLAlchemy, aucun `commit()`.
  - `app/schemas/` — contrats Pydantic (validation d'entrée, formes de sortie).
  - `app/models/` — tables SQLAlchemy.
  - `app/core/` — config, sécurité (hash, JWT), exceptions de domaine.
  - `backend/tests/` — pytest, fixtures dans `conftest.py`.
  - `backend/alembic/` — migrations.
- **Frontend** : FastAPI + Jinja2 (rendu serveur), dans `frontend/`. Appelle le backend via
  `app/api_client.py`. Session via cookie JWT (`HttpOnly`), jamais de secret côté frontend.

## Commandes

```bash
docker compose up -d                                  # démarrer toute la stack
docker compose run --rm backend pytest                # lancer les tests
docker compose exec backend alembic revision --autogenerate -m "message"   # créer une migration
docker compose exec backend alembic upgrade head       # appliquer les migrations
docker compose down                                    # arrêter
```

## Conventions

- Logique métier : uniquement dans `app/services/`. Les routers appellent un service et rendent
  un `response_model`.
- Codes HTTP : via `STATUS_PAR_EXCEPTION` dans `app/main.py` (`RessourceIntrouvable` → 404,
  `ConflitMetier` → 409, `AccesRefuse` → 403, `EmailDejaUtilise` → 409). Ne pas lever de
  `HTTPException` dans un service.
- Identité : toujours tirée du jeton (`CurrentUser` / `get_current_user`), jamais d'un champ
  `owner_id`/`borrower_id` envoyé dans le corps de la requête.
- Tests d'une nouvelle feature : nommage `test_ac_<story>_<critère>_...` (ex.
  `test_ac_01_2_avis_double_refuse`), un test par critère d'acceptation.
- Règles garantissables en base (unicité, bornes) : contrainte SQL (`UNIQUE`, `CHECK`) nommée,
  pas seulement une vérification Python.

## Interdits

- Pas de secret en clair dans le code ou les fichiers commités (`.env` est dans `.gitignore`).
- Pas de modification d'une migration déjà appliquée/commitée : en écrire une nouvelle.
- Pas d'identité (user id) lue dans le corps d'une requête : toujours le jeton.
