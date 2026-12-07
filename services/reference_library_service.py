from pathlib import Path
import re
import unicodedata
from difflib import SequenceMatcher


AUDIO_EXTENSIONS = {
    ".wav", ".mp3", ".m4a", ".flac"
}


def normalize_audio_title(value):
    value = str(value or "").strip()

    value = unicodedata.normalize(
        "NFKD", value
    )

    value = "".join(
        char for char in value
        if not unicodedata.combining(char)
    )

    value = re.sub(
        r"[^a-zA-Z0-9]+",
        " ",
        value.lower(),
    )

    return " ".join(value.split())


def list_reference_files(root):
    root = Path(root).resolve()

    if not root.is_dir():
        return []

    result = []

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue

        if path.suffix.lower() not in AUDIO_EXTENSIONS:
            continue

        relative = path.relative_to(root)

        result.append({
            "id": relative.as_posix(),
            "title": path.stem,
            "filename": path.name,
            "category": (
                relative.parent.as_posix()
                if relative.parent != Path(".")
                else ""
            ),
        })

    return result


def find_reference_candidates(
    title,
    references,
    limit=5,
):
    target = normalize_audio_title(title)

    if not target:
        return []

    candidates = []

    for ref in references:
        normalized = normalize_audio_title(
            ref["title"]
        )

        score = SequenceMatcher(
            None,
            target,
            normalized,
        ).ratio()

        if target in normalized or normalized in target:
            score = max(score, 0.85)

        candidates.append({
            **ref,
            "match_score": round(score, 3),
        })

    candidates.sort(
        key=lambda item: item["match_score"],
        reverse=True,
    )

    return candidates[:limit]