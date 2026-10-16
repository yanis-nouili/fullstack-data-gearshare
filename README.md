# GearShare

Plateforme de prêt de matériel entre étudiants. Projet du module fullstack data 2026.

## Structure du dépôt

```text
.
├── app/            API FastAPI (ressources items et reservations)
├── tests/          Suite pytest (contrat HTTP, fixtures, isolation)
├── tp-db/          Schema PostgreSQL de la séance 3 (pas encore relié a l'API)
├── Dockerfile, docker-compose.yml, requirements.txt   API
├── SPEC-reservations.md    Spec donnée a l'agent pour générer la ressource reservations
├── REVIEW.md               Review du code généré par l'agent (séance 1)
├── MUTATION-TESTING.md     Exercice de test de mutation (séance 2)
```

## Lancer l'API

Depuis la racine du dépôt :

```bash
docker compose up --build
```

L'API répond sur `http://localhost:8000`, documentation interactive sur `http://localhost:8000/docs`.

## Lancer les tests

```bash
docker compose run --rm api pytest --cov=app --cov-report=term-missing
```

## Base de données (séance 3)

Le schéma PostgreSQL de la séance 3 vit dans `tp-db/`, indépendamment de l'API pour le moment
(la liaison avec SQLAlchemy arrive en séance 4) :

```bash
cd tp-db
docker compose up -d
docker compose exec db psql -U gearshare -d gearshare
```

Contenu : `sql/init/01-schema.sql` et `02-seed.sql` (schéma et données de base), `03-schema-v2.sql`
(extension avec avis et tags), `sql/requetes.sql` (requêtes de l'étape 3), `sql/tests-contraintes.sql`
(preuve que les contraintes fonctionnent), `MESURES.md` (index et `EXPLAIN ANALYZE`),
`REVIEW-schema.md` (décisions de conception et grille de review).

## État du projet par séance

- Séance 1 : CRUD `items`, ressource `reservations` spécifiée et générée via Copilot
  (`SPEC-reservations.md`, `REVIEW.md`).
- Séance 2 : suite de tests pytest, couverture à 100%, exercice de test de mutation
  (`MUTATION-TESTING.md`).
- Séance 3 : schéma PostgreSQL complet avec contraintes, transactions, index, extension du schéma
  (`tp-db/`).
