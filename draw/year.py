"""A year on GitHub, built out of the blocks of the letter E: a stack for every day."""

from .blocks import ACROSS, BACK, HOT, PLAIN, add, block, polygon, times
from .canvas import WIDE, Picture, num, width

# The highest stack has at most this many blocks. What one of them stands for follows from it.
MOST = 12
WORTH = 1, 2, 5, 10, 20, 50, 100, 200, 500

# How high a block is for one as wide as those of the E, and how much of its place a stack fills.
FLAT, FILLED = 17, 0.8

KEY, KEY_LINE, MONTH = 14, 22, 13


def worth(year):
    """How many contributions a block stands for."""
    most = max(count for _, count in year.days)
    return next((size for size in WORTH if most <= size * MOST), -(-most // MOST))


def busiest(year):
    """The day with the most. Of two such days the later one."""
    return max(year.days, key=lambda day: (day[1], day[0]))


def alt(facts):
    day, count = busiest(facts.year)
    return (f"{facts.year.total:,} contributions on GitHub in the last year, as a stack of blocks for every day. "
            f"The busiest day was {day.day} {day:%B %Y}, with {count}. Opens my repositories.")


def draw(facts, theme, size):
    wide = size is WIDE
    year, hot = facts.year, busiest(facts.year)[0]
    weeks = [year.days[start:start + 7] for start in range(0, len(year.days), 7)]
    # A phone gets the year in two halves under each other.
    part = len(weeks) if wide else -(-len(weeks) // 2)
    boards = [Board(weeks[start:start + part], part, size.inner, worth(year), hot) for start in range(0, len(weeks), part)]
    keys = [(PLAIN, f"up to {worth(year)} contributions"), (HOT, f"busiest day, {hot.day} {hot:%B}: {busiest(year)[1]}".lower())]
    keys_across = max(width(words, KEY, "500") for _, words in keys) + 24

    # Wide, the board runs down to the right: the keys go over its low end, the heading under its high one.
    if wide:
        keys_x, keys_y = size.pad + size.inner - keys_across, size.pad
        corners = [size.pad + max(boards[0].reach(), 2 * KEY_LINE + 13 + boards[0].reach(keys_x - size.pad - 13))]
    else:
        keys_x, keys_y = size.pad, size.pad + 41
        corners = [keys_y + 2 * KEY_LINE + 13 + boards[0].reach()]
        corners.append(corners[0] + boards[0].depth + 16 + boards[1].reach())
    height = round(corners[-1] + boards[-1].depth + size.pad)

    art = Picture(theme, size, height, alt(facts))
    art.add(art.heading("contributions", f"{year.total:,}", size.pad, height - size.pad if wide else size.pad + 24, 38 if wide else 32))
    for place, (colours, words) in enumerate(keys):
        base = keys_y + 13 + place * KEY_LINE
        art.add(block((keys_x, base - 1.6), (9, 1.6), (0, -7), (4, -2.7), colours), art.text(words, keys_x + 24, base, KEY, "500", theme.muted))
    for board, corner in zip(boards, corners):
        art.add(board.draw(art, size.pad, corner))
    art.move(".week{animation:build .5s calc(.3s + var(--i)*.03s) backwards}@keyframes build{0%{transform:translateY(-55px);opacity:0;"
             "animation-timing-function:ease-in}60%{transform:none;opacity:1}78%{transform:translateY(-6px)}}")
    return art


class Board:
    """Weeks beside each other, each with seven places from Sunday at the back to Saturday in front."""

    def __init__(self, weeks, columns, room, worth, hot):
        scale = room / (columns * ACROSS[0] + 7 * BACK[0])
        self.across, self.back, self.up = times(ACROSS, scale), times(BACK, scale), (0, -FLAT * scale)
        self.columns = columns
        self.weeks = [[(day, -(-count // worth), day == hot) for day, count in days if count] for days in weeks]
        self.months = [(week, days[0][0]) for week, days in enumerate(weeks)
                       if week == 0 or days[0][0].month != weeks[week - 1][0][0].month]
        # How far it goes down from its front left corner, with the names of the months.
        self.depth = self.across[1] * columns + 17

    def place(self, week, day):
        """The front left corner of a day, seen from that of the board."""
        return add(times(self.across, week), times(self.back, 6 - (day.weekday() + 1) % 7))

    def reach(self, beyond=0):
        """How far up it goes from its front left corner, counting only what is further right than that."""
        tops = [self.place(week, day)[1] + self.back[1] + self.up[1] * blocks for week, days in enumerate(self.weeks)
                for day, blocks, _ in days if self.place(week + 1, day)[0] + self.back[0] > beyond]
        return -min([self.back[1] * 7 + self.across[1] * beyond / self.across[0], *tops])

    def draw(self, art, x, y):
        theme = art.theme
        long, deep = times(self.across, self.columns), times(self.back, 7)
        lines = "".join(f"M{num(at[0])} {num(at[1])}l{num(way[0])} {num(way[1])}" for at, way in [
            *((times(self.back, row), long) for row in range(8)), *((times(self.across, week), deep) for week in range(self.columns + 1))])
        parts = [f'<path d="{polygon([(0, 0), long, add(long, deep), deep])}" fill="{theme.soft}"/><path d="{lines}" fill="none" stroke="{theme.line}"/>']
        margin = times(add(self.across, self.back), (1 - FILLED) / 2)
        for week, days in enumerate(self.weeks):
            stacks = []
            for day, blocks, hot in days:
                at = add(self.place(week, day), margin)
                stacks.append(f'<use href="#{self.stack(art, blocks, hot)}" x="{num(at[0])}" y="{num(at[1])}"/>')
            if stacks:
                parts.append(f'<g class="week" style="--i:{week}">{"".join(stacks)}</g>')
        # The name of a month under its first whole week, if the next month leaves room for it.
        for (week, day), (after, _) in zip(self.months, [*self.months[1:], (self.columns, None)]):
            if after - week >= 3:
                at = times(self.across, week)
                parts.append(art.text(f"{day:%b}".lower(), at[0], at[1] + 17, MONTH, "500", theme.muted))
        return f'<g transform="translate({num(x)} {num(y)})">{"".join(parts)}</g>'

    def stack(self, art, blocks, hot):
        """The name of a drawing of that many blocks on each other."""
        name = f"{'hot' if hot else 'stack'}{blocks}"
        across, up = times(self.across, FILLED), times(self.up, blocks)
        seams = "".join(f"M0 {num(self.up[1] * level)}l{num(across[0])} {num(across[1])}" for level in range(1, blocks))
        colours = HOT if hot else PLAIN
        art.define(name, f'<g id="{name}">{block((0, 0), across, up, times(self.back, FILLED), colours)}'
                         f'<path d="{seams}" stroke="{colours[2]}" stroke-opacity=".45" stroke-width=".7"/></g>')
        return name
