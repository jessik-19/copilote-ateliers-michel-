-- Schéma de la base des Ateliers Michel (données fictives)

DROP TABLE IF EXISTS ligne_devis, devis, pose, client, produit, accord_fournisseur, ecriture_compta CASCADE;

CREATE TABLE client (
    id      SERIAL PRIMARY KEY,
    nom     TEXT NOT NULL UNIQUE
);

CREATE TABLE produit (
    ref                 TEXT PRIMARY KEY,          -- ex. KL-FEN-ALU-01
    categorie           TEXT NOT NULL,
    fournisseur         TEXT NOT NULL,
    designation         TEXT NOT NULL,
    prix_vente_ht       NUMERIC(10,2) NOT NULL,
    temps_pose_h        NUMERIC(4,1) NOT NULL,
    taux_horaire_ht     NUMERIC(10,2) NOT NULL,
    uw                  NUMERIC(4,2)
);

CREATE TABLE accord_fournisseur (
    fournisseur     TEXT PRIMARY KEY,
    actif           BOOLEAN NOT NULL,
    remise_pct      NUMERIC(4,1) NOT NULL DEFAULT 0,
    date_fin        DATE
);

CREATE TABLE devis (
    id              SERIAL PRIMARY KEY,
    numero          TEXT NOT NULL UNIQUE,          -- normalisé : D2026-001
    client_id       INT NOT NULL REFERENCES client(id),
    date_devis      DATE,
    ville           TEXT,                          -- ville du chantier
    montant_ht      NUMERIC(10,2),
    taux_tva        NUMERIC(3,1) CHECK (taux_tva IN (5.5, 10, 20)),   -- NULL = à vérifier
    statut          TEXT NOT NULL CHECK (statut IN ('signé','en attente','perdu','à refaire','inconnu')),
    nb_relances     INT NOT NULL DEFAULT 0,
    remarque        TEXT
);

CREATE TABLE ligne_devis (
    id              SERIAL PRIMARY KEY,
    devis_id        INT NOT NULL REFERENCES devis(id) ON DELETE CASCADE,
    ouvrage         TEXT NOT NULL,                 -- ex. « Fenêtre alu 1 vantail »
    produit_ref     TEXT REFERENCES produit(ref),  -- rempli quand on sait rapprocher
    quantite        INT NOT NULL DEFAULT 1
);

CREATE TABLE pose (
    id              SERIAL PRIMARY KEY,
    semaine         TEXT,
    jour            TEXT,
    equipe          TEXT,
    client_id       INT REFERENCES client(id),
    adresse         TEXT,
    ouvrage         TEXT,
    heures_prevues  NUMERIC(4,1),
    heures_reelles  NUMERIC(4,1),
    note            TEXT
);

CREATE TABLE ecriture_compta (
    id              SERIAL PRIMARY KEY,
    journal         TEXT NOT NULL,                 -- VE ventes, AC achats, BQ banque
    date_ecriture   DATE NOT NULL,
    compte          TEXT NOT NULL,
    libelle_compte  TEXT,
    piece           TEXT,
    libelle         TEXT,
    debit           NUMERIC(10,2) DEFAULT 0,
    credit          NUMERIC(10,2) DEFAULT 0
);

CREATE INDEX idx_devis_statut ON devis(statut);
CREATE INDEX idx_devis_date ON devis(date_devis);
