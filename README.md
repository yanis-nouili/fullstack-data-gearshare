# GearShare

Plateforme de prêt de matériel entre étudiants. Projet du module fullstack data 2026.

## Structure du dépôt

```text
.
├── backend/        API FastAPI (routers, services, repositories, schemas, modeles)
│   ├── app/
│   ├── tests/      Suite pytest (contrat HTTP, autorisation, fixtures isolées)
│   └── alembic/    Migrations
├── frontend/       Rendu serveur Jinja2, appelle le backend via ApiClient
├── docs/           Fiches feature, plans d'implementation, templates
├── AGENTS.md       Conventions et commandes pour tout outil agentique sur ce depot
├── tp-db/          Schema PostgreSQL de la séance 3 (exercice independant)
├── docker-compose.yml   Services db, migrate, backend (8000), frontend (8080)
├── .env.example         Variables d'environnement (copier en .env, jamais commiter .env)
├── SPEC-reservations.md    Spec donnée a l'agent pour générer la ressource reservations
├── REVIEW.md               Review du code généré par l'agent (séance 1)
├── MUTATION-TESTING.md     Exercice de test de mutation (séance 2)
```

## Lancer l'app

Depuis la racine du dépôt (après avoir copié `.env.example` en `.env`) :

```bash
docker compose up -d
```

Backend sur `http://localhost:8000` (doc interactive : `/docs`), frontend sur `http://localhost:8080`.

## Pour tester l'application

`docker compose up -d` peuple automatiquement la base (service `seed`, après les migrations,
avant le démarrage du backend) avec deux comptes de démo et trois objets :

- Comptes : `demo.alice@esiee.fr` et `demo.bob@esiee.fr`, mot de passe `DemoGearShare123` pour
  les deux.
- Alice possède les objets (vélo, perceuse, tente) ; se connecter en Bob pour
  réserver/favoriser/contacter sans rien créer soi-même.

Le seed est idempotent (ne fait rien si déjà peuplé) ; pour le relancer à la main :
`docker compose exec backend python -m app.seed`.

**Option manuelle** — créer ses propres comptes :

1. Aller sur `http://localhost:8080/inscription` et créer un premier compte (ex. `a@esiee.fr`).
2. Se connecter avec ce compte et créer un objet (`/items` → formulaire de création).
3. Se déconnecter, créer un second compte (ex. `b@esiee.fr`) : la plupart des features ont du
   sens entre deux comptes différents (réserver, mettre en favori, contacter le propriétaire,
   laisser un avis, noter l'emprunteur).
4. Avec le compte B, aller sur l'objet créé par A pour réserver, mettre en favori, ou cliquer
   sur "Contacter le propriétaire" (page `/items/{id}`) pour tester la messagerie
   (`/messages`).

## Lancer les tests

```bash
docker compose run --rm backend pytest
```

## Authentification

JWT (HS256), secret dans `JWT_SECRET` (obligatoire, pas de valeur par défaut). Durée de vie du
jeton fixée à 60 minutes (`JWT_EXPIRE_MINUTES`) : compromis retenu pour ce projet entre confort
(pas de reconnexion trop fréquente) et surface d'exposition en cas de vol du jeton — un jeton
plus court limiterait la fenêtre d'abus mais degraderait l'experience ; pas de refresh token dans
ce MVP.

## Base de données (séance 3)

Le schéma PostgreSQL de la séance 3 vit dans `tp-db/`, exercice indépendant du schéma SQLAlchemy
réel utilisé par le backend (`backend/app/models/`) :

```bash
cd tp-db
docker compose up -d
docker compose exec db psql -U gearshare -d gearshare
```

Contenu : `sql/init/01-schema.sql` et `02-seed.sql` (schéma et données de base), `03-schema-v2.sql`
(extension avec avis et tags), `sql/requetes.sql` (requêtes de l'étape 3), `sql/tests-contraintes.sql`
(preuve que les contraintes fonctionnent), `MESURES.md` (index et `EXPLAIN ANALYZE`),
`REVIEW-schema.md` (décisions de conception et grille de review).

## Features ajoutées après la séance 6 et démarche suivie

Chaque feature listée ci-dessous a son propre dossier `docs/features/<nom>/` avec :
`fiche.md` (besoin, user stories, critères d'acceptation, décisions), `plan.md` (plan
d'implémentation étape par étape) et `retour.md` (retour d'expérience honnête : ce qui a
fonctionné, ce qui a été compliqué, ce qui serait fait différemment) :

- `docs/features/avis/` — avis sur un objet après une réservation terminée (séance 6).
- `docs/features/notation-emprunteur/` — symétrique : le propriétaire note l'emprunteur.
- `docs/features/mes-reservations/` — page listant mes emprunts et mes prêts.
- `docs/features/favoris/` — mettre un objet en favori, page dédiée.
- `docs/features/recherche-items/` — recherche par titre et filtre de disponibilité.
- `docs/features/messagerie/` — contact direct avec le propriétaire d'un objet, sans
  réservation requise, badge de messages non lus.

Chaque tag git `feature-<nom>` marque l'état du dépôt juste après le merge de cette feature.

## État du projet par séance

- Séance 1 : CRUD `items`, ressource `reservations` spécifiée et générée via Copilot
  (`SPEC-reservations.md`, `REVIEW.md`).
- Séance 2 : suite de tests pytest, couverture à 100%, exercice de test de mutation
  (`MUTATION-TESTING.md`).
- Séance 3 : schéma PostgreSQL complet avec contraintes, transactions, index, extension du schéma
  (`tp-db/`).
- Séance 4 : séparation `backend/`/`frontend/`, SQLAlchemy + Alembic, couches
  routers/services/repositories, frontend Jinja2.
- Séance 5 : authentification JWT (inscription/connexion), autorisation par propriété (403),
  tests de sécurité (`backend/tests/test_authorization.py`, `test_auth.py`).
- Séance 6 : outillage agentique (`AGENTS.md`, skill `fiche-feature`, agents
  planificateur/relecteur) et feature "avis" déroulée avec ce workflow (fiche → plan →
  implémentation → revue, `docs/features/avis/`).
- Post-séance 6 : feature bonus "notation de l'emprunteur" (`docs/features/notation-emprunteur/`,
  même workflow fiche → plan → implémentation → revue avec mutation testing), retour
  d'expérience honnête par feature (`docs/features/<nom>/retour.md`), affichage de
  l'identité connectée dans l'en-tête, feature "mes réservations"
  (`docs/features/mes-reservations/`, page `/mes-reservations` listant emprunts et prêts),
  correction de l'auto-réservation (403 sur son propre objet), feature "favoris"
  (`docs/features/favoris/`, bouton favori sur `/items` et la page objet, page `/favoris`),
  feature "recherche-items" (`docs/features/recherche-items/`, recherche par titre et filtre de
  disponibilité sur `/items`), feature "messagerie" (`docs/features/messagerie/`, contact direct
  avec le propriétaire d'un objet sans réservation, pages `/messages` et `/messages/{id}`, badge
  de messages non lus).
