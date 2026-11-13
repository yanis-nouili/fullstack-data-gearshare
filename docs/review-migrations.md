# Review des migrations

## Le piege du renommage (etape 3bis)

Deux items inserés en base (`Velo` a 8.50, `Perceuse` a 5.00), puis renommage de la colonne
`tarif_jour` en `prix_jour` dans le modele `Item`, et generation de la migration avec
`alembic revision --autogenerate`.

Migration generee par Alembic :

```python
def upgrade() -> None:
    op.add_column('items', sa.Column('prix_jour', sa.Numeric(precision=8, scale=2), nullable=False))
    op.drop_column('items', 'tarif_jour')
```

Alembic ne detecte pas un renommage : il voit une colonne ajoutee et une colonne supprimee, sans
lien entre les deux.

Prediction avant application : la table contient deja des lignes, et la nouvelle colonne
`prix_jour` est `NOT NULL` sans valeur par defaut. L'ajout de colonne doit donc echouer
immediatement sur les lignes existantes.

Resultat observe en appliquant la migration telle quelle : `psycopg.errors.NotNullViolation:
column "prix_jour" of relation "items" contains null values`. La transaction DDL a ete annulee
automatiquement, aucune donnee perdue dans ce cas precis. Mais si la colonne avait ete nullable
(ou avec un server_default), la migration aurait reussi silencieusement en laissant `prix_jour`
vide et en supprimant les valeurs de `tarif_jour` : une perte de donnees qui ne se serait vue
dans aucun message d'erreur.

Correction ecrite a la main, avec `op.alter_column(new_column_name=...)` qui renomme la colonne
sans la recreer :

```python
def upgrade() -> None:
    op.alter_column('items', 'tarif_jour', new_column_name='prix_jour')
    op.drop_constraint('items_tarif_jour_positive', 'items', type_='check')
    op.create_check_constraint('items_tarif_jour_positive', 'items', 'prix_jour > 0')


def downgrade() -> None:
    op.drop_constraint('items_tarif_jour_positive', 'items', type_='check')
    op.alter_column('items', 'prix_jour', new_column_name='tarif_jour')
    op.create_check_constraint('items_tarif_jour_positive', 'items', 'tarif_jour > 0')
```

Applique et verifie : les deux items gardent leurs tarifs (`8.50` et `5.00`) apres le
renommage, et le `downgrade()` restaure `tarif_jour` sans perte non plus.

C'etait un exercice : le modele, la migration generee et les donnees de test ont ete remis dans
leur etat d'origine ensuite.

## Traduction des exceptions metier en HTTP (etape 4)

Choix : un gestionnaire d'exceptions global (`app.exception_handler(DomainError)` dans
`main.py`), pas de `try`/`except` repete dans chaque route. Raison : les codes HTTP restent
coherents dans toute l'API par construction (une seule table `STATUS_PAR_EXCEPTION`), et chaque
nouvelle route beneficie automatiquement de la traduction sans rien ecrire de plus.

## Point de controle de l'etape 1, verifie a l'etape 4

Question posee a l'etape 1 : que se passe-t-il si une route leve une exception apres avoir
ajoute un objet a la session ? Reponse anticipee : rien n'est ecrit, grace au rollback de
`get_db`.

Verifie concretement avec un `POST /items` dont le `owner_id` n'existe pas : la base refuse
l'insertion (`ForeignKeyViolation`), et `SELECT count(*) FROM items` confirme qu'aucune ligne
n'a ete ajoutee, avant et apres l'appel. La prediction est confirmee.

Mais le code HTTP obtenu est **500**, pas le bon : l'`IntegrityError` brute de SQLAlchemy
remonte jusqu'au client sans traduction. La couche qui devrait detecter ce cas est le
**service** : avant de creer l'item, il devrait verifier que l'utilisateur `owner_id` existe
(via un `UserRepository`) et lever une exception metier `RessourceIntrouvable`, traduite en 404
propre par le gestionnaire global, au lieu de laisser la contrainte de la base le decouvrir en
dernier recours.

Ce controle n'a pas ete ajoute maintenant : `owner_id` est une valeur fournie provisoirement par
le client (`# TODO seance 5`), remplacee en seance 5 par l'utilisateur authentifie deduit du
jeton. Ecrire cette validation aujourd'hui pour la jeter a la prochaine seance n'apportait rien ;
le point reste note ici pour ne pas etre oublie.

## Modifications imposees au frontend par les changements de contrat (etape 6.4)

- **Liste et detail** : aucune modification necessaire. Le contrat de lecture n'a pas change,
  a une nuance pres : `tarif_jour` est desormais un `Decimal` serialise en chaine
  (`"8.50"` au lieu de `8.5`), transparent pour l'affichage Jinja2.
- **Creation** : `POST /items` cote backend exige maintenant `owner_id` (un item a desormais
  un proprietaire obligatoire, alors que le schema de la seance 1 n'en avait pas). Le
  formulaire du TP1 ne l'envoyait pas : l'erreur `422 owner_id : Field required` du backend
  s'affichait correctement sur le formulaire, sans modification du frontend, preuve que la
  gestion d'erreur ecrite au TP1 fonctionne meme sur un changement de contrat qu'elle n'avait
  jamais vu. Correction provisoire : `owner_id=1` fixe dans
  `frontend/app/routers/items.py::create_item`, marque `# TODO seance 5` (sera remplace par
  l'utilisateur authentifie, deduit du jeton).
- Un utilisateur de demo (`demo@esiee.fr`) insere en base pour que ce `owner_id=1` soit valide.

## Impact sur la suite de tests de la seance 2

Le passage de `items` en couches sur PostgreSQL retire `FAKE_DB` du module
`app.routers.items` : la fixture `storage` de `tests/conftest.py` qui le referencait a ete
corrigee pour ne garder que `reservations` (toujours en memoire jusqu'a l'etape 7).
`tests/test_items.py` est marque `pytest.mark.skip` : ces tests supposaient un stockage en
memoire et un schema sans `owner_id` obligatoire, ils ne s'appliquent plus tels quels. Les
reecrire sur une base de test avec transaction annulee est le premier chantier de la seance 5
(indique explicitement par le TP de cette seance).
