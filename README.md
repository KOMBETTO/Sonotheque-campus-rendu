# Sonothèque des ambiances du campus (SQLite + FAISS)

Moteur hybride combinant :
- **SQLite** (sans BLOB, clés étrangères actives, index B-tree) pour les métadonnées audio (`duree_sec`, `sample_rate`, `channels`, `sha256`)
- **Disque local** (`audio/` et `audio/queries/`) pour les fichiers WAV
- **FAISS (`IndexFlatL2`)** pour la recherche acoustique sur descripteur spectral 32D (2 s, STFT 1024/512, 0–8 kHz, normalisé L2)

## Reproduction (depuis une base vide)
1. `python -m venv .venv`
2. `.\.venv\Scripts\Activate.ps1`
3. `python -m pip install -r requirements.txt`
4. `python -c "import sys; sys.path.append('src'); import db; db.init_db(reset=True)"`
5. `python src\build_audio_corpus.py`
6. `python src\build_manifests.py`
7. `python src\ingest.py` (puis une 2e fois pour vérifier `doublons: 60`)
8. `python src\index_faiss.py`
9. `python src\run_preuves.py`

## Résultats vérifiés
- Effectifs : 15 par catégorie (`circulation`, `oiseaux`, `pluie`, `portes`)
- Idempotence : 60 admis → 60 doublons, 0 refusé
- `EXPLAIN QUERY PLAN` : `SEARCH media USING INDEX idx_media_categorie (categorie_id=?)`
- FAISS vs NumPy (Q03) : `True`
- Précision@5 moyenne : `0.85`
- Clé étrangère invalide : rejetée (`True`)
