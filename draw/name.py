"""KEVIN as five objects, one for each thing Kevin does. The headline of kevinpradith.cv.

    K  code       a caret and a bracket, |<
    E  worlds     placed blocks, from the Minecraft maps
    V  contests   a medal on its ribbon, a 1 on one side and a CTF flag on the other
    I  design     a pencil
    N  networks   four nodes passing packets
"""

from .blocks import ACROSS, UP, add, block, face, polygon, times
from .canvas import BLUSH, BONE, COBALT, LIGHT, MINT, OVER, SETTLE, SIGNAL, frames

WIDTH, HEIGHT = 792, 232

RUST = "#a8370a"
BRASS, ENGRAVED = "#d99a00", "#7a4d00"

# K: a flat face over the same shape swept up and to the right, so that it reads as a solid block.
CARET = [(16, 32), (56, 32), (56, 212), (16, 212)]
BRACKET = [(126, 32), (178, 32), (116, 122), (178, 212), (126, 212), (64, 122)]
SWEEP, SWEEP_STEPS = (14, -11), 8

# E: where the lowest block on the left stands, and how many there are in each row from the ground up.
CORNER = (208, 198)
ROWS = [3, 1, 2, 1, 3]
SPECKLES = [[(1, 3), (3, 1), (3, 3)], [(1, 1), (2, 3), (4, 2)]]

# N: in the order of its stroke, which is also the way of the packets.
NODES = [(620, 190), (620, 50), (752, 190), (752, 50)]

DEFS = (
    '<radialGradient id="coin" cx=".35" cy=".3" r=".8"><stop stop-color="#fff0b8"/>'
    '<stop offset=".5" stop-color="#ffc43d"/><stop offset="1" stop-color="#e09a00"/></radialGradient>'
    f'<radialGradient id="node" cx=".36" cy=".3" r=".8"><stop stop-color="#e6ebff"/>'
    f'<stop offset=".5" stop-color="{COBALT}"/><stop offset="1" stop-color="{LIGHT.cobalt}"/></radialGradient>'
    '<linearGradient id="link" gradientUnits="userSpaceOnUse" x1="620" y1="50" x2="752" y2="190">'
    '<stop stop-color="#8fa4ff"/><stop offset="1" stop-color="#3348c4"/></linearGradient>'
)


def letter_k():
    def solid(points, kind):
        side = "".join(polygon([add(point, times(SWEEP, step / SWEEP_STEPS)) for point in points])
                       for step in range(SWEEP_STEPS + 1))
        return (f'<path class="{kind}" d="{side}" fill="{RUST}" stroke="{RUST}"/>'
                f'<g class="key"><path class="{kind}" d="{polygon(points)}" fill="{SIGNAL}" stroke="{SIGNAL}"/></g>')

    return f'<g stroke-width="6" stroke-linejoin="round">{solid(CARET, "caret")}{solid(BRACKET, "bracket")}</g>'


def letter_e():
    def speckled(place, row, column):
        at = add(CORNER, times(ACROSS, column), times(UP, row))
        speckles = "".join(face(add(at, times(ACROSS, x / 5), times(UP, y / 5)), times(ACROSS, 0.2), times(UP, 0.2))
                           for x, y in SPECKLES[(row + column) % 2])
        return f'<g class="block" style="--i:{place}">{block(at)}<path d="{speckles}" fill="#18b3a5"/></g>'

    # The lowest row first and left to right, which is also back to front in this view.
    places = [(row, column) for row, columns in enumerate(ROWS) for column in range(columns)]
    return "".join(speckled(place, *where) for place, where in enumerate(places))


