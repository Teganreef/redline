"""
Regenerate the AAPL risk-factor fixtures used by the tests from the two most
recent 10-K filings on EDGAR.

    python scripts/make_fixtures.py
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from edgar import Company, set_identity

from ingest.extract import extract_item_1a

FIXTURES = Path(__file__).resolve().parent.parent / "tests" / "fixtures"


def main():
    set_identity("Tegan Dowd teganreef.d@gmail.com")
    filings = Company("AAPL").get_filings(form="10-K")
    newer, older = filings[0], filings[1]

    for filing, name in ((newer, "aapl_10k_2025_risk_factors.txt"), (older, "aapl_10k_2024_risk_factors.txt")):
        text = extract_item_1a(tenk_obj=filing.obj(), full_text=filing.text())
        if text is None:
            raise SystemExit(f"Item 1A extraction failed for {filing.accession_no}")
        (FIXTURES / name).write_text(text)
        print(f"{name}: {len(text):,} characters from {filing.accession_no}")


if __name__ == "__main__":
    main()
