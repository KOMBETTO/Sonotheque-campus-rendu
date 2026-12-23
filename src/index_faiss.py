import json
from pathlib import Path
import sys
import faiss
import numpy as np

sys.path.append(str(Path(__file__).resolve().parent))
from db import BASE_DIR, get_connection
from features import extract_spectral_32d

DATA_DIR = BASE_DIR / "data"
INDEX_PATH = DATA_DIR / "index.faiss"
ID_MAP_PATH = DATA_DIR / "id_map.json"
VECTORS_PATH = DATA_DIR / "vectors_32d.npy"


def build_index() -> int:
    with get_connection() as conn:
        rows = conn.execute("SELECT id, chemin_relatif FROM media ORDER BY id ASC").fetchall()

    vecs = []
    id_map = []
    for row in rows:
        media_id = int(row["id"])
        p = BASE_DIR / row["chemin_relatif"]
        vec, _, _, _ = extract_spectral_32d(p)
        vecs.append(vec)
        id_map.append(media_id)

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if not vecs:
        np.save(VECTORS_PATH, np.zeros((0, 32), dtype=np.float32))
        ID_MAP_PATH.write_text("[]", encoding="utf-8")
        index = faiss.IndexFlatL2(32)
        faiss.write_index(index, str(INDEX_PATH))
        return 0

    mat = np.vstack(vecs).astype(np.float32)
    np.save(VECTORS_PATH, mat)
    ID_MAP_PATH.write_text(json.dumps(id_map, indent=2), encoding="utf-8")

    index = faiss.IndexFlatL2(32)
    index.add(mat)
    faiss.write_index(index, str(INDEX_PATH))
    return len(id_map)


if __name__ == "__main__":
    n = build_index()
    print(f"Index reconstruit : {n} vecteurs.")
