import csv
import json
from pathlib import Path
import sys
import faiss
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from db import BASE_DIR, get_connection
from features import extract_spectral_32d
from search import ID_MAP_PATH, INDEX_PATH, VECTORS_PATH


def verifier_faiss_vs_numpy(query_rel_path: str, k: int = 5) -> dict:
    index = faiss.read_index(str(INDEX_PATH))
    id_map = json.loads(ID_MAP_PATH.read_text(encoding="utf-8"))
    vecs = np.load(VECTORS_PATH)
    q_vec, _, _, _ = extract_spectral_32d(BASE_DIR / query_rel_path)

    _, f_idx = index.search(q_vec.reshape(1, -1), k)
    faiss_ids = [id_map[i] for i in f_idx[0] if i >= 0]

    dists = np.sum((vecs - q_vec) ** 2, axis=1)
    np_idx = np.argsort(dists)[:k]
    numpy_ids = [id_map[int(i)] for i in np_idx]

    return {
        "faiss_ids": faiss_ids,
        "numpy_ids": numpy_ids,
        "exact_match_ids": faiss_ids == numpy_ids,
    }


def precision_at_5_queries() -> dict:
    q_manifest = BASE_DIR / "manifests" / "queries_manifest.csv"
    index = faiss.read_index(str(INDEX_PATH))
    id_map = json.loads(ID_MAP_PATH.read_text(encoding="utf-8"))

    details = []
    with get_connection() as conn, q_manifest.open("r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            q_id = row["id_requete"]
            expected = row["categorie_attendue"]
            q_vec, _, _, _ = extract_spectral_32d(BASE_DIR / row["chemin_relatif"])
            _, idx = index.search(q_vec.reshape(1, -1), 5)

            matches = 0
            for pos in idx[0]:
                if pos < 0:
                    continue
                mid = id_map[pos]
                r = conn.execute(
                    "SELECT c.nom FROM media m JOIN categorie c ON c.id = m.categorie_id WHERE m.id = ?",
                    (mid,),
                ).fetchone()
                if r and r["nom"] == expected:
                    matches += 1
            p5 = matches / 5.0
            details.append({"requete": q_id, "categorie_attendue": expected, "precision_at_5": p5})

    moyenne = sum(d["precision_at_5"] for d in details) / max(len(details), 1)
    return {"details": details, "moyenne": moyenne}
