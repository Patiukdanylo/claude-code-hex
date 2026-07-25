---
name: hex
description: Colour search inside Claude Code. Look up a hex code, a colour name, or every colour already used in the current project — printed as real coloured swatches in the terminal with nearest named matches, a tint/shade ramp, and contrast ratios. Use whenever the user types /hex, writes a bare hex code like #4a90d9 and wants to know what it is, asks "what colour is this", asks for a lighter/darker version, asks what colours a project already uses, or is picking colours for CSS/UI work.
---

# hex — colour search

Run the script and let its output stand as the answer. The swatches only render
from the Bash tool result, so **never retype the colours into your own reply** —
markdown cannot show truecolour and you would strip exactly what the user wants
to see.

```bash
python3 ~/.claude/skills/hex/colors.py [query] [--scan DIR]
```

| Input | What it prints |
|---|---|
| `"#4a90d9"`, `"4a90d9"`, `"#4ad"`, `"rgb(74,144,217)"` | the colour, 6 nearest named colours, a 5-step lighter→darker ramp, contrast ratio |
| `blu`, `gray`, `green` | every named colour whose name contains that fragment |
| `steelblue` | treated as that exact colour — full breakdown |
| *(no query)* | the whole 138-colour named palette, ordered by hue |
| `--scan .` | additionally scans the folder for every `#hex` / `rgb()` literal, with its variable name, file:line, and usage count |

## How to run it

1. **Always add `--scan`** when the user is working in a project folder — pointed
   at the project root, or at `src/` for a big repo. Their own palette is almost
   always what they actually want; the named colours are just the reference set.
   Skip it only for a bare "what is #xxxxxx" with no project in play.
2. Quote the query: `python3 ~/.claude/skills/hex/colors.py "#4a90d9" --scan .`
3. After the output, add **at most two lines** — the pick you'd recommend and why
   (contrast, or "you already use this one in `theme.css`"). Nothing more. Do not
   restate the table.

## The `@:` menu

`suggest.py` is wired into `settings.json` -> `fileSuggestion`, so typing `@:`
in the prompt lists colours live in the picker — no command, no tokens. `@:ff`
filters by hex prefix, `@:4a90d9` ranks nearest, `@:blu` matches names, and
anything not starting with `:` falls through to normal file suggestions.

Rows carry a truecolour swatch. Claude Code hard-caps the picker at 15 rows
(`w$s` in the binary), so a bare `@:` cannot list a 700-colour palette — it
samples evenly across a hue-sorted list so those 15 rows span red to violet.
Typing more narrows the set and re-samples. `@:4a90d9` stays ranked by
distance and `@:blu` by name relevance; neither is resampled.

The prefix is `:` rather than `#` because Claude Code's own @-mention
tokeniser (`/^@[\p{L}\p{N}\p{M}_\-./\\()[\]~:]*/u`) excludes `#`, so `@#`
closes the popup before the script is ever spawned. Those rows are plain
text — for actual swatches you still need the script above.

## Notes

- Contrast is reported against whichever of black/white gives the better ratio.
  4.5:1 is the WCAG AA floor for body text, 3:1 for large text and UI borders.
- `Δ` is redmean distance. Under ~30 the two colours are near-indistinguishable;
  over ~150 they read as different colours.
- The scanner skips `node_modules`, `.git`, `dist`, `build`, `venv` and friends,
  and reads at most the first 4000 lines of any file.
- If the user wants a colour on the clipboard, pipe it: `... | pbcopy` won't work
  (the output is decorated) — just `printf '#4A90D9' | pbcopy`.
