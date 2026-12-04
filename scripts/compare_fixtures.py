"""
Run the diff engine on the AAPL 2024 and 2025 fixtures and print what changed,
with word-level changes for each modified sentence. No network or database.

    python scripts/compare_fixtures.py
"""
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ingest.diff import classify_and_score, split_sentences
from ingest.normalize import clean_section

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"


def load_sentences(name):
    return split_sentences(clean_section((FIXTURES / name).read_text()))


def main():
    old = load_sentences("aapl_10k_2024_risk_factors.txt")
    new = load_sentences("aapl_10k_2025_risk_factors.txt")
    rows = classify_and_score(old, new)

    for row in rows:
        if row["change_type"] == "modified":
            print(f"[MODIFIED] similarity {row['similarity_score']:.1f}, materiality {row['materiality_score']:.0f}")
            for change in row["word_changes"]:
                print(f"    - {change['removed']!r}  + {change['added']!r}")
        elif row["change_type"] in ("added", "deleted"):
            sentence = row["new_sentence"] or row["old_sentence"]
            print(f"[{row['change_type'].upper()}] {sentence[:100]}")

    counts = Counter(row["change_type"] for row in rows)
    print(f"\n{len(old)} sentences in 2024, {len(new)} in 2025")
    for change_type in ("unchanged", "modified", "deleted", "added"):
        print(f"{change_type:>10}: {counts[change_type]}")


if __name__ == "__main__":
    main()
