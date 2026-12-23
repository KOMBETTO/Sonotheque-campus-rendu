import csv
import hashlib
import json
from pathlib import Path
import sqlite3
import sys

sys.path.append(str(Path(__file__).resolve().parent))
from db import BASE_DIR, get_connection
from features import extract_spectral_32d


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def get_or_create(conn: sqlite3.Connection, table: str, nom: str) -> int:
    conn.execute(f"INSERT OR IGNORE INTO {table}(nom) VALUES (?)", (nom,))
    row = conn.execute(f"SELECT id FROM {table} WHERE nom = ?", (nom,)).fetchone()
    return int(row["id"])


def ingest_manifest(manifest_path: Path) -> dict:
    bilan = {"admis": 0, "doublons": 0, "refuses": 0, "erreurs": []}
    if not manifest_path.exists():
        bilan["refuses"] += 1
        bilan["erreurs"].append(f"Manifeste absent : {manifest_path}")
        return bilan

    with get_connection() as conn, manifest_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        for idx, row in enumerate(reader, start=2):
            code = (row.get("code_stable") or "").strip()
            rel = (row.get("chemin_relatif") or "").strip()
            titre = (row.get("titre") or code).strip()
            date_rec = (row.get("date_enregistrement") or "2024-01-01").strip()
            licence = (row.get("licence") or "CC BY 4.0").strip()
            cat_nom = (row.get("categorie") or "").strip()
            aut_nom = (row.get("auteur") or "").strip()
            tags_raw = (row.get("tags") or "").strip()

            full_path = BASE_DIR / rel
            if not rel or not full_path.exists():
                bilan["refuses"] += 1
                bilan["erreurs"].append(f"Ligne {idx} ({code}) : fichier manquant {rel}")
                continue

            try:
                digest = sha256_file(full_path)
                taille = full_path.stat().st_size
                _, duree, sr, channels = extract_spectral_32d(full_path)
            except Exception as exc:
                bilan["refuses"] += 1
                bilan["erreurs"].append(f"Ligne {idx} ({code}) : audio invalide ({exc})")
                continue

            dup = conn.execute(
                "SELECT id FROM media WHERE code_stable = ? OR sha256 = ?",
                (code, digest),
            ).fetchone()
            if dup:
                bilan["doublons"] += 1
                continue

            try:
                cat_id = get_or_create(conn, "categorie", cat_nom)
                aut_id = get_or_create(conn, "auteur", aut_nom)
                cur = conn.execute(
                    """
                    INSERT INTO media(
                        code_stable, titre, chemin_relatif, date_enregistrement, licence,
                        sha256, taille_octets, duree_sec, sample_rate, channels,
                        categorie_id, auteur_id
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (code, titre, rel, date_rec, licence, digest, taille, duree, sr, channels, cat_id, aut_id),
                )
                media_id = int(cur.lastrowid)
                for tag_nom in [t.strip() for t in tags_raw.split("|") if t.strip()]:
                    tag_id = get_or_create(conn, "tag", tag_nom)
                    conn.execute(
                        "INSERT OR IGNORE INTO media_tag(media_id, tag_id) VALUES (?, ?)",
                        (media_id, tag_id),
                    )
                conn.commit()
                bilan["admis"] += 1
            except sqlite3.IntegrityError as exc:
                conn.rollback()
                bilan["refuses"] += 1
                bilan["erreurs"].append(f"Ligne {idx} ({code}) : IntegrityError ({exc})")

    return bilan


if __name__ == "__main__":
    manifest = Path(sys.argv[1]) if len(sys.argv) > 1 else BASE_DIR / "manifests" / "media_manifest.csv"
    print(json.dumps(ingest_manifest(manifest), indent=2, ensure_ascii=False))
