"""Generate the macOS desktop pieces used by the profile README.

Three windows share one palette and one window chrome:

  hero    an animated zsh session
  finder  one Finder window cycling projects, certifications and awards
  graph   a year of contributions

Each is drawn light and dark, and each of those wide and narrow. GitHub gives a
README about 830 px on a desktop and 290 px on a phone, where a window made for
a desktop shrinks until nobody can read it. So the narrow ones are laid out for
that width instead of scaled down to it.

Window metrics follow macOS: 14pt traffic lights on 24pt centres, a 28pt title
bar on the terminal, a unified toolbar on Finder and a 180pt sidebar.

Monospace families disagree on advance width (SF Mono 0.600em, Menlo
0.602em, Cascadia Mono 0.586em, Consolas 0.550em), so terminal lines are
pinned with textLength and lengthAdjust="spacingAndGlyphs". That keeps the
typing clip and the cursor aligned everywhere, and scales glyphs a couple of
percent rather than opening gaps between them.

    GITHUB_TOKEN="$(gh auth token)" python3 assets/build.py
"""

import html
import json
import math
import os
import pathlib
import re
import textwrap
import urllib.request
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

HERE = pathlib.Path(__file__).parent
USER = "kevinpradith"


def fetch(url):
    """Both endpoints answer without a token. GITHUB_TOKEN only raises the
    rate limit, which is what the scheduled workflow uses."""
    headers = {"User-Agent": USER}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode()


# Finder shows a language tag as a coloured dot, using GitHub's own colours.
LANG_TINT = {"TypeScript": "#3178c6", "JavaScript": "#f1e05a", "HTML": "#e34c26",
             "CSS": "#663399", "Python": "#3572a5", "PowerShell": "#5391fe",
             "Shell": "#89e051", "Go": "#00add8", "Rust": "#dea584", "C": "#555555"}


def projects_rows(limit=7):
    """Every public repo except this profile one, newest push first."""
    repos = json.loads(fetch(f"https://api.github.com/users/{USER}/repos?per_page=100"))
    keep = [r for r in repos if r["name"] != USER and not r["fork"]]
    keep.sort(key=lambda r: r["pushed_at"], reverse=True)
    rows = []
    for r in keep[:limit]:
        kb = r["size"]
        size = f"{kb / 1024:.1f} MB" if kb >= 1024 else f"{kb} KB"
        when = datetime.strptime(r["pushed_at"], "%Y-%m-%dT%H:%M:%SZ")
        lang = r["language"] or "Other"
        rows.append((r["name"], when.strftime("%b %-d, %Y at %H:%M"), size,
                     (lang, LANG_TINT.get(lang, "#8a8a8e"))))
    rows.sort(key=lambda row: row[0])
    return rows


def prose(items):
    """The desc text reads a list out loud, so join it the way a sentence does."""
    items = list(items)
    if len(items) < 2:
        return items[0] if items else ""
    return ", ".join(items[:-1]) + " and " + items[-1]


def contribution_year():
    """The calendar GitHub draws on the profile, read back as one string a week.

    Sunday first, "_" for a day the calendar does not carry. Returns the
    total, the first Sunday, and the weeks.
    """
    page = fetch(f"https://github.com/users/{USER}/contributions")
    days = {}
    for cell in re.findall(r"<td[^>]*ContributionCalendar-day[^>]*>", page):
        d = re.search(r'data-date="([^"]+)"', cell)
        lvl = re.search(r'data-level="(\d+)"', cell)
        if d and lvl:
            days[d.group(1)] = lvl.group(1)
    if not days:
        raise SystemExit("contribution calendar came back empty, GitHub markup changed")
    total = int(re.search(r"([\d,]+)\s+contributions?\s+in", page).group(1).replace(",", ""))
    start = date.fromisoformat(min(days))
    last = date.fromisoformat(max(days))
    weeks = []
    while start + timedelta(days=7 * len(weeks)) <= last:
        first = start + timedelta(days=7 * len(weeks))
        weeks.append("".join(days.get((first + timedelta(days=i)).isoformat(), "_") for i in range(7)))
    return total, start, weeks


@dataclass(frozen=True)
class Canvas:
    """How wide a window is, the air around it that its shadow falls in, and the padding inside."""

    suffix: str     # what the file name adds
    w: int
    air: int
    pad: int
    drop: int       # how far the shadow falls
    blur: int


# The air is set here and not in the README, so two wide windows stand 68 apart.
WIDE = Canvas("", 900, 34, 34, 9, 13)
NARROW = Canvas("-narrow", 364, 10, 14, 3, 4)
PHI = 1.618

RADIUS, FRADIUS = 16, 26   # Tahoe rounds hard, and rounds windows with a toolbar harder
LIGHTS = [("#ed6a5f", "#e24b41"), ("#f6be50", "#e1a73e"), ("#61c555", "#2dac2f")]
LIGHT_R, LIGHT_X, LIGHT_STEP = 7, 26, 24   # Tahoe grew the window controls and the gaps between them

# The macOS built-in text styles, straight off the Human Interface Guidelines.
# Headline is what a window title uses, Body a list row, Subheadline a column
# header, Caption a toolbar label.
HEADLINE, BODY, SUBHEAD, CAPTION = 13, 13, 11, 10

LIGHT = dict(body="#ffffff", bar="#ececec", side="#f2f2f2", alt="#fafafa",
             edge="#c9c9c9", hair="#dcdcde", title="#1d1d1f", text="#1d1d1f",
             dim="#6e6e73", key="#0071e3", sel="#0071e3", shadow=0.22, rim=0.5,
             empty="#ebedf0", scale=["#9be9a8", "#40c463", "#30a14e", "#216e39"])
DARK = dict(body="#1e1e1e", bar="#333336", side="#252527", alt="#232325",
            edge="#ffffff", hair="#3a3a3d", title="#f5f5f7", text="#f2f2f2",
            dim="#98989d", key="#4aa8ff", sel="#0a84ff", shadow=0.55, rim=0.14,
            empty="#2b2b2e", scale=["#0e4429", "#006d32", "#26a641", "#39d353"])
THEMES = (("light", LIGHT), ("dark", DARK))

UI = ('font-family: "SF Pro Text", -apple-system, BlinkMacSystemFont, '
      '"Helvetica Neue", "Segoe UI", Arial, sans-serif;')
MONO = ('font-family: "SF Mono", SFMono-Regular, ui-monospace, Menlo, Monaco, '
        '"Cascadia Mono", "DejaVu Sans Mono", "Liberation Mono", "Courier New", monospace;')


def proxy(p, x, y, s=15):
    """The proxy icon a document window carries to the left of its title."""
    return folder(x, y, s, p["key"])


