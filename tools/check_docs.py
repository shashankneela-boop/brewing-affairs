"""
Docs-reference guard: fail CI when CLAUDE.md / README / DEPLOYMENT.md mention
files that don't exist. Documentation drift is silent — this makes ghost
references (the July-2026 CLAUDE.md incident) a red X on every push.

Usage: python3 tools/check_docs.py   (exit 1 on any missing reference)
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOCS = ["CLAUDE.md", "DEPLOYMENT.md", "brewing-affairs/README.md"]

# path-like references we hold docs accountable for
PATTERN = re.compile(
    r"(?<![\w/])"
    r"((?:tools|brewing-affairs|\.github)/[\w./-]+\.(?:py|js|css|html|yml|txt|md)"
    r"|(?:CLAUDE|DEPLOYMENT|README)\.md)"
)
# referenced but legitimately absent (gitignored, created at runtime/setup)
ALLOWED_MISSING = {"brewing-affairs/profiles", "brewing-affairs/outputs"}


def main() -> int:
    missing = []
    for doc in DOCS:
        text = (ROOT / doc).read_text() if (ROOT / doc).exists() else ""
        if not text:
            missing.append((doc, "<the doc itself>"))
            continue
        for ref in sorted(set(PATTERN.findall(text))):
            if ref in ALLOWED_MISSING:
                continue
            if not (ROOT / ref).exists() and not (ROOT / "brewing-affairs" / ref).exists():
                missing.append((doc, ref))
    for doc, ref in missing:
        print(f"GHOST REFERENCE: {doc} mentions '{ref}' which does not exist")
    print(f"{len(DOCS)} docs checked — {len(missing)} ghost references")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(main())
