from pathlib import Path
import numpy as np
import soundfile as sf

BASE_DIR = Path(__file__).resolve().parent.parent
AUDIO_DIR = BASE_DIR / "audio"
QUERIES_DIR = AUDIO_DIR / "queries"
SR = 16000
CATS = ["oiseaux", "pluie", "circulation", "portes"]


def synth_clip(cat: str, seed: int, dur_sec: float = 2.5) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = int(SR * dur_sec)
    t = np.arange(n, dtype=np.float32) / SR
    if cat == "oiseaux":
        sig = np.zeros(n, dtype=np.float32)
        for _ in range(6):
            f0 = rng.uniform(2200, 5600)
            t0 = rng.uniform(0.1, dur_sec - 0.3)
            env = np.exp(-((t - t0) ** 2) / 0.004)
            sig += 0.35 * env * np.sin(2 * np.pi * (f0 + 600 * np.sin(20 * t)) * t)
        sig += 0.02 * rng.standard_normal(n).astype(np.float32)
    elif cat == "pluie":
        noise = rng.standard_normal(n).astype(np.float32)
        kernel = np.ones(5, dtype=np.float32) / 5.0
        sig = 0.25 * np.convolve(noise, kernel, mode="same")
    elif cat == "circulation":
        sig = (
            0.25 * np.sin(2 * np.pi * rng.uniform(90, 180) * t)
            + 0.15 * np.sin(2 * np.pi * rng.uniform(240, 420) * t)
            + 0.08 * rng.standard_normal(n).astype(np.float32)
        )
    else:  # portes
        sig = np.zeros(n, dtype=np.float32)
        for pos in [0.4, 1.3]:
            idx = int(pos * SR)
            burst = rng.standard_normal(int(0.08 * SR)).astype(np.float32) * np.exp(-np.linspace(0, 6, int(0.08 * SR)))
            sig[idx : idx + len(burst)] += 0.7 * burst
    peak = max(float(np.max(np.abs(sig))), 1e-6)
    return (0.8 * sig / peak).astype(np.float32)


def main() -> None:
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    QUERIES_DIR.mkdir(parents=True, exist_ok=True)
    seed = 100
    for cat in CATS:
        for i in range(1, 16):
            seed += 1
            dur = 1.6 if (cat == "portes" and i % 5 == 0) else 2.5
            sf.write(str(AUDIO_DIR / f"{cat}_{i:02d}.wav"), synth_clip(cat, seed, dur), SR)
    q_idx = 1
    for cat in CATS:
        for j in range(1, 3):
            seed += 1000
            sf.write(str(QUERIES_DIR / f"q_{q_idx:02d}_{cat}.wav"), synth_clip(cat, seed, 2.0), SR)
            q_idx += 1
    print("Corpus audio synthétique généré (60 clips + 8 requêtes).")


if __name__ == "__main__":
    main()
