# Notes to self

This repo is my GitHub profile README. It is public because a profile repo has
to be, but it is not a project looking for contributors. These notes are here
so that six months from now I do not have to rediscover any of it.

## What is actually here

`README.md` opens with who I am, what I can be hired for and where to find me,
as real text and real links, because a picture can be neither searched nor
clicked. Three centred `<picture>` blocks carry the rest. They show self hosted
animated SVG files, drawn to match real macOS 26 Tahoe. No third party badge
service, no shields.io, no github-readme-stats. Nothing calls out to anyone.

`assets/build.py` is the only generator. It writes all twelve files:

```
hero-{light,dark}.svg      an animated zsh session, 900x556
finder-{light,dark}.svg    a Finder window cycling three folders, 900x344
graph-{light,dark}.svg     a year of contributions, 900x212
*-narrow.svg               the same three laid out 364 wide, for small screens
```

The sizes of the wide windows are a deliberate chain, and each one brings 34 of
air for its shadow, so stacked windows sit 68 apart and the README needs no
`<br>` between them.

## Who gets which drawing

GitHub gives a README 831 px on a 1280 px screen, 563 px at 1012 and about 300
on a phone. A wide window shrunk into that had 4 px letters, so every picture
has a narrow layout too, and the `<source>` elements choose: wide from 1200 px
up, narrow below. `width="440"` on the narrow ones keeps them from being blown
up on a tablet.

**In each theme the wide source comes first.** A visitor who fixed a theme in
GitHub's settings does not get the media queries as written: GitHub rewrites
every source that mentions the chosen theme to match always and the others to
match never. The first one of a theme then wins on every screen, and most of
those visitors sit at a desktop.

## Rebuilding

The GitHub API allows 60 calls an hour without a token and this machine hits
that, so lend the build the one `gh` already has. Never write it to a file.

```sh
GITHUB_TOKEN="$(gh auth token)" python3 assets/build.py
```

Nothing is written until all twelve could be drawn, so a failed build leaves
the old files alone.

**Bump `?v=` in README.md on every asset change.** GitHub caches the raw URLs
hard, and without a new query string the old drawing keeps showing.

## Editing the content

Project rows and the contribution numbers are read live at build time, so they
never go stale. The two folders with no API behind them, certifications and
awards, are typed by hand and live in `assets/data.json`. Edit that file, then
rebuild. Column positions and rules stay in `build.py`, because moving those is
a drawing decision and not data entry. What the terminal says is in `build.py`
too, above `script()`, and a line too long for a window wraps by itself.

## The traps, all of them found the hard way

**A spline animation whose `keyTimes` do not end at exactly 1 is invalid, and
the renderer silently drops the whole thing.** `keyTimes` must start at 0, end
at 1 and match the `values` count, and `keySplines` must hold exactly one fewer
entry than `values`. Chrome also drops the animation if `keySplines` ends in a
semicolon. `sound()` in `build.py` measures every animation on every build and
stops the build when one of them is wrong.

**The session types itself once and stays.** Looped, it would clear the window
while somebody is still reading it. Without its animations a drawing is the
finished one, so a viewer that ignores SMIL still sees everything.

**If the artwork looks frozen, check the operating system before the code.**
Every animated group has a `.still` twin that takes over under
`@media (prefers-reduced-motion: reduce)`. Windows reports that whenever
Settings, Accessibility, Visual effects, Animation effects is off, and Chrome
passes it straight through, so the profile renders the static fallback and
nothing is wrong with the SVG at all. Confirm which one you are looking at:

```sh
powershell.exe -NoProfile -Command "Add-Type -Namespace W -Name U -MemberDefinition '[DllImport(\"user32.dll\")] public static extern bool SystemParametersInfo(uint a, uint b, ref bool c, uint d);'; \$v=\$false; [W.U]::SystemParametersInfo(0x1042,0,[ref]\$v,0) | Out-Null; \"ClientAreaAnimation=\$v\""
```

`False` means reduced motion, and the fallback is correct behaviour. Headless
Chrome reports reduced motion too, so a screenshot taken for review is always
the still frame unless the media query is stripped first.

**Animate transforms, never geometry.** The caret, the sidebar selection pill
and the contribution sweep all animate `animateTransform type="translate"`.
Animating `x`, `y` or `width` makes the renderer lay the element out again on
every frame.

**Monospace advance widths differ per family**, so terminal lines are pinned
with `textLength` plus `lengthAdjust="spacingAndGlyphs"`. Never switch to
`lengthAdjust="spacing"`, it opens gaps on Windows. Consolas is deliberately
out of the font stack.

**GitHub strips `<script>`, `<style>`, `class`, `id` and inline `style` from
README HTML**, but the SVGs are served straight from `raw.githubusercontent.com`
with no camo proxy in between, so their internal stylesheet and SMIL animation
both survive. Anything requiring a click inside the artwork does not: GitHub
renders the SVG as an `<img>`, so links, `:hover` and pointer events are dead
in there. The auto cycling Finder exists because of exactly that.

## Previewing

There is no browser in WSL, so drive the Windows one:

```sh
cp assets/*.svg /mnt/c/Users/Kevin/AppData/Local/Temp/heroshot/
"/mnt/c/Program Files/Google/Chrome/Application/chrome.exe" --headless --disable-gpu \
  --hide-scrollbars --run-all-compositor-stages-before-draw --virtual-time-budget=1500 \
  --window-size=1010,460 \
  --screenshot="C:\Users\Kevin\AppData\Local\Temp\heroshot\out.png" \
  "file:///C:/Users/Kevin/AppData/Local/Temp/heroshot/finder-dark.svg"
```

`--run-all-compositor-stages-before-draw` is what makes SMIL frames land where
the budget says. Without it Chrome keeps screenshotting the frame at zero.
`--virtual-time-budget` must be an integer. Add `--force-device-scale-factor=4`
when checking a single glyph.

## The daily refresh

`.github/workflows/refresh.yml` runs the build and commits whatever moved. It
commits as me, so a refresh counts as a contribution. That was a deliberate
choice.

The cron says 17:47 UTC but the run lands around 07:00 Jakarta, because GitHub
delivers the schedule event hours late. Measured over 37 consecutive days: 37
runs, no drops, no failures, delay 3.8 to 7.0 hours, median 4.5 in early
September and 6.2 by mid October. It is their scheduler, and the docs only
offer "schedule your workflow to run at a different time of the hour", which
this already did at minute 17. So the cron is deliberately offset rather than
set to the time I want. Re-measure and move the hour if the drift changes:

```sh
gh run list -L 100 --json createdAt,event -q '.[]|select(.event=="schedule")|.createdAt'
```

`on: push` is not the fix, and I checked. A push made by the workflow with
`GITHUB_TOKEN` cannot trigger another workflow, which is what stops the loop,
but it also means nothing re-runs on its own. Pushes to my other repos do not
count either, only this one, so the artwork would freeze for weeks at a time
and the daily contribution would go with it.

## Ruled out, do not try again

- Clicking anything inside the artwork. See the `<img>` note above.
- `<details>` and `<summary>` sections. They work, but the page jumps on every
  open and close.
- Restyling GitHub's own contribution calendar on the profile page. Not
  reachable from a README.
- Em dashes in the terminal title bar. Terminal really does use them, but five
  in one line reads as a row of rules.
