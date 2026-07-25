#!/usr/bin/env python3
"""Live colour search in Claude Code's @ menu.

Wired in via settings.json -> fileSuggestion. Claude Code pipes
{"query": "<text typed after @>", ...} on stdin and renders our stdout
one suggestion per line, live, as you type. Max 15 rows, must exit 0.

  @:ff        -> every colour whose hex starts FF, named + this project's
  @:4a90d9    -> that colour, then the nearest named ones
  @:blu       -> named colours matching "blu"
  @src/app    -> falls through to normal file suggestions

Because this setting REPLACES the built-in file index, the fallback path
below has to keep ordinary @file mentions working. Anything not starting
with a COLOUR_PREFIX goes there untouched.

The prefix is ':' and not the obvious '#' because Claude Code's own
@-mention tokeniser decides what counts as a mention before we are ever
spawned:

    /^@[\\p{L}\\p{N}\\p{M}_\\-./\\\\()[\\]~:]*/u

'#' is absent from that class, so typing '@#' fails the token's
length check, the popup closes, and this script never runs. ':' is in
the class and is rare in real paths.
"""

import json
import os
import re
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from colors import NAMED, to_rgb, to_hex, distance, hue, luminance  # noqa: E402

MAX = 15
CACHE_TTL = 60
COLOUR_PREFIX = (":", "#")  # '#' kept so a pasted "#4a90d9" still resolves
HEX_RE = re.compile(r"#([0-9a-fA-F]{3}|[0-9a-fA-F]{6})\b")
RGB_RE = re.compile(r"rgba?\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)", re.I)
NAME_RE = re.compile(r"([-$@\w]{2,40})\s*[:=]\s*[\"']?[^\"';]*$")
SCAN_EXT = {".css", ".scss", ".sass", ".less", ".js", ".jsx", ".ts", ".tsx",
            ".html", ".svelte", ".vue", ".json", ".svg", ".py"}
SKIP = {"node_modules", ".git", "dist", "build", ".next", "venv", "__pycache__",
        ".venv", "target", "vendor", "Library", "Applications"}


def cache_path(kind, root):
    safe = re.sub(r"\W+", "_", root)[-80:]
    return os.path.join(HERE, ".cache-{}-{}".format(kind, safe))


def cached(kind, root, build):
    """Keystroke latency matters more here than freshness."""
    path = cache_path(kind, root)
    try:
        if time.time() - os.path.getmtime(path) < CACHE_TTL:
            with open(path, encoding="utf-8") as fh:
                return json.load(fh)
    except (OSError, ValueError):
        pass
    data = build()
    try:
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(data, fh)
    except OSError:
        pass
    return data


def scan_project(root):
    """Every colour literal under root, with the variable it was assigned to."""
    found = {}
    budget = 1500
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP and not d.startswith(".")]
        for fn in filenames:
            if os.path.splitext(fn)[1].lower() not in SCAN_EXT:
                continue
            budget -= 1
            if budget < 0:
                return found
            try:
                with open(os.path.join(dirpath, fn), encoding="utf-8", errors="ignore") as fh:
                    lines = fh.readlines()[:3000]
            except OSError:
                continue
            for line in lines:
                if len(line) > 1000:
                    continue
                hits = [(m.group(1), m.start()) for m in HEX_RE.finditer(line)]
                hits += [("%02x%02x%02x" % tuple(int(g) for g in m.groups()), m.start())
                         for m in RGB_RE.finditer(line)]
                for raw, pos in hits:
                    try:
                        key = to_hex(to_rgb(raw))
                    except ValueError:
                        continue
                    entry = found.setdefault(key, ["", 0])
                    entry[1] += 1
                    if not entry[0]:
                        nm = NAME_RE.search(line[:pos])
                        if nm:
                            entry[0] = nm.group(1)
    return found


def spectrum(hx):
    """Rainbow order, lightest first within a hue — the same ordering
    colors.py uses for the full palette. hue() returns -1 for greys, so
    they collect at the front instead of scattering through the colours."""
    rgb = to_rgb(hx)
    return (hue(rgb), -luminance(rgb))


def spread(items, n):
    """n evenly-spaced items, order preserved, first and last always kept.

    Claude Code truncates our stdout to 15 rows (w$s in the binary), so a
    browse of a 700-colour palette can only ever be a sample. Taking the
    first 15 of a hue-sorted list would return nothing but greys; sampling
    across it makes those 15 rows span the whole spectrum instead.
    """
    if len(items) <= n:
        return items
    if n == 1:
        return items[:1]
    last = len(items) - 1
    return [items[round(i * last / (n - 1))] for i in range(n)]


