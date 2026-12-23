from pathlib import Path
import numpy as np
import soundfile as sf

TARGET_SR = 16000
N_FFT = 1024
HOP_LENGTH = 512
N_BANDS = 32
MAX_FREQ_HZ = 8000.0


def extract_spectral_32d(audio_path: Path, target_sr: int = TARGET_SR) -> tuple[np.ndarray, float, int, int]:
    data, sr = sf.read(str(audio_path), dtype="float32", always_2d=True)
    n_samples, channels = data.shape
    duree_sec = max(n_samples / float(sr), 1e-6)

    mono = data.mean(axis=1)
    max_len = target_sr * 2
    if len(mono) < max_len:
        mono = np.pad(mono, (0, max_len - len(mono)), mode="constant")
    else:
        mono = mono[:max_len]

    window = np.hanning(N_FFT).astype(np.float32)
    frames = []
    for start in range(0, max(1, len(mono) - N_FFT + 1), HOP_LENGTH):
        seg = mono[start : start + N_FFT]
        if len(seg) < N_FFT:
            seg = np.pad(seg, (0, N_FFT - len(seg)), mode="constant")
        spec = np.abs(np.fft.rfft(seg * window))
        frames.append(spec)

    mag_mean = np.mean(np.stack(frames, axis=0), axis=0)
    freqs = np.fft.rfftfreq(N_FFT, d=1.0 / target_sr)

    edges = np.linspace(0.0, MAX_FREQ_HZ, N_BANDS + 1)
    vec = np.zeros(N_BANDS, dtype=np.float32)
    for i in range(N_BANDS):
        mask = (freqs >= edges[i]) & (freqs < edges[i + 1])
        if np.any(mask):
            vec[i] = float(np.mean(mag_mean[mask]))

    norm = float(np.linalg.norm(vec))
    if norm > 0.0:
        vec = vec / norm

    return vec.astype(np.float32), float(duree_sec), int(sr), int(channels)
