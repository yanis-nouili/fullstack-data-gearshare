-- Prerequis : un avis valide existe sur la reservation 1 (terminee).
INSERT INTO avis (reservation_id, note, commentaire) VALUES (1, 5, 'Tres bon velo');

-- 1. Note hors bornes (doit violer avis_note_range, CHECK note BETWEEN 1 AND 5).
INSERT INTO avis (reservation_id, note) VALUES (2, 6);
-- ERROR: new row for relation "avis" violates check constraint "avis_note_range"

-- 2. Deuxieme avis sur la meme reservation (doit violer avis_reservation_id_unique).
INSERT INTO avis (reservation_id, note) VALUES (1, 3);
-- ERROR: duplicate key value violates unique constraint "avis_reservation_id_unique"

-- 3. Deux tags de meme libelle (doit violer tags_libelle_unique).
INSERT INTO tags (libelle) VALUES ('velo');
INSERT INTO tags (libelle) VALUES ('velo');
-- ERROR: duplicate key value violates unique constraint "tags_libelle_unique"

-- 4. Avis sur une reservation inexistante (doit violer avis_reservation_id_fkey).
INSERT INTO avis (reservation_id, note) VALUES (999, 4);
-- ERROR: insert or update on table "avis" violates foreign key constraint "avis_reservation_id_fkey"

-- 5. (bonus) Tag avec une majuscule (doit violer tags_libelle_minuscule).
INSERT INTO tags (libelle) VALUES ('Sport');
-- ERROR: new row for relation "tags" violates check constraint "tags_libelle_minuscule"

-- 6. (bonus) Deux reservations actives qui se chevauchent sur le meme item
--    (doit violer reservations_no_overlap_actives, contrainte EXCLUDE).
-- La reservation 2 existante : item 3, du 2026-09-10 au 2026-09-12, statut active.
INSERT INTO reservations (item_id, borrower_id, date_debut, date_fin, statut)
VALUES (3, 3, '2026-09-11', '2026-09-13', 'active');
-- ERROR: conflicting key value violates exclusion constraint "reservations_no_overlap_actives"
