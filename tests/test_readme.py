"""Offline checks for the GitHub profile. Run with python -B -m unittest discover -s tests."""

import re
import unittest
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

ROOT = Path(__file__).resolve().parents[1]
README = (ROOT / "README.md").read_text(encoding="utf-8")


class ProfileMarkup(HTMLParser):
    """Collect the inline HTML used alongside Markdown links."""

    def __init__(self):
        super().__init__()
        self.images = []
        self.sources = []
        self.links = []

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)
        if tag == "img":
            self.images.append(attributes)
        elif tag == "source":
            self.sources.append(attributes)
        elif tag == "a":
            self.links.append(attributes.get("href", ""))


class ProfileTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.page = ProfileMarkup()
        cls.page.feed(README)
        cls.page.close()
        cls.links = cls.page.links + re.findall(r"(?<!!)\[[^]]+\]\(([^)]+)\)", README)

    def test_identity_and_specialty(self):
        for phrase in ("Nguyễn Văn Hiếu", "Odoo 19", "HR", "payroll", "recruitment"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.casefold(), README.casefold())

    def test_contact_links_are_unique(self):
        for link in ("mailto:nvanhieuk13@gmail.com", "https://www.nekovibecoder.site/"):
            with self.subTest(link=link):
                self.assertEqual(self.links.count(link), 1)

    def test_projects_and_live_demo_are_linked(self):
        # The repository's technical name really is spelled "Viusalizer".
        for repo in ("OdooAccessViusalizer", "OdooDataQualitySuiteAddons", "nicoquote"):
            with self.subTest(repo=repo):
                self.assertIn(f"https://github.com/nicodolas/{repo}", self.links)
        self.assertIn("https://nicoquote.vercel.app/api/quotes/random", self.links)

    def test_quote_preview_on_mobile_and_desktop(self):
        api = "https://nicoquote.vercel.app/api/quotes/random/image"
        mobile = [
            source["srcset"] for source in self.page.sources
            if "max-width" in source.get("media", "")
        ]
        defaults = [image["src"] for image in self.page.images]
        widths = []
        for paths in (mobile, defaults):
            urls = [url for url in paths if url.partition("?")[0] == api]
            self.assertEqual(len(urls), 1)
            widths.append(int(parse_qs(urlsplit(urls[0]).query)["width"][0]))
        self.assertLess(widths[0], widths[1])

    def test_image_descriptions_and_local_files(self):
        paths = [source["srcset"] for source in self.page.sources]
        for image in self.page.images:
            self.assertTrue(image.get("alt", "").strip(), image)
            paths.append(image["src"])
        for alt, path in re.findall(r"!\[([^]]*)\]\(([^)]+)\)", README):
            self.assertTrue(alt.strip(), path)
            paths.append(path)
        self.assertIn("assets/dusk.svg", paths)
        for path in paths:
            with self.subTest(path=path):
                url = urlsplit(path)
                if url.scheme:
                    self.assertEqual(url.scheme, "https")
                    continue
                svg = ET.parse(ROOT / path).getroot()
                self.assertEqual(svg.tag, "{http://www.w3.org/2000/svg}svg")
                self.assertIn("viewBox", svg.attrib)

    def test_contribution_map_has_both_themes(self):
        defaults = [image["src"] for image in self.page.images]
        dark = [
            source["srcset"] for source in self.page.sources
            if source.get("media") == "(prefers-color-scheme: dark)"
        ]
        self.assertIn("profile-3d-contrib/profile-season.svg", defaults)
        self.assertIn("profile-3d-contrib/profile-night-view.svg", dark)

    def test_markup_is_intact(self):
        for tag in ("picture", "details", "summary", "a"):
            with self.subTest(tag=tag):
                openings = re.findall(rf"<{tag}\b", README)
                self.assertEqual(len(openings), README.count(f"</{tag}>"))
        self.assertNotRegex(README, r"(?m)^(<<<<<<<|=======|>>>>>>>)")
        for link in self.links:
            self.assertTrue(link.startswith(("https://", "mailto:")), link)


if __name__ == "__main__":
    unittest.main()
