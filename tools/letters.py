"""Take the letters out of the fonts of kevinpradith.cv and write them to draw/letters.json.

The pictures hold their words as outlines, so they look the same on every machine and need no font.
This is only for the day a picture wants a letter or a weight that is not in that file yet. The fonts
are not part of this repository, so say where they are:

    uv run --with fonttools,brotli,uharfbuzz tools/letters.py \\
        NeueRegrade-Variable.woff2 MartianMono.woff2 MrDafoe.woff2 ManufacturingConsent.woff2
"""

import io
import json
import pathlib
import string
import sys

import uharfbuzz as hb
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

OUT = pathlib.Path(__file__).parent.parent / "draw" / "letters.json"

# Buttons and labels are always in lowercase. The mark of an honor, such as Win, and what the site calls its projects are not.
SMALL = string.ascii_lowercase + string.digits + " #&'+,-./:@"
ALL = SMALL + string.ascii_uppercase + "!%()?_\u00b7\u2013\u2019"
WEIGHTS = {"800": ALL, "700": SMALL, "500": ALL}
DOTLESS_I = "\u0131"
CITY = "Cimahi"


class Face:
    """A font at one weight."""

    def __init__(self, path, **axes):
        plain = io.BytesIO()
        font = TTFont(path)
        font.flavor = None
        font.save(plain)
        self.font = hb.Font(hb.Face(plain.getvalue()))
        self.font.set_variations(axes)
        self.scale = 1000 / self.font.face.upem

    def shape(self, text):
        buffer = hb.Buffer()
        buffer.add_str(text)
        buffer.guess_segment_properties()
        hb.shape(self.font, buffer)
        return list(zip(buffer.glyph_infos, buffer.glyph_positions))

    def width(self, text):
        return round(sum(place.x_advance for _, place in self.shape(text)) * self.scale)

    def entry(self, text, below=None):
        """How far the word goes on, where its ink starts and ends, and its outline.

        In thousandths of an em, with the baseline at 0 and down as positive. With `below`, without the
        contours that start above that height: an i without its dot.
        """
        path, bounds = SVGPathPen(None, ntos=lambda value: str(round(value))), BoundsPen(None)
        x = 0
        for info, place in self.shape(text):
            glyph = RecordingPen()
            self.font.draw_glyph_with_pen(info.codepoint, glyph)
            move = (self.scale, 0, 0, -self.scale, (x + place.x_offset) * self.scale, -place.y_offset * self.scale)
            for contour in contours(glyph.value):
                if below is None or min(y for _, points in contour for _, y in points) < below:
                    for pen in path, bounds:
                        for name, points in contour:
                            getattr(TransformPen(pen, move), name)(*points)
            x += place.x_advance
        left, _, right, _ = bounds.bounds or (0, 0, 0, 0)
        return [self.width(text), round(left), round(right), path.getCommands()]


def contours(calls):
    """The calls of a pen, one list for each contour."""
    starts = [at for at, (name, _) in enumerate(calls) if name == "moveTo"]
    return [calls[start:end] for start, end in zip(starts, starts[1:] + [None])]


def weight(path, name, letters):
    face = Face(path, wght=int(name), ital=0)
    found = {letter: face.entry(letter) for letter in letters}
    pairs = {a + b: face.width(a + b) - found[a][0] - found[b][0] for a in letters for b in letters}
    if name == "800":
        found[DOTLESS_I] = face.entry("i", below=500)
    return {"letters": found, "pairs": {pair: kern for pair, kern in pairs.items() if kern}}


def main(regrade, mono, brush, blackletter):
    digits = Face(mono, wght=400)
    data = {name: weight(regrade, name, letters) for name, letters in WEIGHTS.items()}
    data["mono"] = {"letters": {digit: digits.entry(digit) for digit in string.digits}, "pairs": {}}
    for name, path in {"brush": brush, "blackletter": blackletter}.items():
        data[name] = {"letters": {CITY: Face(path).entry(CITY)}, "pairs": {}}
    # One letter to a line, so that a change can be read.
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace('],"', '],\n"') + "\n")
    print(f"{OUT.name}: {OUT.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main(*sys.argv[1:])
