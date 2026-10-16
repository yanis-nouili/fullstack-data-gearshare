# Review du schéma : séance 3

## Étape 2 : comportement de suppression d'un compte utilisateur

Décision : on garde l'historique des réservations et des items dans tous les cas. Supprimer un
compte ne doit jamais effacer les prêts que d'autres utilisateurs ont faits sur son matériel, ni
ses propres emprunts passés (preuve en cas de litige, avis, réputation).

En pratique, "supprimer son compte" n'exécute jamais de `DELETE FROM users` : c'est une
anonymisation (mise à jour de `email`, `display_name`, `password_hash` vers des valeurs non
identifiantes), implémentée côté application en séance 4. Le `ON DELETE CASCADE` sur
`items.owner_id` (imposé par le schéma de l'étape 1) ne se déclenche donc jamais en pratique. Et
l'absence de comportement de suppression sur `reservations.borrower_id` bloque de toute façon un
`DELETE` tant que l'utilisateur a des réservations, ce qui va dans le même sens.

## Étape 6 : extension du schéma (avis, tags)

### Mécanisme garantissant chaque règle métier

| Règle | Mécanisme |
|---|---|
| Note entre 1 et 5 | `CHECK (note BETWEEN 1 AND 5)` sur `avis.note` |
| Commentaire optionnel | Pas de `NOT NULL` sur `avis.commentaire` |
| Un seul avis par réservation | `UNIQUE` sur `avis.reservation_id` |
| Avis lié à exactement une réservation | Clé étrangère `NOT NULL` sur `avis.reservation_id` |
| Réservation `terminee` au moment de l'avis | Rien. Aucune contrainte SQL simple ne peut vérifier l'état d'une ligne d'une autre table au moment de l'insertion. Un trigger `BEFORE INSERT` pourrait le faire, mais c'est de la logique métier, pas un invariant structurel, et le cours déconseille ce genre de trigger. Laissé à l'application (séance 4). |
| Un matériel peut porter plusieurs tags, un tag plusieurs matériels | Table de liaison `item_tags` avec clé primaire composite `(item_id, tag_id)` |
| Libellé de tag unique | `UNIQUE` sur `tags.libelle` |
| Libellé de tag en minuscules | `CHECK (libelle = lower(libelle))` |
| Pas de réservations actives qui se chevauchent sur un même item | Contrainte d'exclusion `EXCLUDE USING gist (item_id WITH =, daterange(date_debut, date_fin, '[]') WITH &&) WHERE (statut = 'active')`, via l'extension `btree_gist`. Garanti réellement en base, pas laissé à l'applicatif. |

### Grille de contrôle

| Point de contrôle | OK / KO | Ce que j'ai corrigé |
|---|---|---|
| Chaque table a une clé primaire | OK | - |
| Les clés étrangères sont déclarées avec `REFERENCES` | OK | - |
| Les `ON DELETE` sont explicites et cohérents avec le métier | OK | `avis` et `item_tags` en `CASCADE` : un avis ou une association de tag n'a pas de sens sans la réservation/l'item qu'il référence |
| La règle « un seul avis par réservation » est garantie par une contrainte `UNIQUE` | OK | - |
| La note est bornée par un `CHECK (note BETWEEN 1 AND 5)` | OK | - |
| La table de liaison item/tag a une clé primaire composite | OK | - |
| Le libellé de tag est `UNIQUE` | OK | - |
| Les contraintes sont nommées | OK | - |
| Des index existent sur les clés étrangères | OK | `avis.reservation_id` couvert par l'index implicite de sa contrainte `UNIQUE` ; `item_tags.item_id` couvert par la clé composite ; `item_tags.tag_id` indexé explicitement (`item_tags_tag_id_idx`) |
| Le non-chevauchement est réellement garanti (contrainte) ou explicitement laissé à l'applicatif | OK | Garanti en base par une contrainte `EXCLUDE` (pas laissé à l'applicatif) |
| Aucun type flottant pour un montant, aucun `TIMESTAMP` sans fuseau | OK | `avis.created_at` en `TIMESTAMPTZ` ; aucun nouveau champ monétaire introduit dans cette extension |

Tous les cas testés dans `sql/tests-contraintes.sql` échouent pour la raison attendue (voir ce
fichier), y compris les deux cas bonus (tag en majuscules, chevauchement de réservations actives).
