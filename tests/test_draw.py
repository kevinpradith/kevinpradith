"""What has to hold whatever the site and the calendar say."""

import copy
import datetime
import pathlib
import re
import unittest
import xml.etree.ElementTree as ET
from types import SimpleNamespace
from unittest import mock

from draw import facts, numbers, year
from draw.__main__ import build
from draw.canvas import fit, width

HOME = (pathlib.Path(__file__).parent / "home.html").read_text()
HREF = re.compile(r'(?:href="|url\()#([^")]+)')


def calendar(count_of):
    """A year of days from a Sunday on, with the number that `count_of` gives for the place of each."""
    first = datetime.date(2025, 12, 21)
    days = [(first + datetime.timedelta(days=place), count_of(place)) for place in range(367)]
    return SimpleNamespace(total=sum(count for _, count in days), days=days)


class TheSite(unittest.TestCase):
    def test_what_it_says_is_found(self):
        self.assertEqual(facts.read(HOME), {
            "roles": ["div", "spy"],
            "status": "open for work",
            "numbers": [{"value": "2", "label": "projects", "detail": "1 live"}, {"value": "#7", "label": "world", "detail": ""}],
            "certificates": [{"name": "Tester (T)", "issuer": "A & B", "date": "Dec 2026", "proof": "https://example.com/t"},
                             {"name": "Helper", "issuer": "C", "date": "Aug 2026", "proof": ""}],
            "groups": [{"name": "Web", "projects": [{"title": "One & two", "note": ""}, {"title": "Three", "note": "1st place"}]}],
            "seeking": "Say what you need.",
            "email": "me@example.com",
        })

    def test_a_part_that_is_gone_is_an_error_and_not_an_empty_picture(self):
        for part in 'id="projects"', 'id="certifications"', 'data-lower=""', 'aria-label="Introduction"', "<p>Say what you need.</p>":
            with self.subTest(part), self.assertRaises(LookupError):
                facts.read(HOME.replace(part, ""))

    def test_a_link_that_leads_elsewhere_is_reported(self):
        def visit(url):
            if url.endswith("/gone"):
                raise OSError("HTTP Error 404: Not Found")
            return url.replace("/old", "/new"), b""

        page = """[one](https://kevinpradith.cv/fine) [two](https://kevinpradith.cv/old) <a href="https://kevinpradith.cv/gone">
            <a href="https://kevinpradith.cv/fine#part"> [not ours](https://example.com/old)"""
        with mock.patch.object(facts, "visit", visit):
            self.assertEqual(list(facts.astray(page)), [
                "https://kevinpradith.cv/gone does not answer: HTTP Error 404: Not Found",
                "https://kevinpradith.cv/old leads to https://kevinpradith.cv/new",
            ])


class ThePictures(unittest.TestCase):
    said = facts.kept()

    def check(self, files):
        pictures = {name: text for name, text in files.items() if name.endswith(".svg")}
        self.assertEqual(len(pictures), 20)
        for name, svg in pictures.items():
            with self.subTest(name):
                ids = [element.get("id") for element in ET.fromstring(svg).iter() if element.get("id")]
                self.assertEqual(len(ids), len(set(ids)), "an id is there twice")
                self.assertLessEqual(set(HREF.findall(svg)), set(ids), "something refers to what is not there")
                # An <img> loads nothing from elsewhere, and words in a font would look different on every machine.
                self.assertNotRegex(svg.replace('xmlns="http://www.w3.org/2000/svg"', ""), r"https?:|<text|<image|@import|nan|inf\b")

    def test_a_usual_year(self):
        files = build(self.said, calendar(lambda place: place % 40))
        self.check(files)
        self.assertNotIn("$", files["README.md"])
        self.assertEqual(files["README.md"].count("<img alt="), 5)

    def test_a_year_without_anything(self):
        self.check(build(self.said, calendar(lambda place: 0)))

    def test_a_year_with_very_much(self):
        self.check(build(self.said, calendar(lambda place: place * 30)))

    def test_words_from_the_site_cannot_break_out(self):
        said = copy.deepcopy(self.said)
        said["groups"][0]["projects"][0]["title"] = "A & B's 'C'"
        self.check(build(said, calendar(lambda place: 1)))

    def test_the_mark_of_an_honor_may_have_capitals(self):
        for mark in "Win", "NASA", "#88", "50%":
            with self.subTest(mark):
                said = copy.deepcopy(self.said)
                said["numbers"][3]["value"] = mark
                self.check(build(said, calendar(lambda place: 1)))

    def test_a_certificate_links_to_its_proof_only_when_there_is_one(self):
        said = copy.deepcopy(self.said)
        said["certificates"] = [{"name": "One [x](y)", "issuer": "A & B", "date": "Dec 2026", "proof": "https://example.com/one"},
                                {"name": "Two", "issuer": "C", "date": "Aug 2026", "proof": ""}]
        self.assertIn(r"""
- **One \[x\](y)**, A \& B, Dec 2026: [verify](https://example.com/one)
- **Two**, C, Aug 2026
""", build(said, calendar(lambda place: 1))["README.md"])

    def test_a_letter_that_was_never_drawn_is_an_error(self):
        said = copy.deepcopy(self.said)
        said["groups"][0]["projects"][0]["title"] = "\u6f22"
        with self.assertRaisesRegex(LookupError, "tools/letters.py"):
            build(said, calendar(lambda place: 1))


class TheMeasures(unittest.TestCase):
    def test_words_get_smaller_only_when_they_must(self):
        self.assertEqual(fit("short", 21, "500", 400), 21)
        long = "a title that is far too long for the row it stands in"
        self.assertAlmostEqual(width(long, fit(long, 21, "500", 200), "500"), 200)

    def test_a_detail_takes_a_second_line_only_when_it_must(self):
        self.assertEqual(numbers.split("", 100), [])
        self.assertEqual(numbers.split("One \u00b7 two", 100), ["One \u00b7 two"])
        self.assertEqual(numbers.split("A long one \u00b7 and one more", 100), ["A long one", "and one more"])

    def test_no_stack_is_higher_than_it_may_be(self):
        for most in 1, 12, 13, 116, 700, 99_999:
            with self.subTest(most):
                worth = year.worth(SimpleNamespace(days=[(None, 0), (None, most)]))
                self.assertLessEqual(-(-most // worth), year.MOST)


if __name__ == "__main__":
    unittest.main()
