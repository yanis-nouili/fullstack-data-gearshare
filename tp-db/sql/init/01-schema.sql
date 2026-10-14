CREATE TABLE users (
    id            SERIAL PRIMARY KEY,
    email         VARCHAR(255) NOT NULL,
    password_hash TEXT NOT NULL,
    display_name  VARCHAR(80) NOT NULL,
    created_at    TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT users_email_unique UNIQUE (email)
);

CREATE TABLE items (
    id          SERIAL PRIMARY KEY,
    owner_id    INTEGER NOT NULL,
    titre       VARCHAR(120) NOT NULL,
    description TEXT,
    tarif_jour  NUMERIC NOT NULL,
    disponible  BOOLEAN NOT NULL DEFAULT TRUE,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now(),
    CONSTRAINT items_owner_id_fkey FOREIGN KEY (owner_id)
        REFERENCES users (id) ON DELETE CASCADE,
    CONSTRAINT items_tarif_jour_positive CHECK (tarif_jour > 0)
);

CREATE TABLE reservations (
    id          SERIAL PRIMARY KEY,
    item_id     INTEGER NOT NULL,
    borrower_id INTEGER NOT NULL,
    date_debut  DATE NOT NULL,
    date_fin    DATE NOT NULL,
    statut      VARCHAR(20) NOT NULL DEFAULT 'active',
    CONSTRAINT reservations_item_id_fkey FOREIGN KEY (item_id)
        REFERENCES items (id) ON DELETE CASCADE,
    CONSTRAINT reservations_borrower_id_fkey FOREIGN KEY (borrower_id)
        REFERENCES users (id),
    CONSTRAINT reservations_statut_valide CHECK (statut IN ('active', 'annulee', 'terminee')),
    CONSTRAINT reservations_date_fin_apres_date_debut CHECK (date_fin > date_debut)
);

CREATE INDEX items_owner_id_idx ON items (owner_id);
CREATE INDEX reservations_item_id_idx ON reservations (item_id);
CREATE INDEX reservations_borrower_id_idx ON reservations (borrower_id);
