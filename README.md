# claude-code-hex

Colour search inside the Claude Code terminal.

Type `@:` in the prompt and a live picker opens showing every colour your
project already uses — as real truecolour swatches, ordered across the
spectrum, with the variable each one was assigned to. No command runs, no
tokens are spent, and nothing is sent to the model. It is the `@` file picker,
repointed at colours.

```
██  #FFFFFF  --fill          · in project
██  #4C1208  background      · in project
██  #FF9F1C                  · in project
██  #F3EAD4  --paper         · in project
██  #14532D  dotColor        · in project
██  #185ABC  className       · in project
██  #7C5CBF  color           · in project
```

There is also a full-output mode, `/hex`, which prints nearest named matches,
a lighter→darker ramp, and WCAG contrast ratios.

## Install

Requires Claude Code and Python 3 (stdlib only — no dependencies).

```bash
git clone https://github.com/<you>/claude-code-hex
cp -r claude-code-hex/skills/hex ~/.claude/skills/hex
```

Then point Claude Code's file picker at it, in `~/.claude/settings.json`:

```json
{
  "fileSuggestion": {
    "type": "command",
    "command": "python3 /Users/YOU/.claude/skills/hex/suggest.py"
  }
}
```

Use an absolute path — the command is spawned without shell expansion, so `~`
will not resolve. Restart Claude Code, or open `/hooks` once, to reload
settings.

## Usage

| Input | Result |
|---|---|
| `@:` | this project's palette, sampled across the spectrum |
| `@:ff` | every colour whose hex starts `FF` |
| `@:4a90d9` | that colour, then nearest matches ranked by redmean distance |
| `@:blu` | named colours matching "blu" |
| `@src/app.css` | ordinary file suggestions, untouched |
| `/hex <query>` | full output: ramp, contrast, nearest named |

`↑`/`↓` move the highlight, `Esc` closes. See *Two things Claude Code will not
let you do* below before reaching for `Tab`.

Colours are read from `.css .scss .sass .less .js .jsx .ts .tsx .html .svelte
.vue .json .svg .py`, skipping `node_modules`, `.git`, `dist`, `build`,
`venv` and friends. Results are cached per directory for 60s, so a colour you
just wrote appears on the next keystroke after that.

## Two things Claude Code will not let you do

Both were found by reading the CLI binary (v2.1.220), and both shaped the
design. They are worth knowing before forking this.

**The trigger cannot be `#`.** The obvious spelling is `@#4a90d9`, and it can
never work. The `@`-mention tokeniser is:

```js
bOS = /^@[\p{L}\p{N}\p{M}_\-./\\()[\]~:]*/u
```

`#` is absent from that class, and the extractor additionally requires the
match to consume the whole string after `@`:

```js
let u = n.substring(c), d = u.match(bOS);
if (d && d[0].length === u.length) { ... }   // "@#" → d[0]="@" (1) ≠ u (2)
```

So typing `#` closes the popup before the helper is ever spawned. `:` is in
the class and is rare in real paths, hence `@:`.

**The picker is capped at 15 rows.** The cap is applied *after* the helper
runs, so emitting more is pointless:

```js
w$s = 15;
return (await O$s(i)).slice(0, w$s).map(NPo);
```

A 700-colour palette therefore cannot be listed, only sampled. Sorting by hue
and taking the first 15 returns nothing but greys, because `hue()` is `-1` for
every neutral. So `suggest.py` hue-sorts and then samples *evenly across* the
sorted list, making those 15 rows span red to violet. Typing more narrows the
set and re-samples it.

## Why rows are not cleanly insertable

A command-backed picker can only return plain strings:

```js
return a.stdout.split("\n").map(l => l.trim()).filter(Boolean);
function NPo(e, t) { return { id: `file-${e}`, displayText: e, ... } }
```

There is no `description` field, so the entire row — swatch, hex, label and
all — becomes the `displayText`, and that whole string is what `Tab` inserts.
Rich rows and clean insertion are mutually exclusive. This tool chooses rich
rows: read the colour, press `Esc`, type the hex.

Two consequences worth knowing if you modify `swatch()`:

- The row is `.trim()`-ed by the caller. `ESC` is not whitespace in JS `trim()`,
  so a leading escape survives; the spaces inside the sequence are interior.
- The swatch closes with `\x1b[49m` (default background), **not** `\x1b[0m`.
  The picker highlights its selected row by wrapping the string in its own SGR
  codes; a full reset lands inside that wrapper and strips the highlight from
  everything after the swatch, making the selection look broken while it is in
  fact still moving.

## Layout

```
skills/hex/
├── SKILL.md      skill manifest — what /hex does and when to use it
├── colors.py     138 named colours, ramps, contrast, project scanner, /hex output
└── suggest.py    the @: picker — fileSuggestion helper, must exit 0 always
```

`suggest.py` **replaces** Claude Code's built-in file index, so its fallback
path has to keep ordinary `@file` mentions working. It wraps `main()` in a bare
`except` and always exits 0 — a crash there would silently kill `@` mentions
entirely.

## Caveats

- Escape codes in a selected row land in your prompt on `Tab`. Use `Esc`.
- Tested on macOS with a truecolour terminal. A 256-colour terminal will
  approximate the swatches; a 16-colour one will mangle them.
- Pinned to Claude Code 2.1.220. The two internals above are unofficial and can
  change in any release.

## Licence

MIT
