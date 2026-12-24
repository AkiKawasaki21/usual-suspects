"""Read the visible habits of an SVG or HTML page: colors, fonts, gradients, centering."""
import math
import re
from html.parser import HTMLParser

import colors

UTILITY_COLORS = {
    "red": "red", "rose": "red", "orange": "orange", "amber": "orange", "yellow": "yellow", "lime": "green",
    "green": "green", "emerald": "green", "teal": "cyan", "cyan": "cyan", "sky": "blue", "blue": "blue",
    "indigo": "indigo", "violet": "purple", "purple": "purple", "fuchsia": "pink", "pink": "pink",
}
GENERIC_FONTS = {"sans-serif", "serif", "monospace", "system-ui", "inherit", "initial", "unset", "cursive", "fantasy"}
DRAWN_ATTRIBUTES = {"fill", "stroke", "stop-color", "flood-color", "color", "bgcolor", "font-family", "text-anchor",
                    "rx", "filter"}
COMMON_SHARE = 0.5
SAME_LOOK_SHARE = 0.6
MIN_SHARED = 2
MIN_RUNS = 2

COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
DECLARATION = re.compile(r"(?<![\w-])(--[\w-]+|[a-z][a-z-]*)\s*:\s*([^;{}]+)", re.IGNORECASE)
COLOR_PROPERTY = re.compile(r"--|(?:fill|stroke|bgcolor)$|background|border|outline|(?:box|text)-shadow|(?:.*-)?color$")
FONT_VARIABLE = re.compile(r"--font-(?:sans|serif|mono|display|body|heading|family)$")
FONT_SHORTHAND = re.compile(r"(?:^|\s)[\d.]+(?:px|r?em|pt|%|v[wh]|ch)(?:\s*/\s*[\w.%]+)?\s+(.+)$", re.IGNORECASE)
NOT_ZERO = re.compile(r"[1-9]")
UTILITY_COLOR = re.compile(r"(?:bg|from|via|to|text|border|fill|stroke|ring)-(" + "|".join(UTILITY_COLORS)
                           + r")-\d{2,3}(?:/\d+)?")
UTILITY_VALUE = re.compile(r"-\[(#[0-9a-f]{3,8})\]", re.IGNORECASE)
UTILITY_MARKS = {
    "gradient fill": re.compile(r"bg-(?:gradient|linear|radial|conic)(?:-.+)?"),
    "centered text": re.compile(r"text-center"),
    "rounded corners": re.compile(r"rounded(?:-(?!.*none$).+)?"),
    "drop shadow": re.compile(r"(?:drop-)?shadow(?:-(?:2xs|xs|sm|md|lg|xl|2xl))?"),
    "blur or glow": re.compile(r"(?:backdrop-)?blur(?:-(?!none$).+)?"),
}


def declarations_in(css):
    return [(name.lower(), value.strip()) for name, value in DECLARATION.findall(COMMENT.sub(" ", css))]


class Reader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.tags, self.classes, self.declarations, self.in_style = set(), [], [], False

    def handle_starttag(self, tag, attrs):
        self.tags.add(tag)
        self.in_style = tag == "style"
        for name, value in attrs:
            if not value:
                continue
            if name == "style":
                self.declarations += declarations_in(value)
            elif name in ("class", "classname"):
                self.classes += [token.split(":")[-1] for token in value.split()]
            elif name in DRAWN_ATTRIBUTES:
                self.declarations.append((name, value.strip()))

    def handle_endtag(self, tag):
        self.in_style = self.in_style and tag != "style"

    def handle_data(self, data):
        if self.in_style:
            self.declarations += declarations_in(data)


def is_markup(text):
    return bool(re.search(r"<[a-z]", text, re.IGNORECASE))


def font_name(name, value):
    if name == "font":
        shorthand = FONT_SHORTHAND.search(value)
        value = shorthand.group(1) if shorthand else ""
    first = re.sub(r"!\s*important", "", value, flags=re.IGNORECASE).split(",")[0].strip(" \t\r\n\"'").casefold()
    is_real = first and first not in GENERIC_FONTS and not first.startswith(("var(", "-apple", "ui-"))
    return first if is_real else None


def marks_of(name, value):
    low = value.lower()
    checks = {
        "gradient fill": "gradient(" in low,
        "centered text": (name, low) in (("text-align", "center"), ("text-anchor", "middle")),
        "rounded corners": (name == "rx" or name.endswith("radius")) and bool(NOT_ZERO.search(low)),
        "drop shadow": (name == "box-shadow" and not low.startswith("none")) or "drop-shadow(" in low,
        "blur or glow": re.search(r"(?<![\w-])blur\(", low) is not None,
    }
    return {mark for mark, is_present in checks.items() if is_present}


def features_of_declaration(name, value):
    is_font = name in ("font", "font-family") or FONT_VARIABLE.match(name)
    font = font_name(name, value) if is_font else None
    hues = colors.names_in(value) if COLOR_PROPERTY.match(name) and not is_font else set()
    return {f"color: {h}" for h in hues} | ({f"font: {font}"} if font else set()) | marks_of(name, value)


def features_of_class(token):
    utility = UTILITY_COLOR.fullmatch(token)
    custom = UTILITY_VALUE.search(token)
    hues = ({UTILITY_COLORS[utility.group(1)]} if utility else set()) | (
        colors.names_in(custom.group(1)) if custom else set())
    return {f"color: {h}" for h in hues} | {m for m, look in UTILITY_MARKS.items() if look.fullmatch(token)}


def features(markup):
    reader = Reader()
    reader.feed(markup)
    reader.close()
    from_tags = {
        "circle": "circle" in reader.tags,
        "gradient fill": bool(reader.tags & {"lineargradient", "radialgradient"}),
        "drop shadow": "fedropshadow" in reader.tags,
        "blur or glow": "fegaussianblur" in reader.tags,
    }
    return ({mark for mark, is_present in from_tags.items() if is_present}
            .union(*(features_of_declaration(n, v) for n, v in reader.declarations))
            .union(*(features_of_class(c) for c in reader.classes)))


def suspects(samples):
    per_run = [features(s) for s in samples]
    needed = max(MIN_RUNS, math.ceil(len(samples) * COMMON_SHARE))
    found = [{"type": "look", "label": f, "words": [], "count": sum(1 for run in per_run if f in run)}
             for f in set().union(*per_run)]
    return sorted((p for p in found if p["count"] >= needed), key=lambda p: (-p["count"], p["label"]))


def compare(candidate, samples):
    known = suspects(samples)
    own = features(candidate)
    shared = [p for p in known if p["label"] in own]
    same_look = len(shared) >= MIN_SHARED and len(shared) / len(known) >= SAME_LOOK_SHARE
    return {"shared": shared, "known": known, "same_look": same_look}
