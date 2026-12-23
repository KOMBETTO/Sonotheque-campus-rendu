PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS categorie (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS auteur (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS tag (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nom TEXT NOT NULL UNIQUE
);

CREATE TABLE IF NOT EXISTS media (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code_stable TEXT NOT NULL UNIQUE,
    titre TEXT NOT NULL,
    chemin_relatif TEXT NOT NULL,
    date_enregistrement TEXT NOT NULL,
    licence TEXT NOT NULL,
    sha256 TEXT NOT NULL UNIQUE,
    taille_octets INTEGER NOT NULL CHECK (taille_octets > 0),
    duree_sec REAL NOT NULL CHECK (duree_sec > 0),
    sample_rate INTEGER NOT NULL CHECK (sample_rate > 0),
    channels INTEGER NOT NULL CHECK (channels >= 1),
    categorie_id INTEGER NOT NULL REFERENCES categorie(id),
    auteur_id INTEGER NOT NULL REFERENCES auteur(id)
);

CREATE TABLE IF NOT EXISTS media_tag (
    media_id INTEGER NOT NULL REFERENCES media(id) ON DELETE CASCADE,
    tag_id INTEGER NOT NULL REFERENCES tag(id) ON DELETE CASCADE,
    PRIMARY KEY (media_id, tag_id)
);

CREATE INDEX IF NOT EXISTS idx_media_categorie ON media(categorie_id);
CREATE INDEX IF NOT EXISTS idx_media_date ON media(date_enregistrement);
CREATE INDEX IF NOT EXISTS idx_media_duree ON media(duree_sec);
