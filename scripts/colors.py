"""Turn any CSS color into a plain hue name such as purple or orange."""
import colorsys
import math
import re

HUES = [(18, "red"), (45, "orange"), (75, "yellow"), (170, "green"), (200, "cyan"), (230, "blue"),
        (250, "indigo"), (305, "purple"), (345, "pink"), (361, "red")]
MIN_SATURATION = 0.18
MIN_LIGHT, MAX_LIGHT = 0.06, 0.96
FULL_CHROMA = 0.4
NAMED = dict(pair.split("=") for pair in (
    "red=ff0000 crimson=dc143c tomato=ff6347 coral=ff7f50 salmon=fa8072 maroon=800000 brown=a52a2a chocolate=d2691e "
    "orange=ffa500 darkorange=ff8c00 gold=ffd700 yellow=ffff00 khaki=f0e68c olive=808000 lime=00ff00 green=008000 "
    "darkgreen=006400 forestgreen=228b22 seagreen=2e8b57 limegreen=32cd32 teal=008080 turquoise=40e0d0 cyan=00ffff "
    "aqua=00ffff skyblue=87ceeb deepskyblue=00bfff dodgerblue=1e90ff steelblue=4682b4 royalblue=4169e1 blue=0000ff "
    "navy=000080 midnightblue=191970 darkblue=00008b slateblue=6a5acd mediumslateblue=7b68ee blueviolet=8a2be2 "
    "darkviolet=9400d3 indigo=4b0082 purple=800080 rebeccapurple=663399 mediumpurple=9370db violet=ee82ee "
    "orchid=da70d6 magenta=ff00ff fuchsia=ff00ff deeppink=ff1493 hotpink=ff69b4 pink=ffc0cb"
).split())

QUOTED_OR_URL = re.compile(r"""url\([^)]*\)|"[^"]*"|'[^']*'""", re.IGNORECASE)
HEX = re.compile(r"#([0-9a-f]+)\b", re.IGNORECASE)
FUNCTION = re.compile(r"\b(rgb|hsl|oklch)a?\(([^()]*)\)", re.IGNORECASE)
NAME = re.compile(r"(?<![\w#-])([a-z]+)(?![\w(-])", re.IGNORECASE)


def number(text, whole=1.0):
    return float(text[:-1]) / 100 * whole if text.endswith("%") else float(text[:-3] if text.endswith("deg") else text)


def from_hex(code):
    if len(code) not in (3, 4, 6, 8):
        return None
    full = "".join(c * 2 for c in code) if len(code) < 6 else code
    return tuple(int(full[i:i + 2], 16) / 255 for i in (0, 2, 4))


def from_oklch(light, chroma, hue):
    a, b = chroma * math.cos(math.radians(hue)), chroma * math.sin(math.radians(hue))
    x = (light + 0.3963377774 * a + 0.2158037573 * b) ** 3
    y = (light - 0.1055613458 * a - 0.0638541728 * b) ** 3
    z = (light - 0.0894841775 * a - 1.2914855480 * b) ** 3
    linear = (4.0767416621 * x - 3.3077115913 * y + 0.2309699292 * z,
              -1.2684380046 * x + 2.6097574011 * y - 0.3413193965 * z,
              -0.0041960863 * x - 0.7034186147 * y + 1.7076147010 * z)
    return tuple(12.92 * c if c <= 0.0031308 else 1.055 * c ** (1 / 2.4) - 0.055
                 for c in (min(1.0, max(0.0, v)) for v in linear))


def from_function(kind, body):
    parts = [p for p in re.split(r"[\s,/]+", body.strip()) if p][:3]
    try:
        first, second, third = parts
        if kind == "rgb":
            return tuple(min(1.0, max(0.0, number(p, 255.0) / 255)) for p in parts)
        if kind == "hsl":
            return colorsys.hls_to_rgb(number(first) / 360 % 1, float(third.rstrip("%")) / 100,
                                       float(second.rstrip("%")) / 100)
        return from_oklch(number(first), number(second, FULL_CHROMA), number(third))
    except ValueError:
        return None


def hue_name(channels):
    hue, light, saturation = colorsys.rgb_to_hls(*channels)
    if saturation < MIN_SATURATION or not MIN_LIGHT <= light <= MAX_LIGHT:
        return None
    return next(name for limit, name in HUES if hue * 360 < limit)


def names_in(value):
    """Every hue named in one CSS value, for example a gradient or a border."""
    clean = QUOTED_OR_URL.sub(" ", value)
    found = [from_function(kind.lower(), body) for kind, body in FUNCTION.findall(clean)]
    rest = FUNCTION.sub(" ", clean)
    found += [from_hex(code) for code in HEX.findall(rest)]
    found += [from_hex(NAMED[n.lower()]) for n in NAME.findall(rest) if n.lower() in NAMED]
    return {name for name in (hue_name(c) for c in found if c) if name}
