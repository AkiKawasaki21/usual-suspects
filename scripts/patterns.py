"""Find what a set of fresh model runs have in common, in names and short text."""
import functools
import itertools
import math
import re
import unicodedata

STOP = frozenset(
    "a an and are as at be but by can co company for from get give has have how i in inc into is it its just let ltd "
    "me more my new no not of on or our so than that the their them they this to up us was we what when where who will "
    "with you your".split()
)
ARTICLES = ("the", "a", "an")
ALPHABETS = ("LATIN", "CYRILLIC", "GREEK")
MIN_WORD = 3
MIN_WORD_OTHER_SCRIPTS = 2
SUFFIXES = ("ly", "ing", "ed", "ness", "less", "ful", "ish")
MIN_STEM = 4
MIN_COMPOUND_PART = 4
MIN_TWIN_START = 7
BUCKET = 3
SUSPECT_SHARE = 0.25
MIN_RUNS = 2
SHORT_BEAT = 4

CAMEL = re.compile(r"(?<=[^\W\d_A-Z])(?=[A-Z])")
APOSTROPHES = "'’"
JOINERS = "\u200c\u200d"


def is_word_character(character):
    return character in JOINERS or unicodedata.category(character)[0] in "LM"


def words(text):
    spaced = CAMEL.sub(" ", unicodedata.normalize("NFC", text))
    kept = "".join(c if is_word_character(c) or c in APOSTROPHES else " " for c in spaced)
    return [w for w in (part.strip(APOSTROPHES).casefold() for part in kept.split()) if w]


@functools.lru_cache(maxsize=None)
def bases(word):
    """The word and what is left of it without a plural or a common ending."""
    found = {word}
    if word.endswith("ies") and len(word) > 4:
        found.add(word[:-3] + "y")
    if word.endswith("es") and len(word) > 4:
        found.add(word[:-2])
    if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
        found.add(word[:-1])
    stems = {w[:-len(s)] for w in found for s in SUFFIXES if w.endswith(s) and len(w) - len(s) >= MIN_STEM}
    return frozenset(found | stems)


def shared_start(a, b):
    return sum(1 for _ in itertools.takewhile(lambda pair: pair[0] == pair[1], zip(a, b)))


def same_family(a, b):
    """True for plurals (tide, tides), endings (glow, glowing) and compounds (lantern, lanternfall)."""
    if bases(a) & bases(b):
        return True
    short, long = sorted((min(bases(a), key=len), min(bases(b), key=len)), key=len)
    start = shared_start(short, long)
    if start == len(short):
        return start >= MIN_STEM and len(long) - start >= MIN_COMPOUND_PART
    return start >= MIN_TWIN_START and len(short) - start >= MIN_COMPOUND_PART


def is_long_enough(word):
    is_alphabetic = unicodedata.name(word[0], "").startswith(ALPHABETS)
    return len(word) >= (MIN_WORD if is_alphabetic else MIN_WORD_OTHER_SCRIPTS)


def content_words(text, brief=""):
    from_brief = [w for w in words(brief) if w not in STOP]
    return {w for w in words(text)
            if is_long_enough(w) and w not in STOP and not any(same_family(w, b) for b in from_brief)}


def threshold(runs):
    return max(MIN_RUNS, math.ceil(runs * SUSPECT_SHARE))


def merge(groups, word):
    joined = [g for g in groups if any(same_family(word, other) for other in g)]
    return [g for g in groups if g not in joined] + [[word, *(w for g in joined for w in g)]]


def families(vocabulary):
    by_start = itertools.groupby(sorted(vocabulary), key=lambda w: w[:BUCKET])
    return [sorted(g) for _, bucket in by_start for g in functools.reduce(merge, bucket, [])]


def ranked(found):
    return sorted(found, key=lambda p: (-p["count"], p["label"]))


def word_patterns(samples, brief):
    per_run = [content_words(s, brief) for s in samples]
    found = [
        {"type": "word", "label": min(group, key=lambda w: (len(w), w)), "words": group,
         "count": sum(1 for run in per_run if run & set(group))}
        for group in families(set().union(*per_run))
    ]
    return ranked(p for p in found if p["count"] >= threshold(len(samples)))


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def has_three_beats(text):
    lengths = [len(words(s)) for s in sentences(text)]
    return any(all(0 < n <= SHORT_BEAT for n in lengths[i:i + 3]) for i in range(len(lengths) - 2))


def shapes(text, kind):
    listed = words(text)
    first = listed[0] if listed else ""
    found = set()
    if first and (kind == "text" or first in ARTICLES):
        found.add(f'opens with "{first}"')
    if kind == "name" and re.search(r"\w\s*&\s*\w|\w\s+and\s+\w", text, re.IGNORECASE):
        found.add("two things joined by &")
    if kind == "text":
        checks = {
            "ends with an exclamation mark": text.rstrip().endswith("!"),
            "opens with a question": bool(sentences(text)) and sentences(text)[0].endswith("?"),
            "uses a dash as a pause": bool(re.search(r"—|\s[–-]\s", text)),
            "three short beats": has_three_beats(text),
        }
        found |= {name for name, is_present in checks.items() if is_present}
    return found


def shape_patterns(samples, kind):
    per_run = [shapes(s, kind) for s in samples]
    found = [{"type": "shape", "label": label, "words": [], "count": sum(1 for run in per_run if label in run)}
             for label in set().union(*per_run)]
    return ranked(p for p in found if p["count"] >= threshold(len(samples)))


def suspects(samples, brief, kind):
    return word_patterns(samples, brief) + shape_patterns(samples, kind)


def compare(candidate, samples, brief, kind):
    used = content_words(candidate, brief)
    form = shapes(candidate, kind)
    return [
        p for p in suspects(samples, brief, kind)
        if p["label"] in form or any(same_family(w, known) for w in used for known in p["words"])
    ]
