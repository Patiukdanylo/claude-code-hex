#!/usr/bin/env python3
"""Colour search for the terminal. No dependencies.

  colors.py "#4a90d9"      hex   -> swatch, nearest named colours, tint/shade ramp
  colors.py blu            name  -> every named colour matching "blu"
  colors.py --scan .       adds every colour found in the given folder
  colors.py                no query -> the whole named palette, grouped by hue
"""

import os
import re
import sys

NAMED = {
    "aliceblue": "f0f8ff", "antiquewhite": "faebd7", "aqua": "00ffff",
    "aquamarine": "7fffd4", "azure": "f0ffff", "beige": "f5f5dc",
    "bisque": "ffe4c4", "black": "000000", "blanchedalmond": "ffebcd",
    "blue": "0000ff", "blueviolet": "8a2be2", "brown": "a52a2a",
    "burlywood": "deb887", "cadetblue": "5f9ea0", "chartreuse": "7fff00",
    "chocolate": "d2691e", "coral": "ff7f50", "cornflowerblue": "6495ed",
    "cornsilk": "fff8dc", "crimson": "dc143c", "cyan": "00ffff",
    "darkblue": "00008b", "darkcyan": "008b8b", "darkgoldenrod": "b8860b",
    "darkgray": "a9a9a9", "darkgreen": "006400", "darkkhaki": "bdb76b",
    "darkmagenta": "8b008b", "darkolivegreen": "556b2f", "darkorange": "ff8c00",
    "darkorchid": "9932cc", "darkred": "8b0000", "darksalmon": "e9967a",
    "darkseagreen": "8fbc8f", "darkslateblue": "483d8b", "darkslategray": "2f4f4f",
    "darkturquoise": "00ced1", "darkviolet": "9400d3", "deeppink": "ff1493",
    "deepskyblue": "00bfff", "dimgray": "696969", "dodgerblue": "1e90ff",
    "firebrick": "b22222", "floralwhite": "fffaf0", "forestgreen": "228b22",
    "fuchsia": "ff00ff", "gainsboro": "dcdcdc", "ghostwhite": "f8f8ff",
    "gold": "ffd700", "goldenrod": "daa520", "gray": "808080",
    "green": "008000", "greenyellow": "adff2f", "honeydew": "f0fff0",
    "hotpink": "ff69b4", "indianred": "cd5c5c", "indigo": "4b0082",
    "ivory": "fffff0", "khaki": "f0e68c", "lavender": "e6e6fa",
    "lavenderblush": "fff0f5", "lawngreen": "7cfc00", "lemonchiffon": "fffacd",
    "lightblue": "add8e6", "lightcoral": "f08080", "lightcyan": "e0ffff",
    "lightgoldenrodyellow": "fafad2", "lightgray": "d3d3d3", "lightgreen": "90ee90",
    "lightpink": "ffb6c1", "lightsalmon": "ffa07a", "lightseagreen": "20b2aa",
    "lightskyblue": "87cefa", "lightslategray": "778899", "lightsteelblue": "b0c4de",
    "lightyellow": "ffffe0", "lime": "00ff00", "limegreen": "32cd32",
    "linen": "faf0e6", "magenta": "ff00ff", "maroon": "800000",
    "mediumaquamarine": "66cdaa", "mediumblue": "0000cd", "mediumorchid": "ba55d3",
    "mediumpurple": "9370db", "mediumseagreen": "3cb371", "mediumslateblue": "7b68ee",
    "mediumspringgreen": "00fa9a", "mediumturquoise": "48d1cc",
    "mediumvioletred": "c71585", "midnightblue": "191970", "mintcream": "f5fffa",
    "mistyrose": "ffe4e1", "moccasin": "ffe4b5", "navajowhite": "ffdead",
    "navy": "000080", "oldlace": "fdf5e6", "olive": "808000",
    "olivedrab": "6b8e23", "orange": "ffa500", "orangered": "ff4500",
    "orchid": "da70d6", "palegoldenrod": "eee8aa", "palegreen": "98fb98",
    "paleturquoise": "afeeee", "palevioletred": "db7093", "papayawhip": "ffefd5",
    "peachpuff": "ffdab9", "peru": "cd853f", "pink": "ffc0cb",
    "plum": "dda0dd", "powderblue": "b0e0e6", "purple": "800080",
    "rebeccapurple": "663399", "red": "ff0000", "rosybrown": "bc8f8f",
    "royalblue": "4169e1", "saddlebrown": "8b4513", "salmon": "fa8072",
    "sandybrown": "f4a460", "seagreen": "2e8b57", "seashell": "fff5ee",
    "sienna": "a0522d", "silver": "c0c0c0", "skyblue": "87ceeb",
    "slateblue": "6a5acd", "slategray": "708090", "snow": "fffafa",
    "springgreen": "00ff7f", "steelblue": "4682b4", "tan": "d2b48c",
    "teal": "008080", "thistle": "d8bfd8", "tomato": "ff6347",
    "turquoise": "40e0d0", "violet": "ee82ee", "wheat": "f5deb3",
    "white": "ffffff", "whitesmoke": "f5f5f5", "yellow": "ffff00",
    "yellowgreen": "9acd32",
}

