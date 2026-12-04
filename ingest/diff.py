import difflib

import pysbd
from rapidfuzz import fuzz, process

from ingest.materiality import score_change, score_added_or_deleted

UNCHANGED_AT = 95  # similarity at or above this is the same sentence
MODIFIED_AT = 70   # between this and UNCHANGED_AT the sentence was reworded


def split_sentences(text):
    # pysbd instead of splitting on periods, so "U.S." and "Inc." don't end a sentence
    segmenter = pysbd.Segmenter(language="en", clean=False)
    return segmenter.segment(text)


def word_diff(old_sentence, new_sentence):
    """
    Word-level changes between two versions of a sentence, as a list of
    {"removed": ..., "added": ...} pairs. Either side can be empty when
    words were only inserted or only deleted.
    """
    old_words = old_sentence.split()
    new_words = new_sentence.split()
    matcher = difflib.SequenceMatcher(None, old_words, new_words)
    return [
        {"removed": " ".join(old_words[i1:i2]), "added": " ".join(new_words[j1:j2])}
        for tag, i1, i2, j1, j2 in matcher.get_opcodes()
        if tag != "equal"
    ]


def classify_and_score(old_sentences, new_sentences):
    """
    Align the old filing's sentences with the new one's and classify each as
    unchanged, modified, deleted or added. Matching is fuzzy against the whole
    other list, not by position, because one deleted sentence would shift
    every index after it.

    Returns a list of dict rows: change_type, old_sentence, new_sentence,
    similarity_score, materiality_score, and word_changes for modified rows.
    """
    rows = []

    for old_sentence in old_sentences:
        match = process.extractOne(old_sentence, new_sentences, scorer=fuzz.ratio)
        matched_text, score = (match[0], match[1]) if match else (None, 0)

        if score >= UNCHANGED_AT:
            change_type = "unchanged"
        elif score >= MODIFIED_AT:
            change_type = "modified"
        else:
            change_type = "deleted"

        if change_type == "deleted":
            rows.append({
                "change_type": "deleted",
                "old_sentence": old_sentence,
                "new_sentence": None,
                "similarity_score": score,
                "materiality_score": score_added_or_deleted(old_sentence),
            })
            continue

        row = {
            "change_type": change_type,
            "old_sentence": old_sentence,
            "new_sentence": matched_text,
            "similarity_score": score,
            "materiality_score": score_change(old_sentence, score),
        }
        if change_type == "modified":
            row["word_changes"] = word_diff(old_sentence, matched_text)
        rows.append(row)

    # reverse pass: a new sentence with no close match in the old filing was added
    for new_sentence in new_sentences:
        match = process.extractOne(new_sentence, old_sentences, scorer=fuzz.ratio)
        score = match[1] if match else 0

        if score < MODIFIED_AT:
            rows.append({
                "change_type": "added",
                "old_sentence": None,
                "new_sentence": new_sentence,
                "similarity_score": score,
                "materiality_score": score_added_or_deleted(new_sentence),
            })

    return rows
