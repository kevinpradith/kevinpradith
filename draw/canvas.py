"""What every picture is made of: two themes, two sizes, and words set in the letters of the site."""

import json
import pathlib
from dataclasses import dataclass
from html import escape

FONTS = json.loads((pathlib.Path(__file__).parent / "letters.json").read_text())

# The golden ratio, which sets the sizes and spaces here as it does on the site: 8, 13, 21, 34, 55.
PHI = 1.618


@dataclass(frozen=True)
class Theme:
    """The colours of kevinpradith.cv, from its app/globals.css."""

    name: str
    bg: str
    fg: str
    muted: str
    faint: str
    soft: str
    line: str
    strong: str
    signal: str
    teal: str
    mint: str
    blush: str
    cobalt: str

    @property
    def tones(self):
        """The five accents in the order in which the site hands them out."""
        return self.signal, self.teal, self.mint, self.blush, self.cobalt


LIGHT = Theme("light", bg="#f7f1e8", fg="#0e0c0a", muted="#5c544b", faint="#6b6258",
              soft="#e9e1d5", line="#e0d7ca", strong="#c6bbab",
              signal="#b0380a", teal="#08736a", mint="#1a7445", blush="#ad2f57", cobalt="#3a53cc")
DARK = Theme("dark", bg="#0e0c0a", fg="#f7f1e8", muted="#a89f94", faint="#8a8176",
             soft="#1c1815", line="#2a2420", strong="#40382f",
             signal="#ff5b1f", teal="#2fd4c5", mint="#7ef0b0", blush="#ff93b0", cobalt="#7b93ff")

# The accents as fills, the same in both themes. On the light one they are too pale for words.
SIGNAL, TEAL, MINT, BLUSH, COBALT = DARK.tones
BONE = LIGHT.bg

# The ways in which the site lets things come to rest: smoothly, and a little too far and back.
SETTLE, OVER = "cubic-bezier(.16,1,.3,1)", "cubic-bezier(.3,1.5,.5,1)"


@dataclass(frozen=True)
class Size:
    """How wide a picture is, and how far what is in it stays from the edge."""

    name: str
    width: int
    pad: int

    @property
    def inner(self):
        return self.width - 2 * self.pad


# As wide as GitHub shows a README on a desktop, and made for a phone.
WIDE = Size("wide", 846, 34)
NARROW = Size("narrow", 320, 21)


def num(value):
    """A number without the digits that nobody can see."""
    short = f"{value:.2f}".rstrip("0").rstrip(".")
    return "0" if short == "-0" else short


def lay(words, weight, tracking=0.0):
    """Where each letter of a word stands and where its ink starts and ends, in thousandths of an em.

    Gives the letters as (letter, x) and the edges of the ink. A script font has whole words as letters.
    """
    font = FONTS[weight]
    letters = [words] if words in font["letters"] else list(words)
    missing = [letter for letter in letters if letter not in font["letters"]]
    if missing:
        raise LookupError(f"letters.json has no {' '.join(missing)} at {weight}: tools/letters.py can add it")
    placed, x = [], 0
    for letter, after in zip(letters, letters[1:] + [""]):
        placed.append((letter, x))
        x += font["letters"][letter][0] + font["pairs"].get(letter + after, 0) + round(tracking * 1000)
    (first, _), (last, end) = placed[0], placed[-1]
    return placed, font["letters"][first][1], end + font["letters"][last][2]


def width(words, size, weight, tracking=0.0):
    """How wide the ink of a word is at a size."""
    _, left, right = lay(words, weight, tracking)
    return (right - left) * size / 1000


def fit(words, size, weight, room, tracking=0.0):
    """That size, or a smaller one if the words would be wider than the room there is."""
    return min(size, room / width(words, 1, weight, tracking))


def frames(name, length, *steps):
    """A CSS animation of `length` seconds, from pairs of a time in seconds and what holds then."""
    inside = "".join(f"{num(100 * at / length)}%{{{css}}}" for at, css in steps)
    return f"@keyframes {name}{{{inside}}}"


