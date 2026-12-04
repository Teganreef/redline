import re


def strip_repeated_lines(text, min_repeats=3):
    """
    Page headers/footers (e.g. "Apple Inc. | 2025 Form 10-K | 6") repeat
    once per page and sit on their own line - real prose sentences don't
    repeat verbatim. The page number changes on every occurrence, so lines
    are compared by a digit-normalized template ("Apple Inc. | #### Form
    ##-K | #") rather than exact text. Templating instead of matching one
    company's literal header means this works for any filer, not just Apple.
    """
    lines = text.split("\n")

    def template(line):
        return re.sub(r"\d+", "#", line.strip())

    counts = {}
    for line in lines:
        t = template(line)
        if t:
            counts[t] = counts.get(t, 0) + 1

    repeated_templates = {t for t, count in counts.items() if count >= min_repeats}
    kept = [line for line in lines if template(line) not in repeated_templates]
    return "\n".join(kept)


def clean_section(text):
    text = text.replace("\xad", "")   # soft hyphens
    text = text.replace("\xa0", " ")  # non-breaking spaces

    # curly quotes to straight ones, so a quote style change isn't a "change"
    text = text.replace("\u201c", '"')
    text = text.replace("\u201d", '"')
    text = text.replace("\u2018", "'")
    text = text.replace("\u2019", "'")

    text = strip_repeated_lines(text)  # page headers and footers
    text = re.sub(r"\s+", " ", text)   # collapse all whitespace, including newlines

    return text.strip()
