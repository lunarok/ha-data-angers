"""Assemble the release notes of a version from docs/releases/<tag>/<lang>.md.

    python scripts/release_notes.py v0.1.0 > notes.md

English comes first, then French in a folded section. Exits with an error if
a language is missing, so a release cannot go out with partial notes.
"""

from __future__ import annotations

from pathlib import Path
import sys

ROOT = Path(__file__).parents[1]
RELEASES = ROOT / "docs" / "releases"
LANGUAGES = {"en": "English", "fr": "Français"}


def missing(tag: str) -> list[str]:
    """Languages without notes for this tag."""
    folder = RELEASES / tag
    return [lang for lang in LANGUAGES if not (folder / f"{lang}.md").is_file()]


def assemble(tag: str) -> str:
    """Release body: English, then the other languages folded."""
    folder = RELEASES / tag
    parts = [(folder / "en.md").read_text(encoding="utf-8").strip()]
    for lang, name in LANGUAGES.items():
        if lang == "en":
            continue
        text = (folder / f"{lang}.md").read_text(encoding="utf-8").strip()
        parts.append(f"<details>\n<summary>{name}</summary>\n\n{text}\n\n</details>")
    return "\n\n".join(parts) + "\n"


def main() -> int:
    """Print the notes, or fail if a language is missing."""
    if len(sys.argv) != 2:
        print(__doc__, file=sys.stderr)
        return 2
    tag = sys.argv[1]
    if absent := missing(tag):
        print(
            f"::error::docs/releases/{tag}/ lacks: {', '.join(absent)}",
            file=sys.stderr,
        )
        return 1
    sys.stdout.write(assemble(tag))
    return 0


if __name__ == "__main__":
    sys.exit(main())
