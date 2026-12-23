import json
from pathlib import Path
import sqlite3
import sys

sys.path.append(str(Path(__file__).resolve().parent))
from db import BASE_DIR, get_connection
from ingest import ingest_manifest
from eval import precision_at_5_queries, verifier_faiss_vs_numpy
from search import (
    explain_query_plan,
    r1_par_categorie,
    r2_dates_et_duree,
    r3_effectifs_categories,
    r4_deux_tags,
    r5_similaires_faiss,
    r6_hybride_sql_puis_l2,
)

PREUVES = BASE_DIR / "preuves"
PREUVES.mkdir(parents=True, exist_ok=True)

r1 = r1_par_categorie("pluie")
r2 = r2_dates_et_duree("2019-01-01", "2026-12-31", 1.8)
r3 = r3_effectifs_categories()
r4 = r4_deux_tags("meteo", "ambiance")
r5 = r5_similaires_faiss("audio/queries/q_03_pluie.wav", k=5)
r6_ok = r6_hybride_sql_puis_l2("audio/queries/q_03_pluie.wav", "pluie", "2020-01-01", "2026-12-31", k=5)
r6_empty = r6_hybride_sql_puis_l2("audio/queries/q_03_pluie.wav", "pluie", "1900-01-01", "1901-01-01", k=5)
plan = explain_query_plan()

# 4 tests d'erreur : fichier manquant, doublon, FK invalide, requête vide
tmp_err = PREUVES / "_tmp_missing.csv"
tmp_err.write_text(
    "code_stable,titre,chemin_relatif,date_enregistrement,licence,categorie,auteur,tags\n"
    "SND-ERR,Absent,audio/absent.wav,2024-01-01,CC0,pluie,Test,meteo\n",
    encoding="utf-8",
)
res_missing = ingest_manifest(tmp_err)
tmp_err.unlink(missing_ok=True)

res_dup = ingest_manifest(BASE_DIR / "manifests" / "media_manifest.csv")

fk_error = False
try:
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO media(
                code_stable, titre, chemin_relatif, date_enregistrement, licence,
                sha256, taille_octets, duree_sec, sample_rate, channels,
                categorie_id, auteur_id
            ) VALUES ('SND-FK', 'FK Test', 'audio/pluie_01.wav', '2024-01-01', 'CC0',
                      'deadbeef'*8, 100, 2.0, 16000, 1, 99999, 1)
            """
        )
except sqlite3.IntegrityError:
    fk_error = True

verif_q3 = verifier_faiss_vs_numpy("audio/queries/q_03_pluie.wav", k=5)
p5 = precision_at_5_queries()

(PREUVES / "requetes_sql_r1_r4.json").write_text(
    json.dumps({"r1": r1[:5], "r2": r2[:5], "r3": r3, "r4": r4[:5]}, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
(PREUVES / "requetes_faiss_r5_r6.json").write_text(
    json.dumps({"r5": r5, "r6_ok": r6_ok, "r6_empty": r6_empty}, indent=2, ensure_ascii=False),
    encoding="utf-8",
)
(PREUVES / "explain_query_plan.json").write_text(json.dumps(plan, indent=2, ensure_ascii=False), encoding="utf-8")
(PREUVES / "evaluation_p5.json").write_text(
    json.dumps({
        "verif_faiss_vs_numpy_q3": verif_q3,
        "precision_at_5": p5,
        "tests_erreurs": {
            "fichier_manquant_refuses": res_missing["refuses"],
            "doublon_count": res_dup["doublons"],
            "fk_invalide_rejete": fk_error,
            "requete_sans_resultat_len": len(r6_empty),
        },
    }, indent=2, ensure_ascii=False),
    encoding="utf-8",
)

print("R3 :", r3)
print("EXPLAIN :", plan)
print("FAISS vs NumPy (Q03) :", verif_q3["exact_match_ids"])
print(f"Précision@5 moyenne : {p5['moyenne']:.2f}")
print("FK invalide rejeté :", fk_error)
