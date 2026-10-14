# Review du schéma — séance 3

## Étape 2 — comportement de suppression d'un compte utilisateur

Décision : on garde l'historique des réservations et des items dans tous les cas. Supprimer un
compte ne doit jamais effacer les prêts que d'autres utilisateurs ont faits sur son matériel, ni
ses propres emprunts passés (preuve en cas de litige, avis, réputation).

En pratique, "supprimer son compte" n'exécute jamais de `DELETE FROM users` : c'est une
anonymisation (mise à jour de `email`, `display_name`, `password_hash` vers des valeurs non
identifiantes), implémentée côté application en séance 4. Le `ON DELETE CASCADE` sur
`items.owner_id` (imposé par le schéma de l'étape 1) ne se déclenche donc jamais en pratique. Et
l'absence de comportement de suppression sur `reservations.borrower_id` bloque de toute façon un
`DELETE` tant que l'utilisateur a des réservations, ce qui va dans le même sens.
