"""The first screen of kevinpradith.cv: the drawn name over what Kevin is, and the strip under it."""

from . import name
from .canvas import SETTLE, WIDE, Picture, fit, frames, num, width

# When the first role comes up and how long each one stays, in seconds, and how often they all come round.
# After that everything rests: a picture has no pause button, so it may not go on for ever.
START, STAY, ROUNDS = 0.8, 4, 5

# In em of the headline: how wide the name is, how wide the word under it, and how large that may get.
NAME, WORD, MOST = 5.3, 4.45, 1.15
TIGHT = -0.035


def alt(facts):
    return f"KEVIN in five drawn letters, over the words {', '.join(facts.roles)}. Opens kevinpradith.cv."


def draw(facts, theme, size):
    height, em, mark, strip = (536, 128, 30, 60) if size is WIDE else (290, 52.4, 22, 48)
    art = Picture(theme, size, height, alt(facts))
    art.define("name", name.DEFS)
    art.move(*name.motion(START, STAY, len(facts.roles), ROUNDS))

    # From the top: the mark and the address, the headline, the pill, the strip.
    pill = height - strip - (21 if size is WIDE else 16) - 34
    top = (size.pad + mark + pill) / 2 - 2.3 * em / 2
    art.add(sign(art, size.pad, size.pad, mark), address(art, size.pad + mark / 2))
    art.add(roles(art, facts.roles, top, em))
    art.add(f'<g transform="translate({num((size.width - NAME * em) / 2)} {num(top)})scale({NAME * em / name.WIDTH:.4g})">{name.letters()}</g>')
    art.add(art.pill(facts.status, size.pad, pill, theme.mint))
    art.add(ticker(art, height - strip, strip, START + STAY * ROUNDS * len(facts.roles)))
    return art


def sign(art, x, y, height):
    """The mark of the site: Kevin's K and its dot."""
    return (f'<g transform="translate({num(x)} {num(y)})scale({height / 26.02:.4g})translate(-3.38 -3.02)">'
            f'<path d="{MARK}" fill="{art.theme.fg}"/><circle cx="26.29" cy="26.73" r="2.16" fill="{art.theme.signal}"/></g>')


def address(art, middle):
    size = 17 if art.size is WIDE else 14
    right, base = art.size.width - art.size.pad, middle + size * 0.35
    return (art.text("kevinpradith.cv", right - size * 1.2, base, size, "700", tracking=-0.01, align="end")
            + art.arrow(right - size, base - size * 0.86, size, art.theme.signal))


def roles(art, words, top, em):
    """What Kevin is, one word at a time, hung just under the name. The letters roll over from one to the next."""
    cycle = STAY * len(words)
    art.clip("line", (top + 1.27 * em, 1.15 * em))
    art.move(
        f".role{{opacity:1}}.roll{{animation:roll {cycle}s calc({START}s + var(--turn)*{STAY}s + var(--i)*.03s) {ROUNDS} both}}",
        frames("roll", cycle, (0, f"transform:translateY(1250px);animation-timing-function:{SETTLE}"), (0.6, "transform:none"),
               (STAY - 0.1, "transform:none;animation-timing-function:ease-in"), (STAY + 0.12, "transform:translateY(-1250px)"),
               (cycle, "transform:translateY(-1250px)")),
        # The first one comes back for good.
        f".first .roll{{animation-name:roll,back;animation-duration:{cycle}s,.6s;animation-timing-function:ease,{SETTLE};"
        f"animation-iteration-count:{ROUNDS},1;animation-fill-mode:both,forwards;"
        f"animation-delay:calc({START}s + var(--i)*.03s),calc({START + cycle * ROUNDS}s + var(--i)*.03s)}}"
        "@keyframes back{from{transform:translateY(1250px)}to{transform:none}}",
    )
    lines = []
    for turn, word in enumerate(words):
        # An i or a j goes without its dot, which would stick out between the drawn letters.
        bare = word.replace("i", "\u0131")
        size = fit(bare, em * MOST, "800", em * WORD, TIGHT)
        letters = art.text(bare, art.size.width / 2, top + 1.5 * em + 0.53 * size, size, "800", tracking=TIGHT, align="middle", each="roll")
        lines.append(f'<g class="role{"" if turn else " first"}" style="--turn:{turn}" opacity="{int(not turn)}">{letters}</g>')
    return f'<g clip-path="url(#line)">{"".join(lines)}</g>'


def ticker(art, y, height, lasts):
    """The strip along the bottom: name and city, over and over."""
    theme, size, middle = art.theme, height * 0.4, y + height / 2
    gap = 1.28 * size
    run, x = [], 0

    def dot():
        return f'<circle cx="{num(x)}" cy="{num(middle)}" r="{num(size * 0.12)}" fill="{theme.signal}"/>'

    for costume, colour, scale in ("blackletter", theme.cobalt, 1.22), ("brush", theme.signal, 1.5):
        half = width("praditiansyah", size * 0.385, "800", -0.02) / 2
        run.append(art.text("kevin", x + half, middle + size * 0.16, size * 1.03, "800", tracking=-0.03, align="middle"))
        run.append(art.text("praditiansyah", x + half, middle + size * 0.6, size * 0.385, "800", tracking=-0.02, align="middle"))
        x += 2 * half + gap
        run.append(dot())
        x += gap
        run.append(art.text("Cimahi", x, middle + size * 0.33, size * scale, costume, colour))
        x += width("Cimahi", size * scale, costume) + gap
        run.append(dot())
        x += gap
    art.define("run", f'<g id="run">{"".join(run)}</g>')
    copies = "".join(f'<use href="#run" x="{num(x * place)}"/>' for place in range(int(art.size.width / x) + 2))
    # As fast as on the site, in whole rounds, so that it stops where it began.
    once = x / (60 if art.size is WIDE else 40)
    art.move(f".strip{{animation:pass {num(once)}s linear {round(lasts / once)}}}@keyframes pass{{to{{transform:translateX({num(-x)}px)}}}}")
    return art.rule(0, y, art.size.width) + f'<g class="strip">{copies}</g>'


MARK = ("M6.57 28.9C5.92 28.77 5.07 28.32 4.54 27.81C2.65 26.03 3.43 22.84 7.03 17.55C8.67 15.15 8.53 12.22 6.68 10.23C5.03 "
        "8.45 4.41 6.41 5.11 5.08C5.67 4.01 7.1 3.09 8.29 3.02C11.5 2.83 12.82 5.77 11.42 10.02C9.97 14.43 14.08 14.53 16.73 "
        "10.15C19.12 6.21 20.04 5.29 21.63 5.29C22.42 5.28 23.43 5.58 24.11 6.02C26.29 7.4 24.8 10.74 21.58 11.69C19.28 12.38 "
        "18.76 12.55 18.13 12.87C15.82 14.02 14.98 15.7 15.98 17.19C16.44 17.89 16.89 18.8 17.5 20.26C18.33 22.24 18.6 22.58 "
        "20.17 23.61C22.4 25.08 23.19 26.46 22.54 27.8C21.6 29.75 18.59 29.34 16.76 27.01C15.55 25.49 14.02 21.19 14.01 "
        "19.33C14.01 18.77 13.13 17.3 12.57 16.92C11.46 16.16 10.15 17.19 9.82 19.08C9.69 19.88 9.73 20.13 10.28 21.53C11.77 "
        "25.35 10.84 28.24 7.93 28.86C7.2 29.01 7.15 29.01 6.57 28.9Z")
