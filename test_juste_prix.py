from pathlib import Path
import sys

from services.reference_audio_service import (
    load_audio,
    normalized_correlation,
)

import numpy as np


REFERENCES_DIR = Path("references_juste_prix")
EXTENSIONS = {".wav", ".mp3", ".m4a", ".flac"}


def main():
    if len(sys.argv) < 2:
        print(
            'Utilisation : python test_juste_prix.py '
            '"/chemin/vers/episode.mp4"'
        )
        return

    episode_path = Path(sys.argv[1])

    if not episode_path.is_file():
        print("Episode introuvable :", episode_path)
        return

    references = sorted(
        p for p in REFERENCES_DIR.rglob("*")
        if p.is_file()
        and p.suffix.lower() in EXTENSIONS
    )

    print("REFERENCES :", len(references))
    print("Chargement de l'épisode...")

    episode, sr = load_audio(
        episode_path,
        ffmpeg_path="ffmpeg",
    )

    results = []

    for index, ref_path in enumerate(
        references,
        start=1,
    ):
        print(
            f"[{index}/{len(references)}] "
            f"{ref_path.name}",
            flush=True,
        )

        try:
            reference, _ = load_audio(
                ref_path,
                ffmpeg_path="ffmpeg",
            )

            # Recherche sur une portion centrale
            # de 8 secondes de la référence.
            excerpt_length = min(
                len(reference),
                8 * sr,
            )

            offset = max(
                0,
                (len(reference) - excerpt_length) // 2,
            )

            excerpt = reference[
                offset:offset + excerpt_length
            ]

            scores = normalized_correlation(
                episode,
                excerpt,
            )

            if len(scores) == 0:
                continue

            best_index = int(
                np.argmax(scores)
            )

            best_score = float(
                scores[best_index]
            )

            start_sec = max(
                0,
                (best_index - offset) / sr,
            )

            results.append({
                "title": ref_path.stem,
                "start_sec": start_sec,
                "score": best_score,
            })

        except Exception as exc:
            print(
                "ERREUR :",
                ref_path.name,
                repr(exc),
            )

    results.sort(
        key=lambda item: item["score"],
        reverse=True,
    )

    print("\n===== MEILLEURES CORRESPONDANCES =====")

    for result in results[:30]:
        minutes = int(result["start_sec"] // 60)
        seconds = result["start_sec"] % 60

        print(
            f"{minutes:02}:{seconds:05.2f} | "
            f"{result['score']:.3f} | "
            f"{result['title']}"
        )


if __name__ == "__main__":
    main()