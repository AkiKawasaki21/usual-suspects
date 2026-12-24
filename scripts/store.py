"""Load, find, check and save lineups: one JSON file per brief."""
import hashlib
import json
import os
import re
import sys
import tempfile
import unicodedata

import patterns

KINDS = ("name", "text", "visual")
ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
TEXT_FIELDS = ("id", "brief", "kind", "model", "runner", "date")
SHIPPED = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "lineups")
FIND_SHARE = 0.6
ID_WORDS = 40
FILLER = frozenset("name names called give full make create write design something need want tagline slogan".split())
KIND_WORDS = (
    ("text", frozenset("tagline slogan headline copy description caption bio poem story ad blurb".split())),
    ("visual", frozenset("poster logo page website landing banner cover icon dashboard screen flyer layout".split())),
    ("name", frozenset("name names called rename".split())),
)


class LineupError(Exception):
    pass


def home():
    custom = os.environ.get("USUAL_SUSPECTS_HOME")
    if custom:
        return os.path.abspath(os.path.expanduser(custom))
    state = os.environ.get("XDG_STATE_HOME", "")
    base = state if os.path.isabs(state) else os.path.join(os.path.expanduser("~"), ".local", "state")
    return os.path.join(base, "usual-suspects")


def problems(lineup):
    if not isinstance(lineup, dict):
        return ["the file must hold one JSON object"]
    found = [f"{f} is missing or empty" for f in TEXT_FIELDS
             if not isinstance(lineup.get(f), str) or not lineup[f].strip()]
    if isinstance(lineup.get("id"), str) and not ID.fullmatch(lineup["id"]):
        found.append("id may hold only a-z, 0-9 and dashes, up to 64 characters")
    if lineup.get("kind") not in KINDS:
        found.append(f"kind must be one of {', '.join(KINDS)}")
    samples = lineup.get("samples")
    if not isinstance(samples, list) or len(samples) < 2:
        found.append("samples needs at least 2 runs")
    elif not all(isinstance(s, str) and s.strip() for s in samples):
        found.append("every sample must be text")
    return found


def read(path):
    try:
        with open(path, encoding="utf-8") as f:
            lineup = json.load(f)
    except (OSError, ValueError, RecursionError) as error:
        raise LineupError(f"could not read {path}: {error}") from error
    wrong = problems(lineup)
    if wrong:
        raise LineupError(f"{path}: {'; '.join(wrong)}")
    return lineup


def paths(folder):
    if not os.path.isdir(folder):
        return []
    return [os.path.join(folder, n) for n in sorted(os.listdir(folder))
            if n.endswith(".json") and not n.startswith(".")]


def own_folder():
    return os.path.join(home(), "lineups")


def every():
    found = []
    for path in [*paths(own_folder()), *paths(SHIPPED)]:
        try:
            found.append(read(path))
        except LineupError as error:
            print(f"skipped a broken lineup: {error}", file=sys.stderr)
    return found


def load(lineup_id):
    if not ID.fullmatch(lineup_id):
        raise LineupError(f"'{lineup_id}' is not a lineup id")
    for folder in (own_folder(), SHIPPED):
        path = os.path.join(folder, f"{lineup_id}.json")
        if os.path.isfile(path):
            return read(path)
    raise LineupError(f"no lineup called '{lineup_id}'; run list to see them")


def topic(brief):
    content = patterns.content_words(brief)
    return [w for w in dict.fromkeys(patterns.words(brief)) if w in content and w not in FILLER]


def kind_of(brief):
    asked = set(patterns.words(brief))
    return next((kind for kind, signs in KIND_WORDS if asked & signs), None)


def share_covered(lineup, asked):
    subject = topic(lineup["brief"])
    covered = [w for w in subject if any(patterns.same_family(w, a) for a in asked)]
    return len(covered) / len(subject) if subject else 0


def find(brief, kind=None):
    wanted = kind or kind_of(brief)
    asked = topic(brief)
    scored = [(share_covered(lineup, asked), lineup) for lineup in every() if wanted in (None, lineup["kind"])]
    return [lineup for score, lineup in sorted(scored, key=lambda s: -s[0]) if score >= FIND_SHARE]


def default_id(brief, kind):
    plain = [unicodedata.normalize("NFKD", w).encode("ascii", "ignore").decode() for w in topic(brief)]
    readable = "-".join(re.sub(r"[^a-z0-9]", "", w) for w in plain).strip("-")[:ID_WORDS].strip("-")
    if len(readable) < patterns.MIN_WORD:
        readable = "brief-" + hashlib.sha256(brief.encode("utf-8")).hexdigest()[:8]
    return f"{readable}-{kind}"


def free_id(lineup_id, may_replace):
    """Settle the id before any run is paid for."""
    if not ID.fullmatch(lineup_id):
        raise LineupError(f"'{lineup_id}' is not a lineup id: use only a-z, 0-9 and dashes, up to 64 characters")
    is_taken = any(os.path.exists(os.path.join(f, f"{lineup_id}.json")) for f in (own_folder(), SHIPPED))
    if is_taken and not may_replace:
        raise LineupError(f"'{lineup_id}' already exists; pick another --id, or pass --force to replace it")
    return lineup_id


def save(lineup):
    wrong = problems(lineup)
    if wrong:
        raise LineupError("; ".join(wrong))
    folder = own_folder()
    path = os.path.join(folder, f"{lineup['id']}.json")
    try:
        os.makedirs(folder, exist_ok=True)
        handle, temporary = tempfile.mkstemp(dir=folder, suffix=".tmp")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as f:
                json.dump(lineup, f, indent=2, ensure_ascii=False)
                f.write("\n")
            os.replace(temporary, path)
        finally:
            if os.path.exists(temporary):
                os.remove(temporary)
    except OSError as error:
        raise LineupError(f"could not save {path}: {error}") from error
    return path
