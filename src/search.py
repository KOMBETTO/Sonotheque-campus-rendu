import json
from pathlib import Path
import sys
import faiss
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from db import BASE_DIR, get_connection
from features import extract_spectral_32d

INDEX_PATH = BASE_DIR / "data" / "index.faiss"
ID_MAP_PATH = BASE_DIR / "data" / "id_map.json"
VECTORS_PATH = BASE_DIR / "data" / "vectors_32d.npy"


def r1_par_categorie(categorie: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.code_stable, m.titre, a.nom AS auteur, m.date_enregistrement, m.duree_sec, m.chemin_relatif
            FROM media m
            JOIN categorie c ON c.id = m.categorie_id
            JOIN auteur a ON a.id = m.auteur_id
            WHERE c.nom = ?
            ORDER BY m.date_enregistrement ASC, m.id ASC
            """,
            (categorie,),
        ).fetchall()
    return [dict(r) for r in rows]


def r2_dates_et_duree(date_min: str, date_max: str, duree_min: float) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.code_stable, m.titre, c.nom AS categorie, m.date_enregistrement, m.duree_sec
            FROM media m
            JOIN categorie c ON c.id = m.categorie_id
            WHERE m.date_enregistrement BETWEEN ? AND ?
              AND m.duree_sec >= ?
            ORDER BY m.date_enregistrement ASC
            """,
            (date_min, date_max, duree_min),
        ).fetchall()
    return [dict(r) for r in rows]


def r3_effectifs_categories() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT c.nom AS categorie, COUNT(m.id) AS total
            FROM categorie c
            LEFT JOIN media m ON m.categorie_id = c.id
            GROUP BY c.id, c.nom
            ORDER BY total DESC, c.nom ASC
            """
        ).fetchall()
    return [dict(r) for r in rows]


def r4_deux_tags(tag1: str, tag2: str) -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            """
            SELECT m.id, m.code_stable, m.titre, m.chemin_relatif
            FROM media m
            JOIN media_tag mt1 ON mt1.media_id = m.id
            JOIN tag t1 ON t1.id = mt1.tag_id
            JOIN media_tag mt2 ON mt2.media_id = m.id
            JOIN tag t2 ON t2.id = mt2.tag_id
            WHERE t1.nom = ? AND t2.nom = ?
            ORDER BY m.id ASC
            """,
            (tag1, tag2),
        ).fetchall()
    return [dict(r) for r in rows]


def r5_similaires_faiss(query_rel_path: str, k: int = 5) -> list[dict]:
    index = faiss.read_index(str(INDEX_PATH))
    id_map = json.loads(ID_MAP_PATH.read_text(encoding="utf-8"))
    q_vec, _, _, _ = extract_spectral_32d(BASE_DIR / query_rel_path)
    distances, indices = index.search(q_vec.reshape(1, -1), k)

    results = []
    with get_connection() as conn:
        for dist, pos in zip(distances[0], indices[0]):
            if pos < 0 or pos >= len(id_map):
                continue
            media_id = id_map[pos]
            row = conn.execute(
                """
                SELECT m.id, m.titre, c.nom AS categorie, m.chemin_relatif
                FROM media m
                JOIN categorie c ON c.id = m.categorie_id
                WHERE m.id = ?
                """,
                (media_id,),
            ).fetchone()
            if row:
                results.append({
                    "id": int(row["id"]),
                    "titre": row["titre"],
                    "categorie": row["categorie"],
                    "distance_l2": float(dist),
                    "chemin_relatif": row["chemin_relatif"],
                })
    return results


def r6_hybride_sql_puis_l2(
    query_rel_path: str,
    categorie: str,
    date_min: str,
    date_max: str,
    k: int = 5,
) -> list[dict]:
    with get_connection() as conn:
        cand_rows = conn.execute(
            """
            SELECT m.id, m.titre, c.nom AS categorie, m.date_enregistrement, m.chemin_relatif
            FROM media m
            JOIN categorie c ON c.id = m.categorie_id
            WHERE c.nom = ?
              AND m.date_enregistrement BETWEEN ? AND ?
            ORDER BY m.id ASC
            """,
            (categorie, date_min, date_max),
        ).fetchall()

    if not cand_rows:
        return []

    id_map = json.loads(ID_MAP_PATH.read_text(encoding="utf-8"))
    vecs = np.load(VECTORS_PATH)
    pos_by_id = {mid: idx for idx, mid in enumerate(id_map)}
    q_vec, _, _, _ = extract_spectral_32d(BASE_DIR / query_rel_path)

    scored = []
    for r in cand_rows:
        mid = int(r["id"])
        if mid not in pos_by_id:
            continue
        diff = vecs[pos_by_id[mid]] - q_vec
        dist = float(np.dot(diff, diff))
        scored.append({
            "id": mid,
            "titre": r["titre"],
            "categorie": r["categorie"],
            "date_enregistrement": r["date_enregistrement"],
            "distance_l2": dist,
            "chemin_relatif": r["chemin_relatif"],
        })

    scored.sort(key=lambda x: x["distance_l2"])
    return scored[:k]


def explain_query_plan() -> list[dict]:
    with get_connection() as conn:
        rows = conn.execute(
            "EXPLAIN QUERY PLAN SELECT id, titre FROM media WHERE categorie_id = ?",
            (1,),
        ).fetchall()
    return [dict(r) for r in rows]