def letter_v():
    x, y = 412, 177
    engraved = f'stroke="{ENGRAVED}" stroke-linecap="round" stroke-linejoin="round"'
    return (
        '<g class="ribbon"><path d="M496 20H440L384 156H440Z" fill="#e0668c"/>'
        '<path d="M477 20H459L403 156H421Z" fill="#a83358"/></g>'
        f'<g class="ribbon late"><path d="M328 20H384L440 156H384Z" fill="{BLUSH}"/>'
        f'<path d="M347 20H365L421 156H403Z" fill="{BONE}"/></g>'
        f'<g class="medal"><rect x="396" y="136" width="32" height="14" rx="5" fill="{BRASS}"/><g class="coin">'
        f'<circle cx="{x}" cy="{y + 3}" r="39" fill="{BRASS}"/><circle cx="{x}" cy="{y}" r="39" fill="url(#coin)"/>'
        f'<circle cx="{x}" cy="{y}" r="29" fill="none" stroke="{BRASS}" stroke-width="3.5"/>'
        f'<path class="one" d="M403 168L414 160V195M404 195H424" fill="none" {engraved} stroke-width="7.5"/>'
        f'<path class="flag" d="M403 160V196M403 162Q412 156 418 162T430 162V178Q424 184 418 178T403 178Z" '
        f'fill="{ENGRAVED}" {engraved} stroke-width="5" opacity="0"/></g></g>'
    )


def letter_i():
    return (
        '<g class="jump"><g class="pencil">'
        f'<path d="M512 50V30A16 16 0 0 1 528 14H552A16 16 0 0 1 568 30V50Z" fill="{BLUSH}"/>'
        '<path d="M520 46V31A9 9 0 0 1 527 22V46Z" fill="#ffd3de"/>'
        f'<path d="M510 46H570V68H510Z" fill="{COBALT}"/>'
        f'<path d="M510 52H570V55H510ZM510 60H570V63H510Z" fill="{LIGHT.cobalt}"/>'
        f'<path d="M512 68H531V166H512Z" fill="#c4f8d9"/><path d="M531 68H551V166H531Z" fill="{MINT}"/>'
        '<path d="M551 68H568V166H551Z" fill="#3fbf7f"/>'
        '<path d="M512 166Q521.5 156 531 166Q541 156 551 166Q559.5 156 568 166L546 212Q540 222 534 212Z" fill="#ffe9cc"/>'
        '<path d="M528.3 200H551.7L546 212Q540 222 534 212Z" fill="#17181b"/></g></g>'
    )


def letter_n():
    packets = "".join(f'<rect class="packet" style="--i:{place}" x="-8" y="-8" width="16" height="16" rx="3" '
                      f'fill="{SIGNAL}" opacity="0"/>' for place in range(3))
    nodes = "".join(f'<g class="node" style="--i:{place}"><circle cx="{x}" cy="{y}" r="30" fill="url(#node)"/>'
                    f'<circle cx="{x}" cy="{y}" r="10" fill="#101a4a"/></g>' for place, (x, y) in enumerate(NODES))
    route = "M" + "L".join(f"{x} {y}" for x, y in NODES)
    return (f'<path class="link" pathLength="1" d="{route}" fill="none" stroke="url(#link)" stroke-width="34" '
            f'stroke-linejoin="round" stroke-linecap="round"/>{packets}{nodes}')


def letters():
    """All five, 792 by 232. The V and the I come last: the medal and the pencil hang over their neighbours."""
    return letter_k() + letter_e() + letter_n() + letter_v() + letter_i()