def swatch(hx):
    """Truecolour block. Claude Code trims each row but ESC is not whitespace,
    so a leading escape survives; the two spaces inside it are interior.

    Closes with \\x1b[49m (default background) rather than \\x1b[0m (reset
    everything). The picker highlights its selected row by wrapping the whole
    string in its own SGR codes; a full reset here lands inside that wrapper
    and strips the highlight from every character after the swatch, which
    makes the selection invisible even though it is still moving.
    """
    r, g, b = to_rgb(hx)
    return "\x1b[48;2;{};{};{}m  \x1b[49m".format(r, g, b)


def colour_rows(query, root):
    """query is whatever followed the COLOUR_PREFIX."""
    q = query.lower()
    project = cached("colours", root, lambda: scan_project(root))
    rows, seen = [], set()

    def add(hx, label):
        if hx in seen:
            return
        seen.add(hx)
        body = "{}  {}".format(hx, label) if label else hx
        rows.append("{} {}".format(swatch(hx), body))

    full = HEX_RE.fullmatch("#" + q)
    if full:
        rgb = to_rgb(full.group(1))
        add(to_hex(rgb), "")
        # One ranking across both sources, so the genuinely nearest colour wins
        # whether it came from this project or the named set.
        pool = [(hx, (label + "  ·" if label else "·") + " in project")
                for hx, (label, _) in project.items()]
        pool += [("#" + NAMED[n].upper(), n) for n in NAMED]
        for hx, label in sorted(pool, key=lambda p: distance(rgb, to_rgb(p[0]))):
            add(hx, label)
        return rows[:MAX]

    if not q:
        # Bare '@:' — this project's own palette, sampled across the spectrum
        # so the 15 visible rows range from red to violet instead of stopping
        # inside the greys. Type more to narrow and see the rest.
        ordered = sorted(project.items(), key=lambda kv: spectrum(kv[0]))
        for hx, (label, _) in spread(ordered, MAX):
            add(hx, (label + "  ·" if label else "·") + " in project")

    is_hexish = q and all(c in "0123456789abcdef" for c in q)
    if is_hexish:
        hits = sorted((kv for kv in project.items()
                       if kv[0].lower().lstrip("#").startswith(q)),
                      key=lambda kv: spectrum(kv[0]))
        for hx, (label, count) in spread(hits, MAX):
            add(hx, (label + "  ·" if label else "·") + " in project")
        for name in sorted(NAMED, key=lambda n: spectrum("#" + NAMED[n])):
            if NAMED[name].startswith(q):
                add("#" + NAMED[name].upper(), name)
    if not is_hexish or len(rows) < MAX:
        # A name fragment is a text search, so keep text relevance; an empty
        # query is a browse, so keep it in spectrum order.
        by_name = (lambda n: spectrum("#" + NAMED[n])) if not q else \
                  (lambda n: (not n.startswith(q), len(n), n))
        for name in sorted(NAMED, key=by_name):
            if q in name:
                add("#" + NAMED[name].upper(), name)
        for hx, (label, _) in project.items():
            if label and q in label.lower():
                add(hx, label + "  · in project")
    return rows[:MAX]


def list_files(root):
    try:
        out = subprocess.run(["git", "ls-files"], cwd=root, capture_output=True,
                             text=True, timeout=2)
        if out.returncode == 0 and out.stdout.strip():
            return out.stdout.split("\n")
    except (OSError, subprocess.SubprocessError):
        pass
    files, budget = [], 4000
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [d for d in dirnames if d not in SKIP and not d.startswith(".")]
        for fn in filenames:
            if fn.startswith("."):
                continue
            files.append(os.path.relpath(os.path.join(dirpath, fn), root))
            budget -= 1
            if budget < 0:
                return files
    return files


def file_rows(query, root):
    """Subsequence match, same shape as the built-in picker."""
    files = cached("files", root, lambda: list_files(root))
    q = query.lower()
    if not q:
        return files[:MAX]
    scored = []
    for path in files:
        low = path.lower()
        idx = low.find(q)
        if idx >= 0:
            scored.append((0, idx, len(path), path))
            continue
        pos, ok = 0, True
        for ch in q:
            pos = low.find(ch, pos) + 1
            if pos == 0:
                ok = False
                break
        if ok:
            scored.append((1, pos, len(path), path))
    scored.sort()
    return [s[3] for s in scored[:MAX]]


def main():
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        payload = {}
    query = (payload.get("query") or "").strip()
    root = payload.get("cwd") or os.getcwd()
    if not os.path.isdir(root):
        root = os.getcwd()

    is_colour = query.startswith(COLOUR_PREFIX)
    rows = colour_rows(query[1:], root) if is_colour else file_rows(query, root)
    sys.stdout.write("\n".join(rows))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        pass  # a crash here would silently kill @ mentions entirely
    sys.exit(0)
