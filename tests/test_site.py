import sys
import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from xml.etree import ElementTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import build_site as site
from ipe_web_kit import journal, languages


class Tags(HTMLParser):
    def __init__(self, html):
        super().__init__(); self.tags_seen=[]; self.feed(html)
    def handle_starttag(self, tag, attrs): self.tags_seen.append((tag, dict(attrs)))


class SiteTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.files=site.expected_files()

    def test_all_12_languages_have_five_pages_and_language_alternates(self):
        self.assertEqual(len(languages.SUPPORTED),12)
        for lang in languages.SUPPORTED:
            self.assertEqual(site.copy_for(lang)["brand"], "꾹꾹 땅굴" if lang=="ko" else "Deepaw")
            for route in site.PAGES:
                path=site.route(lang,route)[1:]+"index.html"
                tags=Tags(self.files[path].decode())
                html=dict((attrs.get("lang"),attrs) for tag,attrs in tags.tags_seen if tag=="html")
                self.assertIn(lang,html)
                self.assertTrue(any(tag=="h1" for tag,_ in tags.tags_seen))
                alternates={attrs.get("hreflang") for tag,attrs in tags.tags_seen if tag=="link" and attrs.get("rel")=="alternate"}
                self.assertEqual(alternates,set(languages.SUPPORTED)|{"x-default"})

    def test_journal_requires_all_translations_and_iris_review(self):
        draft={lang:{"url":f"https://example.test/{lang}/journal/first/","title":"title","summary":"summary","alt":"alt","body":["body"]} for lang in languages.SUPPORTED}
        self.assertFalse(journal.is_publishable(draft))
        for edition in draft.values(): edition.update(copy_review="iris",copy_review_date="2026-12-05")
        self.assertTrue(journal.is_publishable(draft))
        self.assertIn("journal/index.html",self.files)

    def test_policy_routes_and_domain_artifacts(self):
        self.assertEqual(self.files["CNAME"],b"deepaw.ipe.rest\n")
        self.assertIn(b"GitHub Pages",self.files["privacy/index.html"])
        self.assertIn(b"Apple Game Center",self.files["privacy/index.html"])
        self.assertIn(b"Google Play Games",self.files["privacy/index.html"])
        self.assertIn(b"iCloud",self.files["privacy/index.html"])
        self.assertNotIn(b"no ads or purchases",self.files["terms/index.html"])
        for lang in languages.SUPPORTED:
            for page in ("privacy", "terms"):
                html=self.files[site.route(lang,page)[1:]+"index.html"]
                self.assertIn(b"ipe.haven@gmail.com",html)
                self.assertGreaterEqual(html.count(b"<h2>"),4)
        xml=ElementTree.fromstring(self.files["sitemap.xml"])
        root=Path(__file__).resolve().parents[1]
        published={slug:json.loads((root/"content/journal"/slug).read_text())["editions"] for slug in (root/"content/journal").glob("*.json")}
        self.assertEqual(len(list(xml)),12*(len(site.PAGES)+len(journal.publishable(published))))


if __name__=="__main__": unittest.main()