def chrome(p, c, h, bar, radius=RADIUS, bar_x0=0):
    """Shadowed rounded window, clipped so the bar and sidebar keep the corners."""
    ox = oy = c.air
    w = c.w
    head = (f'<defs><clipPath id="win"><rect x="{ox}" y="{oy}" width="{w}" height="{h}" rx="{radius}"/></clipPath>'
            f'<filter id="sh" x="-30%" y="-30%" width="160%" height="160%">'
            f'<feDropShadow dx="0" dy="{c.drop}" stdDeviation="{c.blur}" flood-color="#000000" flood-opacity="{p["shadow"]}"/>'
            f'</filter>'
            f'<linearGradient id="spec" x1="0" y1="{oy}" x2="0" y2="{oy + 40}" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="#ffffff" stop-opacity="0.16"/>'
            f'<stop offset="1" stop-color="#ffffff" stop-opacity="0"/>'
            f'</linearGradient></defs>'
            f'<g filter="url(#sh)"><rect x="{ox}" y="{oy}" width="{w}" height="{h}" rx="{radius}" fill="{p["body"]}"/></g>'
            f'<g clip-path="url(#win)"><rect x="{ox + bar_x0}" y="{oy}" width="{w - bar_x0}" height="{bar}" fill="{p["bar"]}"/>')
    dots = "".join(f'<circle cx="{ox + LIGHT_X + n * LIGHT_STEP}" cy="{oy + 26 if bar > 40 else oy + bar / 2}" '
                   f'r="{LIGHT_R}" fill="{f}" stroke="{s}" stroke-width="0.5"/>'
                   for n, (f, s) in enumerate(LIGHTS))
    # the window rim, then the specular edge Liquid Glass carries, fading out of
    # the top corners rather than stopping dead at them
    tail = (f'</g>{dots}'
            f'<rect x="{ox + 0.5}" y="{oy + 0.5}" width="{w - 1}" height="{h - 1}" rx="{radius}" '
            f'fill="none" stroke="{p["edge"]}" stroke-opacity="{p["rim"]}" stroke-width="1"/>'
            f'<rect x="{ox + 0.5}" y="{oy + 0.5}" width="{w - 1}" height="{h - 1}" rx="{radius}" '
            f'fill="none" stroke="url(#spec)" stroke-width="1"/>')
    return head, tail


def document(c, h, title, desc, style, body):
    """The SVG around a drawing. A visitor who asked for less motion gets the `.still` copy."""
    w, h = c.w + c.air * 2, h + c.air * 2
    return f'''<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t d">
<title id="t">{html.escape(title)}</title>
<desc id="d">{html.escape(desc)}</desc>
<style>
{style}
.still {{ display: none; }}
@media (prefers-reduced-motion: reduce) {{
  .moving {{ display: none; }}
  .still {{ display: inline; }}
}}
</style>
{body}
</svg>
'''


# --------------------------------------------------------------------------
# terminal
# --------------------------------------------------------------------------

TBAR, PAD_TOP = 28, 21
FS, LH, CW = 13, 20, 7.8        # SF Mono, near Terminal's own 12pt default, 0.6em advance
CHAR_S, ENTER_S, OUT_S, BLANK_S = 0.045, 0.2, 0.14, 0.07   # the whole session in about seven seconds
START_S, BLINK_S = 0.3, 0.53
PROMPT = "kevin@pradith ~ % "   # zsh with PROMPT='%n@%m %1~ %# '

# Everything that can change by itself is read when the picture is drawn, so
# nothing on screen can go stale.
NOW = datetime.now(ZoneInfo("Asia/Jakarta"))
PROJECTS = projects_rows()
PROJECT_NAMES = [r[0] for r in PROJECTS]

WHO = ("Kevin Praditiansyah, web penetration tester and front-end developer",
       "cyber security intern at NashTa Group")
PRINCIPLES = ("files stay on your machine.",
              "no upload, no telemetry, no build step.",
              "a report a developer can act on, not a severity number.")
FOCUS = "authorization, SSRF, exposed configuration."
FREELANCE = "pentests, websites, UI/UX design and IoT: kevinpradith.cv/services"
STACK = ("typescript", "next.js", "react", "go", "python", "powershell", "burp", "docker", "k8s")

SESSION = [
    ("whoami", "out", WHO),
    ("cat .principles", "out", PRINCIPLES),
    ("ls ~/projects", "key", ["    ".join(PROJECT_NAMES)]),
    ("security --focus", "out", [FOCUS]),
    ("cat .stack", "out", ["  ".join(STACK)]),
    ("cat .freelance", "out", [FREELANCE]),
]


def script(cols):
    """The session as one (kind, text) a line, wrapped where the window ends."""
    lines = [("dim", f"Last login: {NOW.strftime('%a %b %e %H:%M:%S')} on ttys001")]
    for command, kind, answers in SESSION:
        lines += [("gap", ""), ("cmd", command)]
        for answer in answers:
            lines += [(kind, part) for part in textwrap.wrap(answer, cols, break_on_hyphens=False)]
    return lines + [("gap", ""), ("cmd", "")]


def schedule(lines):
    """When each line appears and each key is struck, and when the typing is over."""
    t, timed = START_S, []
    for kind, text in lines:
        steps = [t + (i + 1) * CHAR_S for i in range(len(text))] if kind == "cmd" else []
        timed.append((kind, text, t, steps))
        if kind == "gap":
            t += BLANK_S
        elif kind == "cmd":
            t = (steps[-1] if steps else t) + ENTER_S
        else:
            t += OUT_S
    return timed, round(t, 3)


def move(xs, xt, ys, yt, x0, y0, cycle):
    """Merge the cursor's two tracks into one transform.

    Animating x and y moves the rect itself, which the renderer lays out again
    on every step. A translate rides the compositor instead, and one animation
    cannot disagree with itself about where the caret is.
    """
    marks = sorted(set(xt) | set(yt))
    xi = yi = 0
    values, times = [], []
    for t in marks:
        while xi + 1 < len(xt) and xt[xi + 1] <= t:
            xi += 1
        while yi + 1 < len(yt) and yt[yi + 1] <= t:
            yi += 1
        values.append(f"{xs[xi] - x0:.1f} {ys[yi] - y0:.1f}")
        times.append(t)
    return (f'<animateTransform attributeName="transform" type="translate" calcMode="discrete" '
            f'values="{";".join(values)}" '
            f'keyTimes="{";".join(f"{min(t / cycle, 1):.5f}" for t in times)}" '
            f'dur="{cycle}s" fill="freeze"/>')


