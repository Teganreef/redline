MATERIAL_KEYWORDS = [
    "material weakness",
    "going concern",
    "restatement",
    "sec investigation",
    "subpoena",
    "resigned",
    "delisting",
    "substantial doubt",
    "impairment",
    "covenant",
]


def score_change(text, similarity_score):
    score = 0
    for keyword in MATERIAL_KEYWORDS:
        if keyword in text.lower():
            score += 10
    score += 100 - similarity_score
    return score


def score_added_or_deleted(text):
    # added/deleted sentences have no counterpart in the other filing, so
    # there's no similarity score to compute magnitude from. Treat them as
    # maximally changed (similarity 0) rather than leaving them unscored.
    return score_change(text, 0)


# Modified sentences have similarity 70-94, so their magnitude caps at 30
# (the highest on the AAPL fixture was 29.45, with one keyword hit). Added
# and deleted sentences start at 100. 50 sits in the gap between the two.
POST_THRESHOLD = 50


def is_material(score):
    return score >= POST_THRESHOLD
