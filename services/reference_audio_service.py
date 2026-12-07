from pathlib import Path
import subprocess
import tempfile

import numpy as np
import soundfile as sf

from scipy.signal import fftconvolve


SAMPLE_RATE = 8000


def load_audio(path, ffmpeg_path="ffmpeg"):
    with tempfile.TemporaryDirectory() as tmp:
        output = Path(tmp) / "audio.wav"

        subprocess.run(
            [
                ffmpeg_path,
                "-hide_banner",
                "-loglevel", "error",
                "-y",
                "-i", str(path),
                "-vn",
                "-ac", "1",
                "-ar", str(SAMPLE_RATE),
                "-c:a", "pcm_s16le",
                str(output),
            ],
            check=True,
        )

        audio, sr = sf.read(
            output,
            dtype="float32",
        )

    if audio.ndim > 1:
        audio = audio.mean(axis=1)

    return audio, sr


def normalized_correlation(signal, reference):
    signal = np.asarray(signal, dtype=np.float32)
    reference = np.asarray(reference, dtype=np.float32)

    if len(reference) > len(signal):
        return np.array([])

    reference = reference - reference.mean()

    ref_norm = np.linalg.norm(reference)

    if ref_norm < 1e-8:
        return np.array([])

    numerator = fftconvolve(
        signal,
        reference[::-1],
        mode="valid",
    )

    window = np.ones(
        len(reference),
        dtype=np.float32,
    )

    sums = fftconvolve(
        signal,
        window,
        mode="valid",
    )

    sums_sq = fftconvolve(
        signal * signal,
        window,
        mode="valid",
    )

    variance = np.maximum(
        sums_sq - sums * sums / len(reference),
        0,
    )

    denominator = (
        np.sqrt(variance) * ref_norm
    )

    return numerator / np.maximum(
        denominator,
        1e-8,
    )


def find_reference_audio(
    episode_path,
    reference_path,
    ffmpeg_path="ffmpeg",
    threshold=0.72,
):
    episode, sr = load_audio(
        episode_path,
        ffmpeg_path,
    )

    reference, _ = load_audio(
        reference_path,
        ffmpeg_path,
    )

    # On cherche une portion de 8 secondes
    # de la musique de référence.
    max_samples = 8 * sr

    if len(reference) > max_samples:
        offset = (
            len(reference) - max_samples
        ) // 2

        excerpt = reference[
            offset:offset + max_samples
        ]
    else:
        offset = 0
        excerpt = reference

    scores = normalized_correlation(
        episode,
        excerpt,
    )

    if len(scores) == 0:
        return None

    best_index = int(np.argmax(scores))
    best_score = float(scores[best_index])

    if best_score < threshold:
        return None

    start_sec = max(
        0,
        (best_index - offset) / sr,
    )

    return {
        "start_sec": start_sec,
        "end_sec": start_sec + len(reference) / sr,
        "confidence": best_score,
        "timing_source": "AUDIO_REFERENCE",
    }