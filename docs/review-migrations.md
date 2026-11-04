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
