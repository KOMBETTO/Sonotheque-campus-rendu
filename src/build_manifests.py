import csv
from pathlib import Path
import soundfile as sf

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = BASE_DIR / "audio"
QUERIES_DIR = AUDIO_DIR / "queries"
MANIFESTS_DIR = BASE_DIR / "manifests"

CATS = ["oiseaux", "pluie", "circulation", "portes"]
AUTEURS = ["Service Environnement", "Atelier Acoustique", "Campus Radio", "Archives Sonores"]
TAGS_PAR_CAT = {
    "oiseaux": "faune|matin|campus",
    "pluie": "meteo|exterieur|ambiance",
    "circulation": "voirie|urbain|bruit",
    "portes": "batiment|acces|impact",
}


def valid_audio(path: Path) -> bool:
    try:
        info = sf.info(str(path))
        return info.frames > 0 and info.samplerate > 0 and info.channels >= 1
    except Exception:
        return False


def main() -> None:
    media_rows = []
    q_rows = []
    errors = []
    code_idx = 1

    for cat in CATS:
        for i in range(1, 16):
            matches = [p for p in AUDIO_DIR.glob(f"{cat}_{i:02d}.*") if p.is_file()]
            if not matches or not valid_audio(matches[0]):
                errors.append(f"Manquant/illisible : audio/{cat}_{i:02d}.*")
                code_idx += 1
                continue
            p = matches[0]
            y = 2019 + ((code_idx - 1) % 8)
            m = ((code_idx - 1) % 12) + 1
            d = ((code_idx - 1) % 27) + 1
            media_rows.append({
                "code_stable": f"SND-{code_idx:03d}",
                "titre": f"{cat.capitalize()} #{i:02d}",
                "chemin_relatif": p.relative_to(BASE_DIR).as_posix(),
                "date_enregistrement": f"{y}-{m:02d}-{d:02d}",
                "licence": "CC BY 4.0",
                "categorie": cat,
                "auteur": AUTEURS[(code_idx - 1) % len(AUTEURS)],
                "tags": TAGS_PAR_CAT[cat],
            })
            code_idx += 1

    q_idx = 1
    for cat in CATS:
        for j in range(1, 3):
            matches = [p for p in QUERIES_DIR.glob(f"q_{q_idx:02d}_{cat}.*") if p.is_file()]
            if not matches or not valid_audio(matches[0]):
                errors.append(f"Requête manquante : audio/queries/q_{q_idx:02d}_{cat}.*")
                q_idx += 1
                continue
            p = matches[0]
            q_rows.append({
                "id_requete": f"Q{q_idx:02d}",
                "chemin_relatif": p.relative_to(BASE_DIR).as_posix(),
                "categorie_attendue": cat,
                "description": f"Requête {cat} #{j}",
            })
            q_idx += 1

    if errors:
        print("ERREURS :", errors)
        return

    MANIFESTS_DIR.mkdir(parents=True, exist_ok=True)
    with (MANIFESTS_DIR / "media_manifest.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(media_rows[0].keys()))
        w.writeheader()
        w.writerows(media_rows)

    with (MANIFESTS_DIR / "queries_manifest.csv").open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(q_rows[0].keys()))
        w.writeheader()
        w.writerows(q_rows)

    print(f"OK : {len(media_rows)} sons et {len(q_rows)} requêtes dans manifests/.")


if __name__ == "__main__":
    main()
