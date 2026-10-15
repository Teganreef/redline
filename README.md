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

Word level diffing with difflib inside every modified pair, producing the exact tokens that changed for red and green rendering.

## Results

First live run: 10 companies processed in 5.5 minutes, 1,963 changed sentences stored. Repeat runs skip already-processed filings and finish in about 30 seconds.

Watchlist: AAPL, MSFT, GOOGL, NVDA, IONQ, CEG, VST, ZS, SOFI, AVAV

## Known limitations

- Materiality scoring doesn't rank well yet: every added or deleted sentence scores the maximum, so about 130 changes tie.
- Heavily reworded sentences (under 70% similarity) can show up as a delete plus an add instead of one modification.
- Edge cases like 20-F filers and 10-K/A amendments are covered by fixture tests but haven't appeared in a live run yet.

## Stack

Python, edgartools, pysbd, rapidfuzz, difflib, PostgreSQL (Supabase), GitHub Actions, pytest

## Status

**Live.** Runs every 30 minutes on a GitHub Actions cron (free tier), storing filing metadata and changed sentences in Supabase. 27 unit tests passing.

**Built:** EDGAR ingestion, normalization, sentence segmentation, alignment and classification, word-level diffing, materiality scoring, Item 1A extraction with a fallback chain (edgartools attribute, then regex, then flag for manual review), and idempotent runs keyed on accession numbers. Fixture-backed tests cover 10-K/A amendments, 10-Q risk factors incorporated by reference, IPO-year companies with no prior filing, and 20-F foreign filers.

**Out of scope:** card rendering and automated posting to Discord/X.
