"""Every project of kevinpradith.cv as the site lists them: by kind, with what they won."""

from itertools import count

from .canvas import PHI, SIGNAL, WIDE, Picture, fit, num, width

HEADING, TITLE, NOTE, PLACE = 38, 21, 14, 13
# How high a heading is with the line under it, a row, and one with its note under the title.
HEAD, ROW, TALL = 48, 46, 60
# Where a title starts in its row, and how far from the end of the row it stops for the arrow.
START, END = 42, 34


def alt(facts):
    kinds = "; ".join(f"{group.name}: " + ", ".join(f"{one.title} ({one.note})" if one.note else one.title for one in group.projects)
                      for group in facts.groups)
    return f"My projects. {kinds}. Opens the list, with a page about each."


def draw(facts, theme, size):
    if size is WIDE:
        # The first kind on the long side of a golden section, the others under each other on the short one.
        gap = 55
        long = round((size.inner - gap) / PHI)
        columns = [(size.pad, long, facts.groups[:1]), (size.pad + long + gap, size.inner - long - gap, facts.groups[1:])]
    else:
        columns = [(size.pad, size.inner, facts.groups)]

    rows, ends, turn = [], [], count()
    for x, across, groups in columns:
        y = size.pad
        for group in groups:
            rows.append((x, y, across, group))
            y += HEAD + sum(ROW if beside(one, across) else TALL for one in group.projects) + 55
        ends.append(y - 55)
    art = Picture(theme, size, max(ends) + size.pad - 8, alt(facts))
    for x, y, across, group in rows:
        art.add(art.heading(group.name.lower(), str(len(group.projects)), x, y + 28, HEADING), art.rule(x, y + HEAD, across, theme.strong))
        y += HEAD
        for place, one in enumerate(group.projects, 1):
            tall = ROW if beside(one, across) else TALL
            if place > 1:
                art.add(art.rule(x, y, across, theme.soft))
            art.add(row(art, one, place, next(turn), x, y, across, tall))
            y += tall

    # The way a row of the site warms up under the pointer, once through all of them.
    art.move(
        ".row *{animation:1s ease-in-out calc(1.2s + var(--turn)*.26s)}",
        ".bar{transform-box:fill-box;transform-origin:50% 100%}.arrow{transform-origin:12px 12px}",
        *(f".{part}{{animation-name:{part}}}@keyframes {part}{{{steps}}}" for part, steps in {
            "warm": "30%,60%{opacity:.09}",
            "bar": "0%,100%{transform:scaleY(0);opacity:1}30%,60%{transform:none;opacity:1}",
            "place": f"30%,60%{{fill:{theme.signal}}}",
            "title": "30%,60%{transform:translateX(6px)}",
            "arrow": f"30%,60%{{transform:rotate(45deg);stroke:{theme.signal}}}",
        }.items()),
    )
    return art


def beside(one, across):
    """Whether the note of a project has room next to its title. Else it goes under it, as on a phone."""
    return not one.note or width(one.title, TITLE, "500", -0.02) + 21 + width(one.note, NOTE, "500") <= across - START - END


def row(art, one, place, turn, x, y, across, tall):
    theme, under = art.theme, tall == TALL
    line = y + tall / 2 - (10 if under else 0)
    room = across - START - END

    def bar(kind, wide):
        return f'<rect class="{kind}" x="{num(x)}" y="{num(y + 1)}" width="{num(wide)}" height="{tall - 1}" fill="{SIGNAL}" opacity="0"/>'

    note = ""
    if one.note and under:
        note = art.text(one.note, x + START, line + 27, fit(one.note, NOTE, "500", across - START), "500", theme.signal)
    elif one.note:
        note = art.text(one.note, x + across - END, line + 5, NOTE, "500", theme.signal, align="end")
    title = art.text(one.title, x + START, line + 7, fit(one.title, TITLE, "500", room, -0.02), "500", tracking=-0.02)
    return (f'<g class="row" style="--turn:{turn}">{bar("warm", across)}{bar("bar", 3)}'
            f'<g class="place" fill="{theme.faint}">{art.text(f"{place:02d}", x + 8, line + 5, PLACE, "mono", "inherit")}</g>'
            f'<g class="title">{title}</g>{note}{art.arrow(x + across - 26, line - 9, 18)}</g>')
