import sys
import json
import hashlib
import re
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


def meta_content(html, name=None, prop=None):
    tags=Tags(html)
    for tag, attrs in tags.tags_seen:
        if tag != "meta": continue
        if name is not None and attrs.get("name") == name: return attrs.get("content")
        if prop is not None and attrs.get("property") == prop: return attrs.get("content")
    return None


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


    def test_non_english_home_descriptions_are_translated(self):
        en_html=self.files["index.html"].decode()
        en_meta=meta_content(en_html,name="description")
        en_og=meta_content(en_html,prop="og:description")
        self.assertTrue(en_meta and en_og)
        for lang in languages.SUPPORTED:
            if lang=="en": continue
            html=self.files[site.route(lang)[1:]+"index.html"].decode()
            self.assertNotEqual(meta_content(html,name="description"),en_meta,lang)
            self.assertNotEqual(meta_content(html,prop="og:description"),en_og,lang)
            self.assertNotIn(en_meta,html,lang)
            # 첫 화면 설명(hero <p>)도 영어 원문과 달라야 한다
            self.assertNotIn(site.COPY["en"]["desc"],html,lang)

    def test_icon_cache_busting_matches_each_file_sha256(self):
        for icon in ("favicon-32.png","apple-touch-icon.png"):
            path=Path(__file__).resolve().parents[1]/"public/assets"/icon
            sha=hashlib.sha256(path.read_bytes()).hexdigest()[:12]
            for lang in languages.SUPPORTED:
                for page in site.PAGES:
                    html=self.files[site.route(lang,page)[1:]+"index.html"].decode()
                    self.assertIn(f"/assets/{icon}?v={sha}",html,icon)

    def test_404_exists_noindex_home_link_and_not_in_sitemap(self):
        self.assertIn("404.html",self.files)
        html=self.files["404.html"].decode()
        self.assertIn('content="noindex"',html)
        self.assertIn('href="/"',html)
        xml=ElementTree.fromstring(self.files["sitemap.xml"])
        locs={el.text for el in xml.iter("{http://www.sitemaps.org/schemas/sitemap/0.9}loc")}
        self.assertFalse(any((loc or "").endswith("/404.html") for loc in locs))
        self.assertNotIn(b"404.html",self.files["sitemap.xml"])

    def test_all_languages_show_effective_date_and_android_backup(self):
        for lang in languages.SUPPORTED:
            for page in ("privacy","terms"):
                html=self.files[site.route(lang,page)[1:]+"index.html"].decode()
                self.assertIn("2026",html,(lang,page))
                self.assertRegex(html,r"2026[-년 年/]|2026",(lang,page))
            privacy=self.files[site.route(lang,"privacy")[1:]+"index.html"].decode()
            self.assertIn("Android",privacy,lang)
            self.assertRegex(privacy,r"[Bb]ackup|バックアップ|백업|備份|sauvegarde|Sicherung|cadangan|สำรองข้อมูล|sao lưu|sütun|copia|yedek",lang)

    def test_legal_sources_no_longer_carry_unused_body_copy(self):
        root=Path(__file__).resolve().parents[1]
        legal=json.loads((root/"content/legal.json").read_text())
        for lang in languages.SUPPORTED:
            self.assertNotIn("privacy_body",legal[lang])
            self.assertNotIn("terms_body",legal[lang])
        source=(root/"scripts/build_site.py").read_text()
        self.assertNotIn("privacy_body",source)
        self.assertNotIn("terms_body",source)


if __name__=="__main__": unittest.main()
