-- 1. Items disponibles à moins de 10 €/jour, triés par tarif croissant.
SELECT titre, tarif_jour
FROM items
WHERE disponible = TRUE AND tarif_jour < 10
ORDER BY tarif_jour ASC;
-- Resultat :
--      titre     | tarif_jour
-- ---------------+------------
--  Perceuse      |       5.00
--  Vélo de ville |       8.50


-- 2. Items dont le titre contient "velo", insensible à la casse.
SELECT titre
FROM items
WHERE titre ILIKE '%velo%';
-- Resultat : 0 rows.
-- Piege : ILIKE est insensible a la casse mais PAS aux accents. "Vélo de ville" contient
-- "é", pas "e", donc le motif "%velo%" ne matche rien. Pour une recherche tolerante aux
-- accents il faudrait l'extension unaccent (non installee ici) :
--   SELECT titre FROM items WHERE unaccent(titre) ILIKE unaccent('%velo%');
-- En cherchant avec l'accent correct, ca fonctionne :
SELECT titre FROM items WHERE titre ILIKE '%vélo%';
-- Resultat : "Vélo de ville" (1 row).


-- 3. Chaque item avec le nom de son propriétaire (jointure).
SELECT items.titre, users.display_name AS proprietaire
FROM items
JOIN users ON items.owner_id = users.id
ORDER BY items.id;
-- Resultat :
--      titre      | proprietaire
-- ----------------+--------------
--  Vélo de ville  | Alice
--  Perceuse       | Alice
--  Tente 2 places | Bob
--  Appareil photo | Bob


-- 4. Nombre de réservations par item, y compris les items jamais réservés.
SELECT items.titre, count(reservations.id) AS nb_reservations
FROM items
LEFT JOIN reservations ON reservations.item_id = items.id
GROUP BY items.id, items.titre
ORDER BY items.id;
-- Resultat :
--      titre      | nb_reservations
-- ----------------+-----------------
--  Vélo de ville  |               1
--  Perceuse       |               0   <- jamais reservee, apparait bien grace au LEFT JOIN
--  Tente 2 places |               1
--  Appareil photo |               1
-- Un JOIN classique aurait fait disparaitre la Perceuse du resultat.


-- 5. Pour chaque utilisateur ayant publié au moins un item : nom, nombre d'items, tarif moyen.
SELECT users.display_name, count(items.id) AS nb_items, avg(items.tarif_jour) AS tarif_moyen
FROM users
JOIN items ON items.owner_id = users.id
GROUP BY users.id, users.display_name
ORDER BY users.id;
-- Resultat :
--  display_name | nb_items |     tarif_moyen
-- --------------+----------+---------------------
--  Alice        |        2 |  6.7500000000000000
--  Bob          |        2 | 16.0000000000000000
-- Chloe n'apparait pas : elle n'a publie aucun item (JOIN, pas LEFT JOIN).


-- 6. Réservations actives dont date_debut > 2026-09-01, avec titre et nom de l'emprunteur.
SELECT items.titre, users.display_name AS emprunteur, reservations.date_debut
FROM reservations
JOIN items ON items.id = reservations.item_id
JOIN users ON users.id = reservations.borrower_id
WHERE reservations.statut = 'active' AND reservations.date_debut > '2026-09-01';
-- Resultat :
--      titre      | emprunteur | date_debut
-- ----------------+------------+------------
--  Tente 2 places | Alice      | 2026-09-10
--  Appareil photo | Chloé      | 2026-09-15


-- 7. Les 2 items les plus chers, en sautant le premier (pagination).
SELECT titre, tarif_jour
FROM items
ORDER BY tarif_jour DESC
LIMIT 2 OFFSET 1;
-- Resultat :
--      titre      | tarif_jour
-- ----------------+------------
--  Tente 2 places |      12.00
--  Vélo de ville  |       8.50
-- (l'Appareil photo, le plus cher a 20.00, est saute par l'OFFSET 1)


-- 8. Chiffre d'affaires potentiel de chaque réservation active (tarif_jour * nombre de jours).
SELECT items.titre, items.tarif_jour * (reservations.date_fin - reservations.date_debut) AS ca_potentiel
FROM reservations
JOIN items ON items.id = reservations.item_id
WHERE reservations.statut = 'active';
-- Resultat :
--      titre      | ca_potentiel
-- ----------------+--------------
--  Tente 2 places |        24.00
--  Appareil photo |       100.00
