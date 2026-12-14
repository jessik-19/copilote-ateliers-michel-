-- Schéma de départ, à discuter lundi (rôle B). Données fictives.

CREATE TABLE client (
    id          SERIAL PRIMARY KEY,
    nom         TEXT NOT NULL,
    ville       TEXT
);

CREATE TABLE devis (
    id          SERIAL PRIMARY KEY,
    numero      TEXT UNIQUE NOT NULL,      -- ex. D2026-001
    client_id   INT REFERENCES client(id),
    date_devis  DATE,
    objet       TEXT,
    montant_ht  NUMERIC(10,2),
    taux_tva    NUMERIC(4,1),              -- 5.5 / 10 / 20
    statut      TEXT CHECK (statut IN ('brouillon','envoyé','signé','refusé')),
    date_relance DATE,
    remarque    TEXT
);

CREATE TABLE ecriture_compta (
    id          SERIAL PRIMARY KEY,
    journal     TEXT,
    date_ecriture DATE,
    compte      TEXT,
    libelle_compte TEXT,
    piece       TEXT,
    libelle     TEXT,
    debit       NUMERIC(10,2),
    credit      NUMERIC(10,2)
);
