"""Export astrology term translations from PyJHora's language files to the frontend.

Writes frontend/src/i18n/terms/<lang>.json. Run from backend/ after changing LANGS in app/services/terms.py:
    .\\.venv\\Scripts\\python scripts\\export_terms.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.services.terms import LANGS, export  # noqa: E402

OUT_DIR = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n" / "terms"


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for lang in LANGS:
        try:
            terms = export(lang)
        except ValueError as e:
            sys.exit(str(e))
        (OUT_DIR / f"{lang}.json").write_text(json.dumps(terms, ensure_ascii=False, indent=1) + "\n",
                                              encoding="utf-8", newline="\n")
        counts = ", ".join(f"{k}={len(v)}" for k, v in terms.items())
        print(f"{lang}: {counts}")


if __name__ == "__main__":
    main()