HEX_RE = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")
RGB_RE = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", re.I)
# `--brand: #fff`, `primary: "#fff"`, `$accent: #fff`
NAME_RE = re.compile(r"([-$@\w]{2,40})\s*[:=]\s*[\"']?[^\"';]*$")
SCAN_EXT = {".css", ".scss", ".sass", ".less", ".js", ".jsx", ".ts", ".tsx",
            ".html", ".svelte", ".vue", ".json", ".xml", ".svg", ".py", ".md"}
SKIP_DIR = {"node_modules", ".git", "dist", "build", ".next", "venv",
            "__pycache__", ".venv", "target", "vendor"}


def to_rgb(h):
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(c * 2 for c in h)
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*(max(0, min(255, int(round(c)))) for c in rgb))


def distance(a, b):
    """Redmean — cheap, and far closer to human perception than plain RGB."""
    rm = (a[0] + b[0]) / 2
    dr, dg, db = a[0] - b[0], a[1] - b[1], a[2] - b[2]
    return (((512 + rm) * dr * dr) / 256 + 4 * dg * dg
            + ((767 - rm) * db * db) / 256) ** 0.5


def luminance(rgb):
    def lin(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (lin(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a, b):
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def hue(rgb):
    r, g, b = (c / 255 for c in rgb)
    hi, lo = max(r, g, b), min(r, g, b)
    if hi == lo:
        return -1.0
    d = hi - lo
    if hi == r:
        h = ((g - b) / d) % 6
    elif hi == g:
        h = (b - r) / d + 2
    else:
        h = (r - g) / d + 4
    return h * 60


def swatch(rgb, width=4):
    r, g, b = (max(0, min(255, int(round(c)))) for c in rgb)
    return "\x1b[48;2;{};{};{}m{}\x1b[0m".format(r, g, b, " " * width)


def mix(rgb, target, amount):
    return tuple(c + (t - c) * amount for c, t in zip(rgb, target))


def row(rgb, label, note=""):
    best = min(NAMED, key=lambda n: distance(rgb, to_rgb(NAMED[n])))
    on = "on black" if contrast(rgb, (0, 0, 0)) >= contrast(rgb, (255, 255, 255)) else "on white"
    ratio = max(contrast(rgb, (0, 0, 0)), contrast(rgb, (255, 255, 255)))
    if not note:
        note = "{} {:.1f}:1".format(on, ratio)
    return "  {}  {:<9} {:<22} {}".format(swatch(rgb), to_hex(rgb), label, note)


def header(text):
    return "\n  \x1b[1m{}\x1b[0m".format(text)


def scan(root):
    """Every colour literal in a folder, deduped, with where it came from."""
    found = {}
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIR and not d.startswith(".")]
        for fn in filenames:
            if os.path.splitext(fn)[1].lower() not in SCAN_EXT:
                continue
            path = os.path.join(dirpath, fn)
            try:
                with open(path, encoding="utf-8", errors="ignore") as fh:
                    lines = fh.readlines()
            except OSError:
                continue
            for lineno, line in enumerate(lines[:4000], 1):
                if len(line) > 2000:
                    continue
                hits = [(m.group(1), m.start()) for m in HEX_RE.finditer(line)]
                hits += [(("%02x%02x%02x" % tuple(int(g) for g in m.groups())), m.start())
                         for m in RGB_RE.finditer(line)]
                for raw, pos in hits:
                    try:
                        rgb = to_rgb(raw)
                    except ValueError:
                        continue
                    key = to_hex(rgb)
                    entry = found.setdefault(key, {"rgb": rgb, "count": 0, "names": [], "where": None})
                    entry["count"] += 1
                    if entry["where"] is None:
                        rel = os.path.relpath(path, root)
                        entry["where"] = "{}:{}".format(rel, lineno)
                    nm = NAME_RE.search(line[:pos])
                    if nm:
                        token = nm.group(1)
                        if token not in entry["names"] and len(entry["names"]) < 3:
                            entry["names"].append(token)
    return found


def project_rows(found, rgb=None, limit=12):
    if not found:
        return []
    items = list(found.items())
    if rgb is not None:
        items.sort(key=lambda kv: distance(rgb, kv[1]["rgb"]))
    else:
        items.sort(key=lambda kv: -kv[1]["count"])
    out = []
    for hx, info in items[:limit]:
        label = info["names"][0] if info["names"] else ""
        note = "{}  ×{}".format(info["where"], info["count"])
        if rgb is not None:
            note = "Δ{:>4.0f}  {}".format(distance(rgb, info["rgb"]), note)
        out.append(row(info["rgb"], label, note))
    return out


def show_colour(rgb, found):
    print(header("your colour"))
    print(row(rgb, "", ""))

    print(header("nearest named"))
    ranked = sorted(NAMED, key=lambda n: distance(rgb, to_rgb(NAMED[n])))
    for name in ranked[:6]:
        d = distance(rgb, to_rgb(NAMED[name]))
        print(row(to_rgb(NAMED[name]), name, "Δ{:.0f}{}".format(d, "  exact" if d == 0 else "")))

    print(header("ramp"))
    for amount in (0.6, 0.3):
        print(row(mix(rgb, (255, 255, 255), amount), "", "{:.0%} lighter".format(amount)))
    print(row(rgb, "", "base"))
    for amount in (0.3, 0.6):
        print(row(mix(rgb, (0, 0, 0), amount), "", "{:.0%} darker".format(amount)))

    rows = project_rows(found, rgb, limit=8)
    if rows:
        print(header("closest in this project"))
        print("\n".join(rows))


def show_matches(query, found):
    q = query.lower().replace(" ", "")
    hits = [n for n in NAMED if q in n]
    hits.sort(key=lambda n: (not n.startswith(q), len(n), n))
    if hits:
        print(header('named colours matching "{}"'.format(query)))
        for name in hits[:20]:
            print(row(to_rgb(NAMED[name]), name))

    matched = {h: i for h, i in found.items()
               if q in h.lower() or any(q in n.lower() for n in i["names"])}
    if matched:
        print(header('in this project matching "{}"'.format(query)))
        print("\n".join(project_rows(matched, None, limit=15)))

    if not hits and not matched:
        print(header('nothing matches "{}"'.format(query)))
        print("  try a hex (#4a90d9), a name fragment (blu, gray, green), or run with no query")


def show_all(found):
    rows = project_rows(found, None, limit=20)
    if rows:
        print(header("this project's palette — most used first"))
        print("\n".join(rows))
    print(header("named colours by hue"))
    for name in sorted(NAMED, key=lambda n: (hue(to_rgb(NAMED[n])), -luminance(to_rgb(NAMED[n])))):
        print(row(to_rgb(NAMED[name]), name))


def main():
    args = sys.argv[1:]
    scan_dir = None
    if "--scan" in args:
        i = args.index("--scan")
        scan_dir = args[i + 1] if len(args) > i + 1 else "."
        del args[i:i + 2]

    found = scan(scan_dir) if scan_dir else {}
    query = " ".join(args).strip()

    if not query:
        show_all(found)
        return

    m = HEX_RE.fullmatch(query if query.startswith("#") else "#" + query)
    if m:
        show_colour(to_rgb(m.group(1)), found)
        return
    m = RGB_RE.match(query)
    if m:
        show_colour(tuple(int(g) for g in m.groups()), found)
        return
    if query.lower() in NAMED:
        show_colour(to_rgb(NAMED[query.lower()]), found)
        return
    show_matches(query, found)


if __name__ == "__main__":
    main()
