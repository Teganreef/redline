# Redline

Public companies quietly change the language in their SEC filings all the time. A risk factor gets deleted, a sentence gets softened, an assurance disappears. Almost nobody catches it because nobody re-reads a 300 page 10-K line by line. This system does.

Redline pulls filings directly from SEC EDGAR, cleans the raw text, and compares a filing against its prior year version sentence by sentence. Each sentence is classified as unchanged, modified, added, or deleted, and every modified sentence gets a word level diff showing exactly what language changed.

The pipeline is fully deterministic. No LLMs anywhere in it. The same filing produces the same output every time, and every result traces back to a specific SEC accession number.

## How it works

EDGAR ingestion via edgartools, pulling filings by ticker and form type.

Normalization strips the junk that breaks text comparison: repeated page headers, soft hyphens, non breaking spaces, smart quotes, collapsed whitespace. Financial filings are formatted for print, not for parsing, and this layer decides the quality of everything downstream.

Sentence segmentation with pysbd rather than splitting on periods, because "U.S." and "Inc." are not sentence endings.

Alignment with rapidfuzz. Each sentence from the older filing is matched against every sentence in the newer one to find its best match, scored 0 to 100. Above 95 is unchanged, 70 to 94 is modified, below 70 means the sentence was deleted. A second pass runs the comparison in reverse to catch sentences that exist only in the new filing, which are additions.

Position based comparison does not work here. One deleted sentence shifts every sentence after it, so index to index matching breaks immediately. Fuzzy matching against the full list solves that.

Word level diffing with difflib inside every modified pair, producing the exact words that were removed and added. These are computed for every modified sentence; storing them needs a `word_changes` column that the live database doesn't have yet.

## Results

First live run: 10 companies processed in 5.5 minutes, 1,963 changed sentences stored. Repeat runs skip already-processed filings and finish in 25 to 36 seconds.

On the AAPL fixtures (fiscal 2024 vs 2025 risk factors), 312 sentences become 306: 177 unchanged, 69 modified, 66 deleted and 57 added. Reproduce with `python scripts/compare_fixtures.py`, no network needed.

Watchlist: AAPL, MSFT, GOOGL, NVDA, IONQ, CEG, VST, ZS, SOFI, AVAV

## Known limitations

- Materiality scoring doesn't rank well yet: every added or deleted sentence scores the maximum, so about 130 changes tie.
- Heavily reworded sentences (under 70% similarity) can show up as a delete plus an add instead of one modification.
- Edge cases like 20-F filers and 10-K/A amendments are covered by fixture tests but haven't appeared in a live run yet.

## Run it

```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
pytest -q                            # offline, no EDGAR or database needed
python scripts/compare_fixtures.py   # see the diff engine on real Apple filings
```

The poller itself (`python run_poll.py`) needs `SUPABASE_URL` and `SUPABASE_KEY` in the environment or a `.env` file, and a database created from `db/schema.sql`.

## Layout

```
run_poll.py        the scheduled job: watchlist, filing selection, persistence
ingest/            extract, normalize, diff and materiality scoring
db/                Postgres schema and Supabase client
scripts/           fixture regeneration and the fixture comparison demo
tests/             pytest suite and real filing fixtures
```

## Stack

Python, edgartools, pysbd, rapidfuzz, difflib, PostgreSQL (Supabase), GitHub Actions, pytest

## Status

**Live.** Scheduled every 30 minutes on a GitHub Actions cron (free tier), storing filing metadata and changed sentences in Supabase. GitHub delays free scheduled runs, so in practice a run starts every few hours, which is plenty for annual filings. 35 unit tests, run on every push.

**Built:** EDGAR ingestion, normalization, sentence segmentation, alignment and classification, word-level diffing, materiality scoring, Item 1A extraction with a fallback chain (edgartools attribute, then the longest regex match so a table of contents entry is never mistaken for the section, then flag for manual review), and idempotent runs keyed on accession numbers. Fixture-backed tests cover 10-K/A amendments, 10-Q risk factors incorporated by reference, IPO-year companies with no prior filing, and 20-F foreign filers.

**Out of scope:** card rendering and automated posting to Discord/X.