class Picture:
    """One SVG: what is drawn, the letters it needs, and what moves when the visitor wants movement."""

    def __init__(self, theme, size, height, title):
        self.theme, self.size, self.height, self.title = theme, size, height, title
        self.parts, self.motion, self.glyphs, self.defs = [], [], {}, {}

    def add(self, *parts):
        self.parts.extend(parts)

    def define(self, name, drawing):
        """Something the parts refer to by its name. The same name twice is the same drawing."""
        self.defs[name] = drawing

    def move(self, *rules):
        """CSS for visitors who have not asked their system for less movement. Without it the picture is finished."""
        self.motion.extend(rules)

    def clip(self, name, *bands):
        """Lines that letters can roll into: each a top and a height, across the whole picture."""
        lines = "".join(f"M0 {num(top)}h{self.size.width}v{num(height)}H0Z" for top, height in bands)
        self.define(name, f'<clipPath id="{name}"><path d="{lines}"/></clipPath>')

    def text(self, words, x, y, size, weight="500", fill=None, tracking=0.0, align="start", each=""):
        """Words on the baseline `y`, their ink starting, centred or ending at `x`.

        `words` is a text, or a list of (text, colour). `each` is a class for every letter, which then
        also knows its place in the word, as --i.
        """
        spans = [(words, "")] if isinstance(words, str) else words
        colours = [colour for text, colour in spans for _ in text]
        placed, left, right = lay("".join(text for text, _ in spans), weight, tracking)
        start = {"start": left, "middle": (left + right) / 2, "end": right}[align]
        letters = []
        for place, ((letter, at), colour) in enumerate(zip(placed, colours)):
            if letter == " ":
                continue
            glyph = self.glyphs.setdefault((weight, letter), f"g{len(self.glyphs)}")
            more = f' fill="{colour}"' if colour else ""
            more += f' class="{each}" style="--i:{place}"' if each else ""
            letters.append(f'<use href="#{glyph}" x="{at}"{more}/>')
        scale = size / 1000
        return (f'<g transform="translate({num(x - start * scale)} {num(y)})scale({scale:.4g})" '
                f'fill="{fill or self.theme.fg}">{"".join(letters)}</g>')

    def heading(self, words, count, x, y, size):
        """A big heading in lowercase with a small number at its shoulder, as the site has over its lists."""
        shoulder = x + width(words, size, "800", -0.03) + size * 0.09
        return (self.text(words, x, y, size, "800", tracking=-0.03)
                + self.text(count, shoulder, y - size * 0.42, size * 0.4, "500", self.theme.signal))

    def rule(self, x, y, length, colour=None):
        """A hairline, on whole pixels."""
        return f'<path d="M{num(x)} {int(y) + 0.5}h{num(length)}" stroke="{colour or self.theme.line}"/>'

    def pill(self, words, x, y, dot=None):
        """A button as the site draws them, 34 high, its left edge at `x`. It leads somewhere, or it says with a dot what is on."""
        size, inset, beside = 14, 17, 18
        across = 2 * inset + beside + width(words, size, "700", -0.01)
        return (f'<rect x="{num(x + 0.5)}" y="{num(y + 0.5)}" width="{num(across)}" height="33" rx="16.5" '
                f'fill="none" stroke="{self.theme.strong}"/>'
                + self.text(words, x + inset + (beside if dot else 0), y + 21.5, size, "700", tracking=-0.01)
                + (f'<circle cx="{num(x + inset + 4)}" cy="{num(y + 17)}" r="4" fill="{dot}"/>' if dot
                   else self.arrow(x + across - inset - 12, y + 11, 14, self.theme.signal)))

    def arrow(self, x, y, size, colour=None):
        """The arrow of a row of the site, in a box with its top left corner at `x`, `y`."""
        return (f'<g transform="translate({num(x)} {num(y)})scale({size / 24:.4g})"><path class="arrow" d="M6 18 18 6M8 6h10v10" '
                f'fill="none" stroke="{colour or self.theme.faint}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/></g>')

    def __str__(self):
        w, h = self.size.width, self.height
        glyphs = "".join(f'<path id="{name}" d="{FONTS[weight]["letters"][letter][3]}"/>'
                         for (weight, letter), name in self.glyphs.items())
        motion = f"<style>@media (prefers-reduced-motion:no-preference){{{''.join(self.motion)}}}</style>" if self.motion else ""
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">'
                f"<title>{escape(self.title)}</title>{motion}<defs>{glyphs}{''.join(self.defs.values())}</defs>"
                f'<rect width="{w}" height="{h}" fill="{self.theme.bg}"/>{"".join(self.parts)}'
                f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" fill="none" stroke="{self.theme.line}"/></svg>\n')
