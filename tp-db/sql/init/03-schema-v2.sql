CREATE EXTENSION IF NOT EXISTS btree_gist;

CREATE TABLE avis (
    id             SERIAL PRIMARY KEY,
    reservation_id INTEGER NOT NULL,
    note           INTEGER NOT NULL,
    commentaire    TEXT,
    created_at     TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT avis_reservation_id_fkey FOREIGN KEY (reservation_id)
        REFERENCES reservations (id) ON DELETE CASCADE,
    CONSTRAINT avis_reservation_id_unique UNIQUE (reservation_id),
    CONSTRAINT avis_note_range CHECK (note BETWEEN 1 AND 5)
);

CREATE TABLE tags (
    id      SERIAL PRIMARY KEY,
    libelle VARCHAR(50) NOT NULL,
    CONSTRAINT tags_libelle_unique UNIQUE (libelle),
    CONSTRAINT tags_libelle_minuscule CHECK (libelle = lower(libelle))
);

CREATE TABLE item_tags (
    item_id INTEGER NOT NULL,
    tag_id  INTEGER NOT NULL,
    CONSTRAINT item_tags_pkey PRIMARY KEY (item_id, tag_id),
    CONSTRAINT item_tags_item_id_fkey FOREIGN KEY (item_id)
        REFERENCES items (id) ON DELETE CASCADE,
    CONSTRAINT item_tags_tag_id_fkey FOREIGN KEY (tag_id)
        REFERENCES tags (id) ON DELETE CASCADE
);

CREATE INDEX item_tags_tag_id_idx ON item_tags (tag_id);

-- Un même item ne peut pas avoir deux reservations actives dont les dates se chevauchent.
-- Necessite l'extension btree_gist pour combiner une egalite (item_id) et un chevauchement
-- de plage (daterange) dans un seul index GiST.
ALTER TABLE reservations
    ADD CONSTRAINT reservations_no_overlap_actives
    EXCLUDE USING gist (
        item_id WITH =,
        daterange(date_debut, date_fin, '[]') WITH &&
    ) WHERE (statut = 'active');
