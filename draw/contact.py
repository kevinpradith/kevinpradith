"""How to reach Kevin: what for, and the address in letters as large as they can be."""

from .canvas import WIDE, Picture, fit, frames, num, width

TIGHT = -0.04
# One stroke of a brush under a line, in a box of 400 by 20 that is stretched to the line.
STROKE = "M5 13C60 6 130 5 205 8.5S345 14 395 7"


def alt(facts):
    return f"{facts.seeking} Write to {facts.email}."


def draw(facts, theme, size):
    user, domain = facts.email.split("@")
    before, _, ending = domain.rpartition(".")
    lines = [[(user, theme.fg), ("@", theme.cobalt)], [(before, theme.fg), (".", theme.mint), (ending, theme.signal)]]
    plain = ["".join(text for text, _ in line) for line in lines]
    large = min(fit(line, size.inner, "800", size.inner, TIGHT) for line in plain)

    lead, leading = (21, 30) if size is WIDE else (16, 23)
    said = wrap(facts.seeking, lead, size.inner)
    first = size.pad + lead * 0.8
    base = first + (len(said) - 1) * leading + 21 + large * 0.8
    art = Picture(theme, size, round(base + large * 1.33 + size.pad), alt(facts))
    for place, line in enumerate(said):
        art.add(art.text(line, size.pad, first + place * leading, lead, "500", tracking=-0.012))
    for place, line in enumerate(lines):
        y = base + place * large * 1.08
        art.add(f'<g style="--line:{place}">{strokes(theme, size.pad, y, width(plain[place], large, "800", TIGHT), large)}'
                f'{art.text(line, size.pad, y, large, "800", tracking=TIGHT, each="hop")}</g>')
    # What happens on the site when the pointer is over the address: a stroke runs under it, and the letters hop as it passes.
    art.move(
        ".ink{animation:ink 6s ease-in-out calc(1s + var(--line)*.23s + var(--ink)*.085s) 5}"
        ".hop{animation:hop 6s ease-out calc(1.02s + var(--line)*.23s + var(--i)*.036s) 5}",
        frames("ink", 6, (0, "stroke-dashoffset:1.03"), (0.43, "stroke-dashoffset:0"), (2.4, "stroke-dashoffset:0"), (2.83, "stroke-dashoffset:-1.03"),
               (6, "stroke-dashoffset:-1.03")),
        frames("hop", 6, (0, "transform:none"), (0.13, "transform:translateY(-100px)"), (0.32, "transform:translateY(12px)"), (0.45, "transform:none")),
    )
    return art


def strokes(theme, x, y, across, large):
    """The strokes in three inks, each a little behind the one before."""
    inks = "".join(f'<path class="ink" style="--ink:{place}" d="{STROKE}" pathLength="1" stroke="{ink}"/>'
                   for place, ink in enumerate((theme.signal, theme.mint, theme.cobalt)))
    return (f'<g transform="translate({num(x)} {num(y + large * 0.07)})scale({across / 400:.4g} {large * 0.17 / 20:.4g})" fill="none" '
            f'stroke-width="9" stroke-linecap="round" stroke-dasharray="1 2" stroke-dashoffset="1.03">{inks}</g>')


def wrap(words, size, room):
    """The text in lines that are no wider than the room."""
    lines = []
    for word in words.split():
        longer = f"{lines[-1]} {word}" if lines else word
        if lines and width(longer, size, "500", -0.012) <= room:
            lines[-1] = longer
        else:
            lines.append(word)
    return lines
