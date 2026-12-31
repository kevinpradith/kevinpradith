"""Draws the pictures of the README and writes the README around them.

    GITHUB_TOKEN=$(gh auth token) python3 -m draw
"""

import hashlib
import json
import os
import pathlib
import re
import sys
from html import escape
from string import Template

from . import contact, facts, hero, numbers, projects, year
from .canvas import DARK, LIGHT, NARROW, WIDE

ROOT = pathlib.Path(__file__).parent.parent
PAGE = pathlib.Path(__file__).parent / "page.md"
PICTURES = {"hero": hero, "numbers": numbers, "projects": projects, "year": year, "contact": contact}

SERVED = "https://raw.githubusercontent.com/kevinpradith/kevinpradith/main/assets/"
# From this width of the screen on there is room for the wide pictures. Below it, the narrow ones are at most this wide.
ROOMY, MOST = 1200, 440


def markup(addresses, alt):
    """One picture for each theme and size. NOTES.md says why the wide one comes first in both themes."""
    sources = []
    for theme in DARK, LIGHT:
        scheme = f"(prefers-color-scheme: {theme.name})"
        sources += [f'<source media="(min-width: {ROOMY}px) and {scheme}" srcset="{addresses[theme, WIDE]}">',
                    f'<source media="{scheme}" srcset="{addresses[theme, NARROW]}" width="{MOST}">']
    fallback = f'<img alt="{escape(alt)}" src="{addresses[LIGHT, WIDE]}" width="{WIDE.width}">'
    return "\n".join(["<picture>", *sources, fallback, "</picture>"])


def listed(certificates):
    """The certificates as lines of a list, each with its proof where there is one."""
    lines = []
    for one in certificates:
        # A mark of Markdown in a word from the site is only a letter.
        name, issuer, date = (re.sub(r"([\\`*_\[\]<>&])", r"\\\1", text) for text in (one.name, one.issuer, one.date))
        lines.append(f"- **{name}**, {issuer}, {date}" + (f": [verify]({one.proof})" if one.proof else ""))
    return "\n".join(lines)


def build(said, calendar):
    """Every file this writes, with what goes into it."""
    files, places = {"draw/facts.json": json.dumps(said, ensure_ascii=False, indent=2) + "\n"}, {}
    known = facts.spaced(said)
    known.year = calendar
    for name, picture in PICTURES.items():
        addresses = {}
        for theme in DARK, LIGHT:
            for size in WIDE, NARROW:
                file, svg = f"{name}-{theme.name}-{size.name}.svg", str(picture.draw(known, theme, size))
                files[f"assets/{file}"] = svg
                # A changed picture gets a new address, so that nobody is shown the one from before.
                addresses[theme, size] = f"{SERVED}{file}?v={hashlib.sha256(svg.encode()).hexdigest()[:8]}"
        places[name] = markup(addresses, picture.alt(known))
    files["README.md"] = Template(PAGE.read_text()).substitute(places, certificates=listed(known.certificates))
    return files


def main():
    calendar = facts.year(os.environ["GITHUB_TOKEN"])
    try:
        files = build(facts.read(facts.fetch(facts.SITE)), calendar)
        trouble = list(facts.astray(files["README.md"]))
    except (OSError, LookupError, ValueError) as error:
        # The site is down, or it says something this cannot find or draw. What it said last will do for today.
        files, trouble = build(facts.kept(), calendar), [f"Drawn from draw/facts.json, not from the site: {error}"]
    for name, text in files.items():
        path = ROOT / name
        path.parent.mkdir(exist_ok=True)
        path.write_text(text)
    if trouble:
        sys.exit("\n".join(trouble))


if __name__ == "__main__":
    main()
