"""What the pictures say. All of it is read from kevinpradith.cv and from GitHub, so nothing is typed twice."""

import datetime
import json
import pathlib
import re
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from types import SimpleNamespace

SITE = "https://kevinpradith.cv/"
LOGIN = "kevinpradith"

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "source", "track", "wbr"}
CALENDAR = """query($login: String!) { user(login: $login) { contributionsCollection { contributionCalendar {
    totalContributions weeks { contributionDays { date contributionCount } } } } } }"""


class Node:
    """An element of a page, with the elements and texts in it in their order."""

    def __init__(self, tag, attributes=()):
        self.tag, self.attributes, self.inside = tag, dict(attributes), []

    @property
    def elements(self):
        return [child for child in self.inside if isinstance(child, Node)]

    def all(self, tag, **wanted):
        """Every element below this one with that tag and those attributes. data_slug stands for data-slug."""
        wanted = {name.replace("_", "-"): value for name, value in wanted.items()}
        for child in self.elements:
            if child.tag == tag and wanted.items() <= child.attributes.items():
                yield child
            yield from child.all(tag, **wanted)

    def one(self, tag, **wanted):
        found = next(self.all(tag, **wanted), None)
        if found is None:
            raise LookupError(f"{SITE} has no <{tag}> {wanted or ''} in its <{self.tag}> any more")
        return found

    @property
    def texts(self):
        """The pieces of text in it that are not hidden from a screen reader."""
        for child in self.inside:
            if isinstance(child, str):
                yield child
            elif child.attributes.get("aria-hidden") != "true":
                yield from child.texts

    @property
    def text(self):
        return " ".join("".join(self.texts).split())


class Page(HTMLParser):
    """A page as a tree of nodes."""

    def __init__(self, html):
        super().__init__()
        self.root = Node("page")
        self.open = [self.root]
        self.feed(html)

    def handle_starttag(self, tag, attributes):
        node = Node(tag, attributes)
        self.open[-1].inside.append(node)
        if tag not in VOID:
            self.open.append(node)

    def handle_startendtag(self, tag, attributes):
        self.open[-1].inside.append(Node(tag, attributes))

    def handle_endtag(self, tag):
        if any(node.tag == tag for node in self.open[1:]):
            while self.open.pop().tag != tag:
                pass

    def handle_data(self, data):
        self.open[-1].inside.append(data)


def read(html):
    """What the home page says, as plain data."""
    page = Page(html).root
    hero = page.one("section", aria_label="Introduction")
    projects, about, certifications, contact = (
        page.one("section", id=name) for name in ("projects", "about", "certifications", "contact"))

    def number(item):
        value, label, *detail = (part.text.strip(", ") for part in item.elements)
        return {"value": value, "label": label.lower(), "detail": "".join(detail)}

    def project(item):
        title, *note = item.texts
        return {"title": title, "note": "".join(note)}

    def certificate(item):
        issuer, date = item.one("p").text.split("\u00b7")
        proof = next((link.attributes["href"] for link in item.all("a") if link.attributes.get("href", "").startswith("https:")), "")
        return {"name": item.one("h3").text, "issuer": issuer.strip(), "date": date.strip(), "proof": proof}

    said = {
        "roles": ["".join(word.texts) for word in hero.all("span", data_lower="")],
        "status": hero.one("a", href="/services").text,
        "numbers": [number(item) for item in list(about.all("ul"))[-1].all("li")],
        "certificates": [certificate(item) for item in certifications.all("li")],
        "groups": [{"name": box.one("h3").text, "projects": [project(item) for item in box.one("ul").all("li")]}
                   for box in projects.all("div") if any(child.tag == "h3" for child in box.elements)],
        "seeking": contact.one("p").text,
        "email": next(link.attributes["href"].removeprefix("mailto:") for link in contact.all("a") if link.attributes.get("href", "").startswith("mailto:")),
    }
    empty = [name for name, value in said.items() if not value]
    if empty:
        raise LookupError(f"{SITE} no longer says its {', '.join(empty)} where this looks for them")
    return said


def kept():
    """What the home page said the last time it could be read."""
    return json.loads((pathlib.Path(__file__).parent / "facts.json").read_text())


def spaced(said):
    """The same with attributes instead of keys."""
    return json.loads(json.dumps(said), object_hook=lambda item: SimpleNamespace(**item))


def visit(url, body=None, **headers):
    """Where an address leads and what it answers there. A bad moment of the network gets two more tries."""
    request = urllib.request.Request(url, body, {"User-Agent": "profile-readme", **headers})
    for pause in 5, 20, None:
        try:
            with urllib.request.urlopen(request, timeout=30) as answer:
                return answer.url, answer.read()
        except OSError:
            if pause is None:
                raise
            time.sleep(pause)


def fetch(url, body=None, **headers):
    """The text at an address."""
    return visit(url, body, **headers)[1].decode()


def astray(text):
    """The links into the site that lead to another page than they say, or to none, each with what is wrong."""
    for url in sorted({urllib.parse.urldefrag(link).url for link in re.findall(rf'{re.escape(SITE)}[^\s)"]*', text)}):
        try:
            end, _ = visit(url)
        except OSError as error:
            yield f"{url} does not answer: {error}"
        else:
            if end != url:
                yield f"{url} leads to {end}"


def year(token):
    """The contributions of the last year: how many, and for each day its date and its number."""
    body = json.dumps({"query": CALENDAR, "variables": {"login": LOGIN}}).encode()
    answer = json.loads(fetch("https://api.github.com/graphql", body, Authorization=f"Bearer {token}"))
    if answer.get("errors"):
        raise LookupError(f"GitHub: {answer['errors'][0]['message']}")
    calendar = answer["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    return SimpleNamespace(
        total=calendar["totalContributions"],
        days=[(datetime.date.fromisoformat(day["date"]), day["contributionCount"])
              for week in calendar["weeks"] for day in week["contributionDays"]],
    )
