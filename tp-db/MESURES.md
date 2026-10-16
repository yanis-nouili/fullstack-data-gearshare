# Mesures EXPLAIN ANALYZE : séance 3, étape 5

Volume généré : 200 000 items supplémentaires appartenant à Alice (`Item de test 1` à
`Item de test 200000`, tarif aléatoire entre 1 et 51 €), via `generate_series` et `random()`.
`ANALYZE items;` lancé après insertion et après chaque création d'index.

## Recherche exacte sur `titre`

Requête : `SELECT * FROM items WHERE titre = 'Item de test 123456';`

| | Plan | Temps d'exécution |
|---|---|---|
| Avant index | Seq Scan (parcourt 200003 lignes avant de trouver la bonne) | 37.326 ms |
| Après `CREATE INDEX items_titre_idx ON items (titre);` | Index Scan | 0.162 ms |

Facteur d'accélération : environ 230x.

Explication : sans index, PostgreSQL doit lire ligne par ligne toute la table pour trouver la
correspondance exacte (coût proportionnel au nombre de lignes). Un index B-tree sur `titre`
permet de localiser directement la ligne par recherche dichotomique, sans parcourir le reste de
la table.

## (a) Recherche avec joker en tête : `titre` se terminant par `123456`

Requête : `SELECT * FROM items WHERE titre LIKE '%123456';`

Plan : Seq Scan, 46.971 ms (même ordre de grandeur qu'avant index).

Explication : un index B-tree trie les valeurs par leur début de chaîne. Un motif `%123456`
(joker en tête) ne permet de restreindre aucune plage du tri : n'importe quelle valeur peut se
terminer par ce suffixe, l'index ne sert donc à rien. PostgreSQL doit comparer chaque ligne une
par une, exactement comme sans index.

## Question bonus : l'index sert-il à un `LIKE` avec joker en fin de chaîne ?

Requête : `SELECT * FROM items WHERE titre LIKE 'Item de test 123%';`

Plan observé : Seq Scan, 25.276 ms. L'index n'est pas utilisé, contrairement à l'intuition
qu'un préfixe fixe devrait permettre de l'exploiter.

Explication : un index B-tree classique ne sert à un `LIKE` préfixe que si la collation de la
colonne est `C` (tri par ordre des octets, identique à l'ordre utilisé par `LIKE`). Ici,
`SELECT datcollate FROM pg_database` renvoie `en_US.utf8` : l'ordre de tri linguistique (qui
gère accents/majuscules) ne correspond pas à l'ordre des octets, donc l'index ne peut pas être
réutilisé pour ce type de recherche. Il faudrait recréer l'index avec l'opérateur
`varchar_pattern_ops` (`CREATE INDEX ... ON items (titre varchar_pattern_ops);`) pour que ce cas
précis bénéficie d'un index.

## (b) Filtre sur `disponible`

Toutes les 200 004 lignes de la table ont `disponible = TRUE` (aucune ligne à `FALSE`).
Index créé : `CREATE INDEX items_disponible_idx ON items (disponible);`

| Filtre | Plan | Temps d'exécution | Lignes trouvées |
|---|---|---|---|
| `disponible = TRUE` | Seq Scan (index ignoré) | 32.335 ms | 200004 |
| `disponible = FALSE` | Index Scan | 0.161 ms | 0 |

Explication : la sélectivité d'une condition déterminre si l'index est utile. `disponible = TRUE`
correspond à 100% des lignes : passer par l'index obligerait PostgreSQL à faire un aller-retour
disque par ligne trouvée (table lookup) pour récupérer les colonnes manquantes, ce qui coûte
davantage que de lire la table entière séquentiellement. À l'inverse, `disponible = FALSE` ne
correspond à aucune ligne : l'index permet de répondre "aucune ligne" quasi instantanément, sans
toucher la table. Le planificateur choisit le plan le moins coûteux au vu des statistiques
collectées par `ANALYZE`, pas seulement en fonction de l'existence d'un index.
