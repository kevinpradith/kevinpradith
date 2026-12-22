"""The projects, honors and bootcamps in a few numbers, each in a colour of its own."""

from .canvas import SETTLE, WIDE, Picture, fit, width

FIGURE, LABEL, DETAIL = 48, 16, 14
# From the top of a figure to the baselines of the figure, its label and its detail.
RISE, LABEL_AT, DETAIL_AT = 34, 66, 89
GAP = 34
LINK = "check every certificate"


def alt(facts):
    said = ", ".join(f"{one.value} {one.label}" + (f" ({one.detail})" if one.detail else "") for one in facts.numbers)
    return f"In numbers: {said}. Opens the page where every certificate can be checked."


def draw(facts, theme, size):
    wide = size is WIDE
    figure = max(width(one.value, FIGURE, "800", -0.025) for one in facts.numbers)
    if wide:
        # Beside each other, with the same space between all of them.
        widths = [widest(one) for one in facts.numbers]
        space = (size.inner - sum(widths)) / (len(widths) - 1)
        if space < 13:
            raise ValueError("the numbers do not fit beside each other any more")
        places = [(size.pad + sum(widths[:place]) + space * place, size.pad) for place in range(len(widths))]
        end = size.pad + DETAIL_AT
    else:
        # Under each other, the figure in front of its words.
        places = [(size.pad, size.pad + (RISE + 21) * row) for row in range(len(facts.numbers))]
        end = places[-1][1] + RISE
    art = Picture(theme, size, end + GAP + 34 + size.pad, alt(facts))
    art.clip("lines", *((y - 8, RISE + 12) for y in sorted({y for _, y in places})))
    art.move(f".rise{{animation:rise .7s {SETTLE} calc(.3s + var(--i)*.05s) backwards}}@keyframes rise{{from{{transform:translateY(1100px)}}}}")
    for one, (x, y), tone in zip(facts.numbers, places, theme.tones * 2):
        art.add(f'<g clip-path="url(#lines)">{art.text(one.value, x, y + RISE, FIGURE, "800", tone, tracking=-0.025, each="rise")}</g>')
        words, label, detail = (x, LABEL_AT, DETAIL_AT) if wide else (x + figure + 21, 13, 33)
        room = size.width - size.pad - words
        art.add(art.text(one.label, words, y + label, LABEL, "700", tracking=-0.005))
        if one.detail:
            art.add(art.text(one.detail, words, y + detail, fit(one.detail, DETAIL, "500", room), "500", theme.muted))
    art.add(art.pill(LINK, size.pad, end + GAP))
    return art


def widest(one):
    return max(width(one.value, FIGURE, "800", -0.025), width(one.label, LABEL, "700", -0.005), width(one.detail, DETAIL, "500") if one.detail else 0)
