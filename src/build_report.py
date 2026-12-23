import json
from pathlib import Path
from docx import Document

BASE = Path(__file__).resolve().parent.parent
PREUVES = BASE / "preuves"
r1_r4 = json.loads((PREUVES / "requetes_sql_r1_r4.json").read_text(encoding="utf-8"))
r5_r6 = json.loads((PREUVES / "requetes_faiss_r5_r6.json").read_text(encoding="utf-8"))
plan = json.loads((PREUVES / "explain_query_plan.json").read_text(encoding="utf-8"))
ev = json.loads((PREUVES / "evaluation_p5.json").read_text(encoding="utf-8"))

doc = Document()
doc.add_heading("Rapport technique — Sonothèque des ambiances du campus", 0)
doc.add_paragraph("Auteur : Enock KOMBETTO | Master 2 Génie Logiciel et Intégration d'Applications (Université de Parakou)")

doc.add_heading("1. Analyse du besoin et cahier des charges", 1)
doc.add_paragraph("Utilisateurs : service universitaire et responsable de la sonothèque. Catégories : oiseaux, pluie, circulation, portes (60 clips + 8 requêtes). Exigences : pas de BLOB, clés étrangères actives, idempotence, descripteur 32D (2 s, STFT 1024/512, 0–8 kHz, L2).")

doc.add_heading("2. Modèle relationnel et indexation SQL", 1)
doc.add_paragraph("Tables : categorie, auteur, tag, media (duree_sec, sample_rate, channels, sha256, code_stable), media_tag. Plan : " + json.dumps(plan, ensure_ascii=False))

doc.add_heading("3. Ingestion, FAISS et requêtes R1–R6", 1)
doc.add_paragraph("R3 effectifs : " + json.dumps(r1_r4["r3"], ensure_ascii=False))
doc.add_paragraph("R5 (Q03 pluie) : " + json.dumps(r5_r6["r5"], ensure_ascii=False))
doc.add_paragraph("R6 filtré pluie (2020–2026) : " + json.dumps(r5_r6["r6_ok"], ensure_ascii=False))
doc.add_paragraph("R6 cas vide : " + str(len(r5_r6["r6_empty"])) + " résultat.")

doc.add_heading("4. Vérification et évaluation", 1)
doc.add_paragraph("Tests d'erreurs : " + json.dumps(ev["tests_erreurs"], ensure_ascii=False))
doc.add_paragraph("FAISS vs NumPy : " + json.dumps(ev["verif_faiss_vs_numpy_q3"], ensure_ascii=False))
doc.add_paragraph(f"Précision@5 moyenne : {ev['precision_at_5']['moyenne']:.2f}")
doc.add_paragraph("Détail Précision@5 : " + json.dumps(ev["precision_at_5"]["details"], ensure_ascii=False))
doc.add_paragraph("Note corpus : clips synthétiques de validation (à signaler explicitement si non remplacés par des enregistrements réels). Limites : bandes 0–8 kHz sans dynamique temporelle fine ; amélioration : embeddings audio profonds (PANNs/CLAP).")

out = BASE / "rapport_sonotheque.docx"
doc.save(out)
print("OK :", out)
