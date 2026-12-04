from ingest.diff import classify_and_score, word_diff


def by_type(rows, change_type):
    return [r for r in rows if r["change_type"] == change_type]


def test_identical_sentences_are_unchanged():
    old = ["Demand for our products could decline.", "We rely on third-party suppliers."]
    rows = classify_and_score(old, list(old))
    assert len(by_type(rows, "unchanged")) == 2
    assert len(rows) == 2


def test_reordering_does_not_create_changes():
    old = ["Demand for our products could decline.", "We rely on third-party suppliers."]
    rows = classify_and_score(old, old[::-1])
    assert len(by_type(rows, "unchanged")) == 2


def test_reworded_sentence_is_modified_with_word_changes():
    old = ["Demand for our products could decline significantly."]
    new = ["Demand for our products could decline sharply."]
    (row,) = classify_and_score(old, new)
    assert row["change_type"] == "modified"
    assert row["word_changes"] == [{"removed": "significantly.", "added": "sharply."}]


def test_new_and_removed_sentences_are_added_and_deleted():
    old = ["Our supply chain could be disrupted by geopolitical events."]
    new = ["The Company received a subpoena from the SEC."]
    rows = classify_and_score(old, new)
    assert by_type(rows, "deleted")[0]["old_sentence"] == old[0]
    assert by_type(rows, "added")[0]["new_sentence"] == new[0]


def test_empty_new_section_marks_everything_deleted():
    rows = classify_and_score(["A risk.", "Another risk."], [])
    assert [r["change_type"] for r in rows] == ["deleted", "deleted"]


def test_empty_old_section_marks_everything_added():
    rows = classify_and_score([], ["A new risk."])
    assert [r["change_type"] for r in rows] == ["added"]


def test_word_diff_reports_pure_insertions():
    assert word_diff("We may fail.", "We may materially fail.") == [{"removed": "", "added": "materially"}]