def motion(start, stay, turns, rounds):
    """How the letters move on the site: they build themselves up, idle, and react to the roles.

    The first of the `turns` roles comes up at `start`. Each stays for `stay` seconds, and they come round
    `rounds` times. To the first the medal and the nodes react, to the second the caret and the blocks, to
    the third the pencil and again the blocks.
    """
    cycle = stay * turns
    # The first role comes up while the letters are still on their way.
    ready = 1.4

    def idle(name, length):
        return f"{name} {length}s ease-in-out {start + ready}s {int(cycle * rounds / length)}"

    def react(name, turn, late="0s"):
        return f"{name} {cycle}s ease-in-out calc({start + turn * stay}s + {late}) {rounds}"

    def moves(name, length, *steps):
        return frames(name, length, *((at, f"transform:{to}") for at, to in steps))

    def leans(name, length, *steps):
        return moves(name, length, *((at, f"rotate({by}deg)") for at, by in steps))

    def shows(name, before, after):
        """One side of the coin. It gives way to the other when the coin is edge-on."""
        there, back = ready + 0.16, stay + 0.16
        return frames(name, cycle, *((at, f"opacity:{seen}") for at, seen in [
            (0, before), (there - 0.01, before), (there + 0.01, after), (back - 0.01, after), (back + 0.01, before), (cycle, before)]))

    return (
        ".caret,.ribbon,.medal,.coin,.jump,.pencil,.node{transform-box:fill-box;transform-origin:50% 50%}"
        ".caret,.pencil{transform-origin:50% 100%}.ribbon,.medal{transform-origin:50% 0}",

        f".caret{{animation:grow .64s {SETTLE} backwards,{idle('blink', 2.9)}}}",
        f".bracket{{animation:slide .62s {OVER} .14s backwards}}",
        f".key{{animation:{react('press', 1)}}}",
        "@keyframes grow{from{transform:scaleY(0)}}@keyframes slide{from{transform:translateX(90px);opacity:0}}",
        moves("blink", 2.9, (0, "none"), (0.26, "scaleY(.72)"), (0.52, "none")),
        moves("press", cycle, (0, "none"), (0.15, "translate(12px,-9.5px)"), (0.3, "none"),
              (0.43, "none"), (0.58, "translate(12px,-9.5px)"), (0.73, "none")),

        f".block{{animation:fall .62s calc(.22s + var(--i)*.046s) backwards,{react('hop', 1, 'var(--i)*.045s')}}}",
        "@keyframes fall{0%{transform:translateY(-260px);opacity:0;animation-timing-function:ease-in}18%{opacity:1}"
        "45%{transform:none;animation-timing-function:ease-out}62%{transform:translateY(-46px);animation-timing-function:ease-in}"
        "80%{transform:none;animation-timing-function:ease-out}90%{transform:translateY(-10px);animation-timing-function:ease-in}}",
        moves("hop", cycle, (0, "none"), (0.23, "translateY(-30px)"), (0.46, "none"),
              (stay, "none"), (stay + 0.23, "translateY(-30px)"), (stay + 0.46, "none")),

        f".ribbon{{animation:grow .62s {SETTLE} .42s backwards}}.late{{animation-delay:.54s}}",
        f".medal{{animation:land .9s .76s backwards,{idle('swing', 3.5)}}}",
        f".coin{{animation:{react('flip', 0)}}}.one{{animation:{react('one', 0)}}}.flag{{animation:{react('flag', 0)}}}",
        "@keyframes land{0%{transform:scale(0) rotate(-70deg)}35%{transform:scale(1.2) rotate(14deg)}"
        "60%{transform:scale(.94) rotate(-7deg)}80%{transform:scale(1.03) rotate(3deg)}}",
        leans("swing", 3.5, (0, 0), (0.65, 7), (1.3, -6), (1.95, 4), (2.6, 0)),
        moves("flip", cycle, *((at, f"scaleX({by})") for at, by in
                               [(ready, 1), (ready + 0.16, 0), (ready + 0.42, 1), (stay, 1), (stay + 0.16, 0), (stay + 0.42, 1)])),
        shows("one", 1, 0), shows("flag", 0, 1),

        f".pencil{{animation:drop .82s {OVER} .56s backwards,{idle('wag', 2.8)}}}.jump{{animation:{react('jump', 2)}}}",
        "@keyframes drop{0%{transform:translateY(-420px) rotate(-200deg);opacity:0}12%{opacity:1}}",
        leans("wag", 2.8, (0, 0), (0.38, 5), (0.75, -4), (1.13, 3), (1.5, 0)),
        moves("jump", cycle, (0, "none"), (0.38, "translateY(-70px) rotate(180deg)"), (0.76, "rotate(360deg)"), (cycle, "rotate(360deg)")),

        ".link{stroke-dasharray:1;animation:trace .62s ease-in-out .8s backwards}@keyframes trace{from{stroke-dashoffset:1}}",
        f".node{{animation:pop .46s {OVER} calc(.72s + var(--i)*.17s) backwards,{react('pulse', 0, f'{ready}s + var(--i)*.11s')}}}",
        f".packet{{animation:send 3s ease-in-out calc({start + ready}s + var(--i)*1s) {int(cycle * rounds / 3) - 1}}}",
        "@keyframes pop{from{transform:scale(0)}}",
        moves("pulse", cycle, (0, "none"), (0.21, "scale(1.32)"), (0.42, "none")),
        frames("send", 3, *((second, f"transform:translate({x}px,{y}px);opacity:{int(second in (1, 2))}") for second, (x, y) in enumerate(NODES))),
    )