def anim(attr, values, times, cycle):
    v = ";".join(str(round(x, 2)) if isinstance(x, float) else str(x) for x in values)
    k = ";".join(f"{min(x / cycle, 1):.5f}" for x in times)
    return (f'<animate attributeName="{attr}" calcMode="discrete" values="{v}" '
            f'keyTimes="{k}" dur="{cycle}s" fill="freeze"/>')


def reveal(t0, cycle, fade=0.18):
    """A line arrives on a curve rather than snapping on, ready exactly at t0."""
    times = [0, max(t0 - fade, 0) / cycle, t0 / cycle, 1]
    return (f'<animate attributeName="opacity" calcMode="spline" values="0;0;1;1" '
            f'keyTimes="{";".join(f"{t:.5f}" for t in times)}" '
            f'keySplines="{FADE_EASE};{FADE_EASE};{FADE_EASE}" dur="{cycle}s" fill="freeze"/>')


def mono(x, y, text, fill):
    return (f'<text x="{x:.1f}" y="{y}" class="m" fill="{fill}" xml:space="preserve" '
            f'textLength="{len(text) * CW:.1f}" lengthAdjust="spacingAndGlyphs">'
            f'{html.escape(text)}</text>')


def terminal(p, c):
    """The session types itself once and stays, so nothing leaves while it is being read.

    Without any animation the drawing is the finished session: every line is
    there from the start and the animation only holds it back.
    """
    cols = int((c.w - c.pad * 2) // CW)
    lines, end = schedule(script(cols))
    h = max(round(c.w / PHI), TBAR + PAD_TOP * 2 + len(lines) * LH)
    head, tail = chrome(p, c, h, TBAR)
    top = c.air + TBAR + PAD_TOP
    x, pw = c.air + c.pad, len(PROMPT) * CW
    out, still, clips = [], [], []
    cur_x, cur_xt = [x + pw], [0.0]
    cur_y, cur_yt = [top + 3], [0.0]
    cur_o, cur_ot = [0], [0.0]

    for i, (kind, text, t0, steps) in enumerate(lines):
        y = top + i * LH + 17
        if kind == "gap":
            continue
        if kind == "cmd":
            out.append(f'<g>{mono(x, y, PROMPT, p["dim"])}{reveal(t0, end)}</g>')
            still.append(mono(x, y, PROMPT, p["dim"]))
            if text:
                clips.append(
                    f'<clipPath id="c{i}"><rect x="{x + pw:.1f}" y="{y - 17}" height="{LH}" width="{len(text) * CW:.1f}">'
                    f'{anim("width", [0] + [round((n + 1) * CW, 1) for n in range(len(text))], [0] + steps, end)}'
                    f'</rect></clipPath>')
                out.append(f'<g clip-path="url(#c{i})">{mono(x + pw, y, text, p["text"])}</g>')
                still.append(mono(x + pw, y, text, p["text"]))
            cur_o.append(1)
            cur_ot.append(t0)
            cur_y.append(y - 14)
            cur_yt.append(t0)
            cur_x.append(x + pw)
            cur_xt.append(t0)
            for n, st in enumerate(steps):
                cur_x.append(x + pw + (n + 1) * CW)
                cur_xt.append(st)
            if text:  # the final bare prompt keeps its cursor and blinks instead
                cur_o.append(0)
                cur_ot.append(steps[-1] + ENTER_S * 0.6)
        else:
            fill = p["dim"] if kind == "dim" else (p["key"] if kind == "key" else p["text"])
            out.append(f'<g>{mono(x, y, text, fill)}{reveal(t0, end)}</g>')
            still.append(mono(x, y, text, fill))

    last_y = top + (len(lines) - 1) * LH + 17
    box = f'x="{x + pw:.1f}" y="{last_y - 14}" width="{CW}" height="18" rx="1" fill="{p["text"]}"'
    blink = (f'<animate attributeName="opacity" calcMode="discrete" values="1;0" keyTimes="0;0.5" '
             f'begin="{end}s" dur="{BLINK_S * 2}s" repeatCount="indefinite"/>')
    cursor = (f'<g>{move(cur_x, cur_xt, cur_y, cur_yt, x + pw, last_y - 14, end)}'
              f'<rect {box}>{anim("opacity", cur_o, cur_ot, end)}{blink}</rect></g>')
    still.append(f'<rect {box}/>')

    # Terminal names a window after the login, the working directory, the shell
    # and the grid. It joins them with em dashes; these are middots instead, so
    # the bar reads as one line rather than a row of rules. The narrow window
    # has room for neither the grid nor the icon beside its buttons.
    title, mid, icon = "kevin@pradith \u00b7 ~ \u00b7 zsh", c.air + c.w / 2, ""
    if c is WIDE:
        title += f" \u00b7 {cols}\u00d7{int((h - TBAR - PAD_TOP * 2) // LH)}"
        mid += 10                       # the icon and its gap move the words off centre
        icon = proxy(p, mid - len(title) * 3.2 - 21, c.air + 7)     # 6.4 a letter in SF Pro at 13px

    new = chr(10)
    body = f'''<defs>{"".join(clips)}</defs>
{head}
{icon}
<text class="u" x="{mid}" y="{c.air + 19}" text-anchor="middle" fill="{p["title"]}">{title}</text>
<g class="moving">
{new.join(out)}
{cursor}
</g>
<g class="still">
{new.join(still)}
</g>
{tail}'''
    desc = (f'A macOS terminal window typing out a zsh session. whoami answers "{WHO[0]}" and "{WHO[1]}". '
            f'The principles: {" ".join(PRINCIPLES)} The projects: {prose(PROJECT_NAMES)}. '
            f'The security focus: {FOCUS} The stack: {prose(STACK)}. '
            f'Open for freelance work: {FREELANCE}.')
    return document(c, h, WHO[0], desc, f'''.m {{ {MONO} font-size: {FS}px; }}
.u {{ {UI} font-size: {HEADLINE}px; font-weight: 700; }}''', body)


# --------------------------------------------------------------------------
# finder, drawn to match macOS 26 Tahoe
# --------------------------------------------------------------------------
#
# Tahoe replaced Sequoia's tight window corners with a much larger radius, and
# a window carrying a toolbar rounds harder still, so Finder uses FRADIUS while
# the terminal keeps the smaller radius Terminal.app kept. The sidebar and the
# toolbar are one Liquid Glass layer: the sidebar runs the full height of the
# window, up behind the traffic lights, and the toolbar sits on the same plane
# with no rule under it. Toolbar buttons now always show their grouped capsule
# rather than appearing on hover, and inner radii are concentric with the
# window, so the capsules and the selection pills stay in the same family.

FH, FBAR, SIDE = 344, 68, 180               # 900 / 344 = 2.6163, golden ratio squared
NBAR, TAB = 84, 26                           # the narrow toolbar, with its row of tabs
ROW, HEADER = 24, 24
STRIPE = 8                                  # a list row is a capsule inset from both edges

SIDEBAR = ["AirDrop", "Recents", "Applications",
           "projects", "certifications", "awards"]

# projects keeps the columns Finder shows by default. The other folders swap
# Size for Comments, so nothing on screen is invented: every date, credential
# and placement below is the real one.
# The two folders with no API behind them are typed by hand, so they live in
# assets/data.json and not in this file. Edit that, then rebuild. The rows may
# stand there in any order, the folders below sort them.
HAND_ROWS = json.loads((HERE / "data.json").read_text())


def standing(row):
    """1st before 2nd before 88th, and a result in words after every number."""
    return int(re.match(r"\d*", row[1])[0] or 1_000_000)


# A column is (cell of the row, header, x, anchor) and x counts from the left of
# the list. The rules are the lines between the headers. `sort` names the cell
# the rows are in order of and which way, so the arrow in the header is true.
FOLDERS = {
    "projects": dict(
        icon="folder", sort=(0, "up"), rows=PROJECTS,
        wide=([(0, "Name", 50, "start"), (1, "Date Modified", 300, "start"),
               (2, "Size", 550, "end"), (3, "Tags", 574, "start")], [290, 460, 560]),
        narrow=([(0, "Name", 36, "start"), (3, "Tags", 172, "start"), (1, "Date", 350, "end")], [162, 272])),
    "certifications": dict(
        icon="doc", sort=(2, "down"),
        rows=sorted(HAND_ROWS["certifications"], key=lambda row: datetime.strptime(row[2], "%b %Y"), reverse=True),
        wide=([(0, "Name", 50, "start"), (1, "Kind", 290, "start"),
               (2, "Date Modified", 440, "start"), (3, "Comments", 560, "start")], [280, 430, 550]),
        narrow=([(0, "Name", 36, "start"), (1, "Kind", 172, "start"), (2, "Date", 350, "end")], [162, 288])),
    "awards": dict(
        icon="doc", sort=(1, "up"),
        rows=sorted(HAND_ROWS["awards"], key=standing),
        wide=([(0, "Name", 50, "start"), (1, "Kind", 255, "start"),
               (2, "Date Modified", 360, "start"), (3, "Comments", 460, "start")], [245, 350, 450]),
        narrow=([(0, "Name", 36, "start"), (1, "Kind", 172, "start"), (2, "Date", 350, "end")], [162, 288])),
}

FINDER_LIGHT = dict(body="#ffffff", bar="#f0f0f2", panel="#f6f6f8", alt="#f7f7f8", btn="#e4e4e7",
                    edge="#c9c9cd", hair="#dcdcde", title="#1d1d1f", text="#1d1d1f",
                    dim="#6e6e73", head="#8a8a8e", glyph="#3c3c3f", sel="#0a63fe", seg="#ffffff",
                    shadow=0.22, rim=0.5)
FINDER_DARK = dict(body="#1f1f21", bar="#2a2a2d", panel="#303033", alt="#252528", btn="#3a3a3e",
                   edge="#ffffff", hair="#3a3a3d", title="#f5f5f7", text="#f5f5f7",
                   dim="#98989d", head="#8e8e93", glyph="#d8d8dc", sel="#0a63fe", seg="#5a5a60",
                   shadow=0.55, rim=0.14)
FINDER_THEMES = (("light", FINDER_LIGHT), ("dark", FINDER_DARK))


def folder(x, y, s=16, tint="#4d9dfb"):
    """A Finder folder glyph, drawn on a 16 unit grid and scaled."""
    k = s / 16
    return (f'<g transform="translate({x},{y}) scale({k:.3f})">'
            f'<path d="M0 3.5a2 2 0 0 1 2-2h4l1.6 1.6H14a2 2 0 0 1 2 2V13a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2Z" '
            f'fill="{tint}"/><path d="M0 6h16v7a2 2 0 0 1-2 2H2a2 2 0 0 1-2-2Z" fill="{tint}" '
            f'fill-opacity="0.75"/></g>')


def row_icon(kind, x, y, p):
    """Folder, text document or app icon, each on a 16 unit grid."""
    if kind == "folder":
        return folder(x, y)
    if kind == "doc":
        return (f'<path d="M{x + 2} {y + 1}h7l4 4v10a1 1 0 0 1-1 1H{x + 2}a1 1 0 0 1-1-1V{y + 2}a1 1 0 0 1 1-1Z" '
                f'fill="{p["body"]}" stroke="{p["dim"]}" stroke-width="1.1"/>'
                f'<path d="M{x + 9} {y + 1}v4h4" fill="none" stroke="{p["dim"]}" stroke-width="1.1"/>'
                + "".join(f'<path d="M{x + 4} {y + 7 + n * 2.6}h6.5" stroke="{p["dim"]}" stroke-width="1"/>'
                          for n in range(3)))
    return (f'<rect x="{x + 1}" y="{y + 1}" width="14" height="14" rx="4.4" fill="{p["sel"]}" fill-opacity="0.9"/>'
            f'<circle cx="{x + 8}" cy="{y + 8}" r="2.6" fill="#ffffff"/>')


def side_glyph(name, x, y, tint):
    """Simplified SF Symbols for the sidebar, each on a 16 unit grid."""
    g = {
        "AirDrop": f'<circle cx="{x + 8}" cy="{y + 9}" r="6.5" fill="none" stroke="{tint}" stroke-width="1.5"/>'
                   f'<circle cx="{x + 8}" cy="{y + 9}" r="2.5" fill="{tint}"/>',
        "Recents": f'<circle cx="{x + 8}" cy="{y + 8}" r="7" fill="none" stroke="{tint}" stroke-width="1.5"/>'
                   f'<path d="M{x + 8} {y + 4}v4.5l3 2" fill="none" stroke="{tint}" stroke-width="1.5" stroke-linecap="round"/>',
        "Applications": f'<path d="M{x + 2.5} {y + 13.5}l5.5-11 5.5 11" fill="none" stroke="{tint}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/>'
                        f'<path d="M{x + 5.2} {y + 9.5}h5.6" stroke="{tint}" stroke-width="1.6" stroke-linecap="round"/>',
        "Desktop": f'<rect x="{x + 1}" y="{y + 2}" width="14" height="9.5" rx="1.6" fill="none" stroke="{tint}" stroke-width="1.5"/>'
                   f'<path d="M{x + 5} {y + 14}h6" stroke="{tint}" stroke-width="1.5" stroke-linecap="round"/>',
        "Documents": f'<path d="M{x + 3} {y + 1.5}h6l4 4v9a1.5 1.5 0 0 1-1.5 1.5h-8.5A1.5 1.5 0 0 1 {x + 1.5} {y + 14.5}v-11.5A1.5 1.5 0 0 1 {x + 3} {y + 1.5}Z" '
                     f'fill="none" stroke="{tint}" stroke-width="1.5"/>',
    }
    return g.get(name, f'<path d="M{x + 1} {y + 4.5}h4.6l1.7 2H{x + 15}a1.5 1.5 0 0 1 1.5 1.5v6.5'
                        f'a1.5 1.5 0 0 1-1.5 1.5H{x + 1}a1.5 1.5 0 0 1-1.5-1.5V{y + 6}'
                        f'a1.5 1.5 0 0 1 1.5-1.5Z" fill="none" stroke="{tint}" stroke-width="1.5" '
                        f'stroke-linejoin="round"/>')


def capsule(p, x, y, w, h=28, r=None):
    """Tahoe shows toolbar button groups all the time, and rounds them fully."""
    r = h / 2 if r is None else r
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{p["btn"]}" fill-opacity="0.85"/>'


# Every toolbar symbol is drawn on a 16 unit box except the group control,
# which carries a disclosure chevron beside it.
GLYPH_W = {"group": 24}
GPAD_X = 14            # the gap Tahoe leaves between a symbol and its glass


def tool_glyph(p, kind, x, y):
    """SF Symbols in the toolbar, each drawn around a 16 unit box at x, y."""
    c, sw = p["glyph"], 1.6
    if kind == "list":
        return "".join(f'<circle cx="{x + 2}" cy="{y + 3 + n * 5}" r="1.1" fill="{c}"/>'
                       f'<path d="M{x + 6} {y + 3 + n * 5}h9" stroke="{c}" stroke-width="{sw}" stroke-linecap="round"/>'
                       for n in range(3))
    if kind == "sort":
        return (f'<path d="M{x + 4} {y + 5}l3-3.5 3 3.5" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="M{x + 4} {y + 9}l3 3.5 3-3.5" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')
    if kind == "group":
        # Tahoe stacks two groups, each a rule with a row of three hollow cells
        # under it, and hangs a wide shallow chevron off the right, gapped.
        rows = "".join(
            f'<path d="M{x + 0.8} {y + 2.6 + row * 6}h14.4" stroke="{c}" stroke-width="1.2" stroke-linecap="round"/>'
            + "".join(f'<rect x="{x + 0.8 + col * 5.2}" y="{y + 4.2 + row * 6}" width="4" height="3.4" '
                      f'rx="1.1" fill="none" stroke="{c}" stroke-width="1.1"/>' for col in range(3))
            for row in range(2))
        return rows + (f'<path d="M{x + 18.5} {y + 6.6}l2.75 3.2 2.75-3.2" fill="none" stroke="{c}" '
                       f'stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/>')
    if kind == "share":
        return (f'<path d="M{x + 8} {y + 11}V{y + 1}m0 0-3.5 3.5M{x + 8} {y + 1}l3.5 3.5" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
                f'<path d="M{x + 3} {y + 7}H{x + 1.5}v7.5h13V{y + 7}H{x + 13}" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>')
    if kind == "tag":
        return (f'<path d="M{x + 1.5} {y + 2.5}h6.5l6.5 6.5-6.5 6-6.5-6.5Z" fill="none" stroke="{c}" stroke-width="{sw}" stroke-linejoin="round"/>'
                f'<circle cx="{x + 5}" cy="{y + 6}" r="1.4" fill="{c}"/>')
    if kind == "icons":
        return "".join(f'<rect x="{x + 1 + col * 7}" y="{y + 1 + row * 7}" width="5.5" height="5.5" rx="1.6" '
                       f'fill="{c}"/>' for row in range(2) for col in range(2))
    if kind == "columns":
        return "".join(f'<rect x="{x + 1 + n * 5}" y="{y + 1}" width="3.4" height="13" rx="1.2" fill="{c}"/>'
                       for n in range(3))
    if kind == "gallery":
        return (f'<rect x="{x + 1}" y="{y + 1}" width="14" height="9" rx="1.8" fill="{c}"/>'
                + "".join(f'<rect x="{x + 1 + n * 5}" y="{y + 12}" width="3.4" height="3" rx="1" fill="{c}"/>'
                          for n in range(3)))
    if kind == "more":
        # the Action button is three bare dots on the glass, Tahoe rings nothing
        return "".join(f'<circle cx="{x + 3 + n * 5}" cy="{y + 8}" r="1.6" fill="{c}"/>' for n in range(3))
    return (f'<circle cx="{x + 7}" cy="{y + 7}" r="5.5" fill="none" stroke="{c}" stroke-width="{sw}"/>'
            f'<path d="M{x + 11} {y + 11}l4 4" stroke="{c}" stroke-width="{sw}" stroke-linecap="round"/>')


DWELL = 4.0                      # seconds each folder stays selected
KEYS = list(FOLDERS)
CYCLE = DWELL * len(KEYS)


# SwiftUI's smooth spring settles without overshoot, so movement decelerates
# hard and stops, while a cross dissolve wants a symmetric curve. Neither list
# may end in a semicolon: Chrome drops the whole animation if it does.
FADE_EASE = "0.4 0 0.2 1"        # symmetric, for opacity
MOVE_EASE = "0.32 0.72 0 1"      # spring-like, for anything that travels
FADE, SLIDE, DRIFT = 0.36, 0.5, 6.0


def keyframes(attr, values, times, splines, dur, extra=""):
    v = ";".join(str(x) for x in values)
    k = ";".join(f"{t:.5f}" for t in times)
    s = ";".join(splines)
    return (f'<{"animateTransform" if attr == "translate" else "animate"} '
            f'attributeName="{"transform" if attr == "translate" else attr}"'
            f'{" type=\"translate\"" if attr == "translate" else ""} calcMode="spline" '
            f'values="{v}" keyTimes="{k}" keySplines="{s}" dur="{dur}s" '
            f'repeatCount="indefinite"{extra}/>')


def show(i):
    """Pane i holds its slot, then cross dissolves with the pane taking over."""
    if i == 0:
        values, times = [1, 1, 0, 0, 1], [0, (DWELL - FADE) / CYCLE, DWELL / CYCLE,
                                          (CYCLE - FADE) / CYCLE, 1]
    else:
        a, b = i * DWELL, (i + 1) * DWELL
        values, times = [0, 0, 1, 1, 0, 0], [0, (a - FADE) / CYCLE, a / CYCLE,
                                             (b - FADE) / CYCLE, b / CYCLE, 1]
    return keyframes("opacity", values, times, [FADE_EASE] * (len(values) - 1), CYCLE)


def settle(i):
    """The listing arrives from DRIFT below and settles as it fades in."""
    down, home = f"0 {DRIFT}", "0 0"
    if i == 0:
        values = [home, home, down, home]
        times = [0, DWELL / CYCLE, (CYCLE - FADE) / CYCLE, 1]
    else:
        a, b = i * DWELL, (i + 1) * DWELL
        values = [down, down, home, home, down]
        times = [0, (a - FADE) / CYCLE, a / CYCLE, b / CYCLE, 1]
    return keyframes("translate", values, times, [MOVE_EASE] * (len(values) - 1), CYCLE)


def pill_track(stops):
    """One selection pill for the whole window, sliding from folder to folder.

    It travels on a transform rather than on its own x and y, so the browser
    moves a composited layer instead of laying the rect out again on every
    frame, and it leaves on MOVE_EASE, the curve a SwiftUI smooth spring
    settles along.
    """
    (hx, hy), values, times = stops[0], [], []
    for i, (x, y) in enumerate(stops):
        values += [f"{x - hx:g} {y - hy:g}"] * 2
        times += [i * DWELL / CYCLE, ((i + 1) * DWELL - SLIDE) / CYCLE]
    values.append("0 0")
    times.append(1.0)
    return keyframes("translate", values, times, [MOVE_EASE] * (len(values) - 1), CYCLE)


def cycled(parts, mover=None):
    """Wrap one fragment per folder so exactly one shows at a time."""
    out = ['<g class="moving">']
    for i, part in enumerate(parts):
        extra = mover(i) if mover else ""
        out.append(f'<g opacity="{1 if i == 0 else 0}">{show(i)}<g>{extra}{part}</g></g>')
    out.append(f'</g><g class="still">{parts[0]}</g>')
    return "".join(out)


def listing(p, key, layout, x, y, w):
    """The column headers and rows of one folder, in a list w wide that starts at x, y."""
    spec = FOLDERS[key]
    columns, rules = spec[layout]
    sorted_by, way = spec["sort"]
    names_at = columns[0][2]
    out = [f'<path d="M{x + at} {y + 6}v{HEADER - 12}" stroke="{p["hair"]}" stroke-width="1"/>' for at in rules]

    for n, (cell, label, at, anchor) in enumerate(columns):
        weight = ""
        if cell == sorted_by:
            # the arrow ends its column, and a label that ends there too makes room
            weight = ' font-weight="700"'
            edge = x + (rules[n] if n < len(rules) else w) - 18
            at -= 14 if anchor == "end" else 0
            tip = f"{y + 14}l3.5-4 3.5 4" if way == "up" else f"{y + 10}l3.5 4 3.5-4"
            out.append(f'<path d="M{edge} {tip}" fill="none" stroke="{p["dim"]}" '
                       f'stroke-width="1.4" stroke-linecap="round" stroke-linejoin="round"/>')
        out.append(f'<text class="s" x="{x + at}" y="{y + 17}" text-anchor="{anchor}"{weight} '
                   f'fill="{p["dim"]}">{label}</text>')

    for n, cells in enumerate(spec["rows"]):
        ry = y + HEADER + n * ROW
        if n % 2:
            out.append(f'<rect x="{x + STRIPE}" y="{ry}" width="{w - STRIPE * 2}" '
                       f'height="{ROW}" rx="6" fill="{p["alt"]}"/>')
        if spec["icon"] == "folder" and layout == "wide":
            out.append(f'<path d="M{x + 14} {ry + 8}l4 4-4 4" fill="none" stroke="{p["dim"]}" stroke-width="1.5" '
                       f'stroke-linecap="round" stroke-linejoin="round"/>')
        out.append(row_icon(spec["icon"], x + names_at - 24, ry + 4, p))
        for cell, _, at, anchor in columns:
            value, fill = cells[cell], p["dim"] if cell else p["text"]
            if isinstance(value, tuple):      # a Finder tag: coloured dot plus name
                value, tint = value
                out.append(f'<circle cx="{x + at + 4}" cy="{ry + 12}" r="4.5" fill="{tint}"/>')
                at += 16
            if layout == "narrow":            # no room for the hour, and Finder hides an extension by default
                value = value.split(" at ")[0].removesuffix(".pdf")
            out.append(f'<text class="{"d" if cell else "b"}" x="{x + at}" y="{ry + 16}" text-anchor="{anchor}" '
                       f'fill="{fill}">{html.escape(value)}</text>')
    return "".join(out)


def finder_document(c, h, body):
    """What the wide and the narrow window share: their words for a screen reader and their type sizes."""
    holds = ". ".join(f"{key} holds " + prose(
        row[0] if key == "projects" else f"{row[0]} ({row[1]}, {row[2]})" for row in FOLDERS[key]["rows"]) for key in KEYS)
    desc = (f"A macOS Tahoe Finder window in list view. The selection slides from one folder to the next every "
            f"{DWELL:.0f} seconds and the listing cross dissolves with it. {holds}.")
    return document(c, h, f"A Finder window walking through {prose(KEYS)}", desc, f'''.w {{ {UI} font-size: {HEADLINE}px; font-weight: 700; }}
.b {{ {UI} font-size: {BODY}px; }}
.d {{ {UI} font-size: {BODY if c is WIDE else BODY - 1}px; }}
.s {{ {UI} font-size: {SUBHEAD}px; font-weight: 500; }}
.c {{ {UI} font-size: {CAPTION}px; }}''', "".join(body))


def finder(p, c):
    """One window whose selection walks the folders, a folder every DWELL seconds."""
    return finder_wide(p, c) if c is WIDE else finder_narrow(p, c)


def finder_narrow(p, c):
    """The window with its sidebar hidden: the folders are tabs under the toolbar."""
    ox = oy = c.air
    h = NBAR + HEADER + ROW * max(len(FOLDERS[key]["rows"]) for key in KEYS) + 10
    head, tail = chrome(p, c, h, NBAR, FRADIUS)
    gy, ty = oy + 11, oy + 50
    step = (c.w - 20) / len(KEYS)

    def tab(key, fill):
        return (f'<text class="d" x="{ox + 10 + (KEYS.index(key) + 0.5) * step:.1f}" y="{ty + 17}" '
                f'text-anchor="middle" fill="{fill}">{key}</text>')

    pill = f'<rect x="{ox + 12}" y="{ty + 2}" width="{step - 4:.1f}" height="{TAB - 4}" rx="{TAB / 2 - 2}" fill="{p["seg"]}"/>'
    body = [head,
            capsule(p, ox + 10, ty, c.w - 20, TAB),
            f'<g class="moving">{pill_track([(n * step, 0) for n in range(len(KEYS))])}{pill}</g>',
            f'<g class="still">{pill}</g>',
            *(tab(key, p["dim"]) for key in KEYS),
            cycled([tab(key, p["title"]) for key in KEYS]),
            f'<path d="M{ox} {oy + NBAR + HEADER}h{c.w}" stroke="{p["hair"]}" stroke-width="1"/>',
            cycled([listing(p, key, "narrow", ox, oy + NBAR, c.w) for key in KEYS], settle),
            tail,
            cycled([f'<text class="w" x="{ox + 98}" y="{gy + 20}" fill="{p["title"]}">{key}</text>' for key in KEYS])]
    gx = ox + c.w - 12
    for name in ("search", "tag", "share"):
        gx -= 42
        body += [capsule(p, gx, gy, 38, 30), tool_glyph(p, name, gx + 11, gy + 7)]
    return finder_document(c, h, body)


def finder_wide(p, c):
    """The whole window: the sidebar runs edge to edge, corner to corner, and the
    toolbar glass covers only the content half, so the window controls sit on the
    sidebar."""
    ox = oy = c.air
    cx = ox + SIDE
    head, tail = chrome(p, c, FH, FBAR, FRADIUS, bar_x0=SIDE)
    body = [head]
    body.append(f'<rect x="{ox}" y="{oy}" width="{SIDE}" height="{FH}" fill="{p["panel"]}"/>')
    body.append(f'<path d="M{cx + 0.5} {oy}v{FH}" stroke="{p["hair"]}" stroke-width="1"/>')

    py = oy + FBAR
    body.append(f'<text class="s" x="{ox + 20}" y="{py + 6}" fill="{p["head"]}">Favourites</text>')

    def row_y(item):
        return py + 16 + SIDEBAR.index(item) * 28

    def side_row(item, glyph, text):
        return (side_glyph(item, ox + 20, row_y(item) + 5, glyph)
                + f'<text class="b" x="{ox + 46}" y="{row_y(item) + 17}" fill="{text}">{item}</text>')

    # the selection is one pill that travels, rather than six that blink
    pill = (f'<rect x="{ox + 8}" y="{row_y(KEYS[0])}" width="{SIDE - 16}" height="26" '
            f'rx="8" fill="{p["sel"]}"/>')
    body.append(f'<g class="moving">{pill_track([(0, row_y(key)) for key in KEYS])}{pill}</g>')
    body.append(f'<g class="still">{pill}</g>')
    body += [side_row(item, p["glyph"], p["text"]) for item in SIDEBAR]

    body.append(f'<path d="M{cx} {oy + FBAR + HEADER}h{c.w - SIDE}" stroke="{p["hair"]}" stroke-width="1"/>')
    body.append(cycled([side_row(key, "#ffffff", "#ffffff") for key in KEYS]))
    body.append(cycled([listing(p, key, "wide", cx, py, c.w - SIDE) for key in KEYS], settle))
    body.append(tail)

    # toolbar, above the clip so the glyphs stay crisp. Tahoe keeps the button
    # groups on permanent glass and writes the group name underneath.
    gy, cap_y = oy + 12, oy + 58
    body += [capsule(p, cx + 12, gy, 66, 30),
             f'<path d="M{cx + 33} {gy + 9}l-5 6 5 6" fill="none" stroke="{p["glyph"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
             f'<path d="M{cx + 45.5} {gy + 6}v18" stroke="{p["hair"]}" stroke-width="1"/>',
             f'<path d="M{cx + 58} {gy + 9}l5 6-5 6" fill="none" stroke="{p["glyph"]}" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"/>',
             f'<text class="c" x="{cx + 45}" y="{cap_y}" text-anchor="middle" fill="{p["dim"]}">Back/Forward</text>',
             cycled([f'<text class="w" x="{cx + 132}" y="{gy + 20}" fill="{p["title"]}">{key}</text>' for key in KEYS])]

    # the view switcher carries four modes on one piece of glass, list selected
    groups = [(("icons", "list", "columns", "gallery"), "View"), (("group",), "Group"),
              (("share",), "Share"), (("tag",), "Edit Tags"), (("more",), "Action"),
              (("search",), "Search")]
    gx = ox + c.w - 16
    for names, caption in reversed(groups):
        # the glass is cut to fit its symbols, so every group keeps the same
        # 14 point breathing room whether it holds one symbol or four, and the
        # wider group control does not end up squeezed against its own edges
        run = 30 * (len(names) - 1) + GLYPH_W.get(names[-1], 16)
        w = run + GPAD_X * 2
        gx -= w
        body.append(capsule(p, gx, gy, w, 30))
        x0 = gx + GPAD_X
        for n, name in enumerate(names):
            if name == "list":
                body.append(f'<rect x="{x0 + n * 30 - 6}" y="{gy + 3}" width="28" height="24" rx="7" '
                            f'fill="{p["seg"]}"/>')
            body.append(tool_glyph(p, name, x0 + n * 30, gy + 7))
        body.append(f'<text class="c" x="{gx + w / 2}" y="{cap_y}" text-anchor="middle" fill="{p["dim"]}">{caption}</text>')
        gx -= 8
    return finder_document(c, FH, body)


# --------------------------------------------------------------------------
# contributions
# --------------------------------------------------------------------------
#
# GitHub draws its own calendar on the profile page and a README cannot restyle
# it, so this is the same data as a Tahoe panel: a glass title bar over the
# grid, cells carrying the concentric radius the windows use, and a specular
# sweep crossing once a cycle the way Liquid Glass catches light. The levels
# are read live, so the panel says what GitHub says on the day it is built.

GTOTAL, GSTART, WEEKS = contribution_year()

GBAR, GHEAD = 28, 26                 # the title bar, then the month names above a row of weeks
REVEAL, GFADE = 0.03, 0.5            # a column every 30ms, each fading in over 500ms
SWEEP, SWEEP_IN = 7.0, 1.7           # then a specular pass every 7s, crossing in 1.7s


def graph(p, c):
    """The year in one row of weeks, or in two where one would leave a day four pixels wide."""
    bands, gutter, gap, foot, small = (1, 34, 3.2, 55, 11) if c is WIDE else (2, 28, 2.2, 42, 12)
    per = math.ceil(len(WEEKS) / bands)
    ox = oy = c.air
    gx = ox + c.pad + gutter
    grid_w = c.w - c.pad * 2 - gutter
    step = (grid_w + gap) / per
    cell = step - gap
    radius = round(cell * 0.294, 1)
    grid_h = 7 * step - gap
    tops = [oy + GBAR + GHEAD + n * (grid_h + GHEAD) for n in range(bands)]
    h = round(GBAR + bands * (GHEAD + grid_h) + foot)
    head, tail = chrome(p, c, h, GBAR)
    fill_in = round(0.4 + len(WEEKS) * REVEAL + GFADE, 2)   # the year draws once, then stays

    def label(x, y, text, anchor="start"):
        return f'<text class="g" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}" fill="{p["dim"]}">{text}</text>'

    def day(x, y, fill=""):
        paint = f' fill="{fill}"' if fill else ""
        return f'<rect x="{x:.1f}" y="{y:.1f}" width="{cell:.2f}" height="{cell:.2f}" rx="{radius}"{paint}/>'

    body = [head, f'<path d="M{ox} {oy + GBAR}h{c.w}" stroke="{p["hair"]}" stroke-width="1"/>']
    for top in tops:
        body += [label(ox + c.pad, top + row * step + cell - 2, name) for row, name in ((1, "Mon"), (3, "Wed"), (5, "Fri"))]

    # a month label above the first column that opens a new month, as GitHub does
    seen = GSTART.month
    cells, still, tiles = [], [], []
    for i, week in enumerate(WEEKS):
        band, column = divmod(i, per)
        x, top = gx + column * step, tops[band]
        first = GSTART + timedelta(days=7 * i)
        if first.month != seen:
            seen = first.month
            body.append(label(x, top - 9, first.strftime("%b")))
        days = [(top + row * step, int(lvl)) for row, lvl in enumerate(week) if lvl != "_"]
        drawn = "".join(day(x, y, ([p["empty"]] + p["scale"])[lvl]) for y, lvl in days)
        tiles += [day(x, y) for y, _ in days]
        still.append(drawn)
        t = 0.4 + i * REVEAL
        cells.append(f'<g>{drawn}<animate attributeName="opacity" calcMode="spline" '
                     f'values="0;0;1;1" keyTimes="0;{t / fill_in:.5f};{(t + GFADE) / fill_in:.5f};1" '
                     f'keySplines="{FADE_EASE};{FADE_EASE};{FADE_EASE}" dur="{fill_in}s" fill="freeze"/></g>')
    body.append(f'<g class="moving">{"".join(cells)}</g><g class="still">{"".join(still)}</g>')

    # the year holds, and the only thing that repeats is the specular pass, a
    # slow highlight crossing the finished grid the way light crosses glass
    # the highlight travels on a transform, so the band is one composited layer
    # sliding across rather than a rect whose geometry is rebuilt every frame
    travel = grid_w + 290
    body.append(f'<g class="moving" clip-path="url(#tiles)"><g transform="skewX(-14)">'
                f'<rect x="{gx - 220:.0f}" y="{tops[0]:.1f}" width="96" height="{tops[-1] - tops[0] + grid_h:.1f}" fill="url(#sweep)">'
                f'<animateTransform attributeName="transform" type="translate" '
                f'values="0 0;{travel:.0f} 0;{travel:.0f} 0" '
                f'keyTimes="0;{SWEEP_IN / SWEEP:.5f};1" calcMode="spline" keySplines="{FADE_EASE};0 0 1 1" '
                f'begin="{fill_in}s" dur="{SWEEP}s" repeatCount="indefinite"/></rect></g></g>')

    # the narrow window has no room for the whole sentence, and its title says the rest
    ly = tops[-1] + grid_h + 24
    total = f"{GTOTAL:,} contributions in the last year"
    body.append(label(gx, ly, total) if c is WIDE else label(ox + c.pad, ly, f"{GTOTAL:,} in the last year"))
    lx = ox + c.w - c.pad - 5 * step - 34
    body.append(label(lx - 8, ly, "Less", "end"))
    body += [day(lx + n * step, ly - 10, fill) for n, fill in enumerate([p["empty"]] + p["scale"])]
    body.append(label(lx + 5 * step + 6, ly, "More"))
    body.append(tail)
    body.append(f'<text class="u" x="{ox + c.w / 2}" y="{oy + 19}" text-anchor="middle" fill="{p["title"]}">contributions</text>')

    # the calendar pads the current week out to Saturday, and those days carry
    # no data-date, so count only as far as the last real day or the label
    # claims a year ending days from now
    span = 7 * (len(WEEKS) - 1) + len(WEEKS[-1].rstrip("_")) - 1
    end = (GSTART + timedelta(days=span)).strftime("%d %B %Y")
    defs = f'''<defs>
<clipPath id="tiles">{"".join(tiles)}</clipPath>
<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0">
<stop offset="0" stop-color="#ffffff" stop-opacity="0"/>
<stop offset="0.5" stop-color="#ffffff" stop-opacity="0.18"/>
<stop offset="1" stop-color="#ffffff" stop-opacity="0"/>
</linearGradient>
</defs>
'''
    desc = (f"The GitHub contribution calendar for the year ending {end}, {GTOTAL:,} contributions in all, "
            f"drawn as a macOS panel. The weeks fill in from left to right.")
    return document(c, h, total, desc, f'''.u {{ {UI} font-size: {HEADLINE}px; font-weight: 700; }}
.g {{ {UI} font-size: {small}px; }}''', defs + "".join(body))


def check():
    """What the drawings rely on, checked on every build so a bad edit fails here
    rather than shipping a window that reads wrong."""
    assert prose([]) == ""
    assert prose(["qr.in"]) == "qr.in"
    assert prose(["a", "b"]) == "a and b"
    assert prose(["a", "b", "c"]) == "a, b and c"
    for cols in (43, 106):
        assert all(len(PROMPT) * (kind == "cmd") + len(text) <= cols for kind, text in script(cols)), "a line leaves the terminal"
    for key, spec in FOLDERS.items():
        assert len(spec["rows"]) <= (FH - FBAR - HEADER) // ROW, f"{key} has more rows than its window"


def sound(svg):
    """A browser drops an animation with a wrong list without a word, so every list is measured."""
    for el in ET.fromstring(svg).iter():
        if "keyTimes" not in el.attrib:
            continue
        times = [float(t) for t in el.get("keyTimes").split(";")]
        assert times[0] == 0 and times == sorted(times) and times[-1] <= 1, f"keyTimes out of order: {times}"
        assert len(times) == len(el.get("values").split(";")), "keyTimes and values differ in number"
        if el.get("calcMode") == "spline":
            assert times[-1] == 1, "a spline has to end at exactly 1"
            assert len(el.get("keySplines").split(";")) == len(times) - 1, "one spline too many or too few"
    return svg


if __name__ == "__main__":
    check()
    drawings = {f"{name}-{theme}{canvas.suffix}.svg": sound(draw(palette, canvas))
                for name, draw, themes in (("hero", terminal, THEMES), ("finder", finder, FINDER_THEMES), ("graph", graph, THEMES))
                for theme, palette in themes
                for canvas in (WIDE, NARROW)}
    # nothing is written until everything could be drawn, so a failure leaves yesterday's files alone
    for name, svg in drawings.items():
        (HERE / name).write_text(svg)
        print(name)
