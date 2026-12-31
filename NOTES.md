# Notes to self

This is my GitHub profile README. It is public because a profile repository has to be, not because it
looks for contributors. It looks like [kevinpradith.cv](https://kevinpradith.cv), and most of what it
says comes from there.

## What is where

| File | What it holds |
| --- | --- |
| `draw/page.md` | the words of the README, with a place for each picture and for the certificates |
| `draw/hero.py`, `numbers.py`, `projects.py`, `year.py`, `contact.py` | one picture each |
| `draw/name.py` | KEVIN in five drawn letters, and how they move |
| `draw/blocks.py` | the blocks of the letter E, which the year is built of too |
| `draw/canvas.py` | what the pictures share: colours, sizes, words, buttons, arrows |
| `draw/facts.py` | reads the home page of the site and the contribution calendar |
| `draw/facts.json` | what the site said last |
| `draw/letters.json` | the outlines of the letters, written by `tools/letters.py` |
| `README.md`, `assets/` | the result. Never change these by hand, the next run writes over them |

## Changing something

- **Projects, numbers, roles, certificates, the line about freelance work:** in the dashboard of the
  site. The next run takes them over. The list names the certificates that the home page shows, in its
  order.
- **The rest of the text between the pictures:** in `draw/page.md`. The editor on github.com will do, a
  push that touches `draw/` draws everything again.
- **A drawing:** in its file, then look at the result before pushing it:

```sh
GITHUB_TOKEN=$(gh auth token) python3 -m draw
python3 -m unittest
```

It needs Python 3.12 or newer and nothing else.

When the site cannot be read, or its markup has changed, everything is drawn from
`draw/facts.json` and the run ends red with what was missing. `read()` in `draw/facts.py` is the one
place that knows the markup. A link into the site that is gone or leads to another page also ends the
run red, after everything was drawn.

## Who gets which picture

Every picture is there four times: light and dark, wide (846 px, the column of a README on a desktop)
and narrow (320 px, for a phone). The wide ones are for screens from 1200 px up, where the column has
at least 751 px. Between a phone and that the narrow ones are shown, at most 440 px wide.

**In each theme the wide source comes first.** For a visitor who set a theme in GitHub's settings,
GitHub rewrites the media queries: every source that mentions this theme always matches, the others
never do. So the first source of a theme wins on every screen, and most of these visitors sit at a
desktop.

## Good to know

- An `<img>` cannot be clicked in parts or hovered, and it loads nothing from elsewhere. That is why a
  whole picture is one link, why everything a picture says is in its `alt` as well, and why its words
  are outlines and not text in a font.
- GitHub strips `<style>`, `class`, `id` and `style` from the README. The SVG files keep theirs.
- **The drawing without movement is the finished one.** The movement is CSS inside
  `@media (prefers-reduced-motion: no-preference)` and starts from there, so whoever does not want it,
  and every program that does not know it, sees a complete picture.
- **If nothing moves, look at the computer first.** Chrome takes the wish for less movement from
  Windows: Settings, Accessibility, Visual effects, Animation effects.
- The movement ends after about a minute. A picture has no pause button.
- Chrome starts the movement of a picture when it is first on the screen, so the lower ones play when
  somebody gets to them.
- `transform-box: fill-box` only belongs on what moves. On an element with a `transform` attribute it
  shifts the drawing.
- The address of a picture ends in a hash of its file, so a changed one is never served from a cache.
- The daily refresh commits as me and counts as a contribution. That is on purpose.

## The letters

They are outlines out of the fonts of the site, only of the letters the pictures need. The font files
are not in this repository.

- [Neue Regrade](https://jociungvari.gumroad.com/l/neueregrade) by Márk József Ungvári, free for
  personal and commercial projects
- Martian Mono, Mr Dafoe and Manufacturing Consent, from Google Fonts under the SIL Open Font License

If a word needs a letter that is not there, the build says so, and `tools/letters.py` can add it.

## Licence

The [MIT licence](LICENSE) is for the code. The drawings, my name and the outlines of the letters are
not part of it.
