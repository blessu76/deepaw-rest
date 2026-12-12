import sys
import json
import hashlib
import re
import unittest
from html import unescape as html_unescape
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

    # 각 언어의 개인정보처리방침에는 Android 진행 데이터가 Google 계정 백업에
    # 포함될 수 있다는 문장이 그대로 있어야 한다. 이 조각이 사라지면 실패한다.
    ANDROID_BACKUP_PHRASES = {
        "en":"included in a Google account backup",
        "ko":"Google 계정 백업에 포함될 수 있습니다",
        "ja":"Google アカウントのバックアップに含まれる場合があります",
        "zh-Hant":"包含在 Google 帳戶備份中",
        "es":"incluirse en una copia de seguridad de la cuenta de Google",
        "pt-BR":"incluído em um backup da conta Google",
        "fr":"incluse dans une sauvegarde du compte Google",
        "de":"in einer Sicherung des Google-Kontos enthalten sein",
        "id":"disertakan dalam cadangan Akun Google",
        "th":"รวมอยู่ในการสำรองข้อมูลบัญชี Google",
        "vi":"đưa vào bản sao lưu tài khoản Google",
        "tr":"Google hesabı yedeğine dahil edilebilir",
    }

    def test_all_languages_show_effective_date_and_android_backup(self):
        self.assertEqual(set(self.ANDROID_BACKUP_PHRASES),set(languages.SUPPORTED))
        for lang in languages.SUPPORTED:
            for page in ("privacy","terms"):
                html=self.files[site.route(lang,page)[1:]+"index.html"].decode()
                self.assertIn('class="effective"',html,(lang,page))
                self.assertIn("2026",html,(lang,page))
            privacy=self.files[site.route(lang,"privacy")[1:]+"index.html"].decode()
            self.assertIn("Android",privacy,lang)
            # 백업 문장 자체를 검사한다 — 이 조각이 빠지면 실패한다.
            self.assertIn(html_unescape(self.ANDROID_BACKUP_PHRASES[lang]),html_unescape(privacy),lang)

    def test_legal_pages_render_every_source_section(self):
        root=Path(__file__).resolve().parents[1]
        legal=json.loads((root/"content/legal.json").read_text())
        for lang in languages.SUPPORTED:
            self.assertNotIn("privacy_body",legal[lang])
            self.assertNotIn("terms_body",legal[lang])
            for page in ("privacy","terms"):
                html=html_unescape(self.files[site.route(lang,page)[1:]+"index.html"].decode())
                self.assertTrue(legal[lang][page],(lang,page))
                for heading,_ in legal[lang][page]:
                    self.assertIn(heading,html,(lang,page,heading))
        source=(root/"scripts/build_site.py").read_text()
        self.assertNotIn("privacy_body",source)
        self.assertNotIn("terms_body",source)

    def test_home_title_never_repeats_brand(self):
        for lang in languages.SUPPORTED:
            html=self.files[site.route(lang)[1:]+"index.html"].decode()
            title=re.search(r"<title>(.*?)</title>",html).group(1)
            og=meta_content(html,prop="og:title")
            self.assertNotEqual(title,"Deepaw · Deepaw",lang)
            self.assertEqual(og,title,lang)
            # 이름은 제목에 한 번만 나온다 (brand 가 "Deepaw" 인 언어는 "Deepaw" 만)
            if site.copy_for(lang)["brand"]=="Deepaw":
                self.assertEqual(title,"Deepaw",lang)
            else:
                self.assertEqual(title,site.copy_for(lang)["brand"]+" · Deepaw",lang)

    def test_home_facts_cards_are_localized(self):
        en_facts=site.COPY["en"]["facts"]
        en_layers=site.COPY["en"]["layers"]
        # 영어 원문 카드 문구가 그대로 박혀 있으면 안 된다
        for lang in languages.SUPPORTED:
            html=self.files[site.route(lang)[1:]+"index.html"].decode()
            facts=site.copy_for(lang)["facts"]
            layers=site.copy_for(lang)["layers"]
            self.assertIn(f'<li>{facts}</li>',html,lang)
            self.assertIn(f'<li>{layers}</li>',html,lang)
            if lang!="en":
                self.assertNotIn(en_facts,html,lang)
                self.assertNotIn(en_layers,html,lang)
                self.assertNotEqual(facts,en_facts,lang)
                self.assertNotEqual(layers,en_layers,lang)

    def test_home_art_placeholder_uses_localized_label_and_font_free_svg(self):
        self.assertEqual(set(site.ART_ALT),set(languages.SUPPORTED))
        for lang in languages.SUPPORTED:
            html=self.files[site.route(lang)[1:]+"index.html"].decode()
            alt=site.ART_ALT[lang]
            self.assertIn(f'aria-label="{alt}"',html,lang)
            # 글리프는 폰트에 따라 달라지지 않게 SVG 도형으로 그린다
            self.assertIn('<circle',html,lang)
            self.assertNotIn("◌",html,lang)
        self.assertNotEqual(site.ART_ALT["en"],site.ART_ALT["ko"])
        self.assertNotIn("◌",site.ART_GLYPH)


if __name__=="__main__": unittest.main()
