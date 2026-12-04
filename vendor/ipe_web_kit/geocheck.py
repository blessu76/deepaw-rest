"""geo check — 빌드된 사이트 폴더(_site 등)를 읽어 GEO 규칙을 한 번에 검사하는 CLI (v0.10.0-dev). 문제가 있으면 종료 코드 1.

    python3 -m ipe_web_kit.geocheck _site --config geo.json
    python3 -m ipe_web_kit.geocheck _site --host ipe.rest --no-sitemap

검사(HTML 마다): h1 정확히 하나 · canonical(있고 https · host 일치) · og:title/description/image · twitter:card ·
JSON-LD 가 전부 파싱됨 · 소프트 404(404 처럼 보이는 제목인데 404.html 이 아님) · 404.html 은 noindex.
noindex 페이지는 h1·canonical·OG 검사를 면제하지만 sitemap 에 있으면 누출로 잡는다.
사이트 단위: sitemap.xml(index 포함)을 sitemap.check 로 · geo.json 이 있으면 robots.txt 를 geo.check_robots 로.
"""
import argparse
import fnmatch
import json
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from . import geo, sitemap

# 소프트 404: 제목·h1 "자체"가 404 안내일 때만(본문 중간의 "404 errors guide" 같은 말은 잡지 않는다).
_SEP = r"(?:\s*[-–—:|·]\s*.*)?"
SOFT_404 = re.compile(
    r"^\W*(?:error\s*)?(?:404(?:\s+(?:error|not found|page not found))?|(?:page\s+)?not\s+found(?:\s+404)?)\W*" + _SEP + r"$"
    r"|^.{0,10}(?:페이지를 찾을 수 없|找不到|見つかりません)", re.I)

# 검사에서 빼는 기본 경로(glob, 사이트 루트 기준 posix 경로) — geo.json 의 check.skip 으로 추가, check.skip_defaults=false 로 끈다.
DEFAULT_SKIP = ("*/404.html", "vendor/*", "*/vendor/*")


class _Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.h1 = 0
        self.canonical = []
        self.meta = {}
        self.refresh = False
        self.jsonld = []
        self.title = ""
        self.h1_text = ""
        self._in = None
        self._buf = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "h1":
            self.h1 += 1
            self._in = "h1"
            self._buf = []
        elif tag == "title":
            self._in = "title"
            self._buf = []
        elif tag == "link" and "canonical" in (a.get("rel") or "").lower().split():
            self.canonical.append(a.get("href") or "")
        elif tag == "meta":
            if (a.get("http-equiv") or "").lower() == "refresh":
                self.refresh = True
            k = a.get("property") or a.get("name")
            if k:
                self.meta.setdefault(k.lower(), a.get("content") or "")
        elif tag == "script" and (a.get("type") or "").lower() == "application/ld+json":
            self._in = "jsonld"
            self._buf = []

    def handle_data(self, data):
        if self._in:
            self._buf.append(data)

    def handle_endtag(self, tag):
        if self._in == "h1" and tag == "h1":
            self.h1_text = " ".join("".join(self._buf).split())
        elif self._in == "title" and tag == "title":
            self.title = " ".join("".join(self._buf).split())
        elif self._in == "jsonld" and tag == "script":
            self.jsonld.append("".join(self._buf))
        else:
            return
        self._in = None


def check_html(text, name="page", host=None, is_404=False):
    """HTML 한 장의 문제 목록."""
    p = _Page()
    p.feed(text)
    out = []
    robots = p.meta.get("robots", "").lower()
    noindex = "noindex" in robots
    for i, raw in enumerate(p.jsonld, 1):
        try:
            json.loads(raw)
        except ValueError as e:
            out.append("%s: JSON-LD #%d 파싱 실패(%s)" % (name, i, e))
    if is_404:
        if not noindex:
            out.append("%s: 404 페이지에 noindex 가 없음" % name)
        return out
    if not noindex and (SOFT_404.search(p.title) or SOFT_404.search(p.h1_text)):
        out.append("%s: 소프트 404 의심(제목·h1 이 404 처럼 보이는데 색인 대상) — 제목: %r" % (name, p.title))
    if noindex:
        return out
    if p.h1 != 1:
        out.append("%s: h1 이 %d개(정확히 1개여야 함)" % (name, p.h1))
    if len(p.canonical) != 1:
        out.append("%s: canonical 이 %d개(정확히 1개)" % (name, len(p.canonical)))
    else:
        c = urlsplit(p.canonical[0])
        if c.scheme != "https" or not c.netloc:
            out.append("%s: canonical 이 절대 https 주소가 아님: %r" % (name, p.canonical[0]))
        elif host and c.netloc != host:
            out.append("%s: canonical 호스트 %s ≠ %s" % (name, c.netloc, host))
    for k in ("og:title", "og:description", "og:image", "twitter:card"):
        if not p.meta.get(k):
            out.append("%s: %s 없음" % (name, k))
    return out


def _url_to_file(url, root):
    path = urlsplit(url).path
    cands = [path.lstrip("/") + "index.html"] if path.endswith("/") or not path else [path.lstrip("/"), path.lstrip("/") + "/index.html", path.lstrip("/") + ".html"]
    for c in cands:
        if (root / c).is_file():
            return root / c
    return None


def _sitemap_entries(root):
    sm = root / "sitemap.xml"
    text = sm.read_text(encoding="utf-8")
    if "<sitemapindex" not in text:
        return sitemap.parse_urlset(text)
    out = []
    for loc in re.findall(r"<loc>([^<]+)</loc>", text):
        f = root / urlsplit(loc.strip()).path.lstrip("/")
        out += sitemap.parse_urlset(f.read_text(encoding="utf-8"))
    return out


def check_site(root, cfg=None, host=None, check_sitemap=True):
    """사이트 폴더 전체 검사 → 문제 목록."""
    root = Path(root)
    host = host or (cfg or {}).get("host")
    out = []
    noindex_files = set()
    chk = (cfg or {}).get("check") or {}
    skip = (DEFAULT_SKIP if chk.get("skip_defaults", True) else ()) + tuple(chk.get("skip") or ())
    pages = sorted(p for p in root.rglob("*.html") if not p.name.startswith("google"))
    for f in pages:
        rel = f.relative_to(root).as_posix()
        if any(fnmatch.fnmatchcase(rel, g) for g in skip):
            continue
        text = f.read_text(encoding="utf-8", errors="replace")
        pp = _Page()
        pp.feed(text)
        if pp.refresh:  # 리다이렉트 스텁
            continue
        probs = check_html(text, rel, host, is_404=(f.name == "404.html" and f.parent == root))
        out += probs
        if "noindex" in pp.meta.get("robots", "").lower():
            noindex_files.add(f)
    if not (root / "404.html").is_file():
        out.append("404.html 없음")
    if check_sitemap:
        if not (root / "sitemap.xml").is_file():
            out.append("sitemap.xml 없음")
        else:
            try:
                entries = _sitemap_entries(root)
            except (ValueError, OSError, SyntaxError) as e:  # ET.ParseError 는 SyntaxError
                entries = []
                out.append("sitemap 읽기 실패: %s" % e)
            out += ["sitemap: " + p for p in sitemap.check(entries, langs=(cfg or {}).get("langs") or None)]
            for e in entries:
                f = _url_to_file(e["loc"], root)
                if f is not None and f in noindex_files:
                    out.append("sitemap: noindex 페이지가 sitemap 에 있음: %s" % e["loc"])
    if cfg:
        rp = root / "robots.txt"
        if not rp.is_file():
            out.append("robots.txt 없음")
        else:
            out += geo.check_robots(cfg, rp.read_text(encoding="utf-8"))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("root", help="빌드된 사이트 폴더")
    ap.add_argument("--config", help="geo.json (있으면 robots.txt·언어 목록도 검사)")
    ap.add_argument("--host", help="canonical 호스트(--config 가 있으면 거기서)")
    ap.add_argument("--no-sitemap", action="store_true", help="sitemap 검사 생략")
    a = ap.parse_args(argv)
    cfg = geo.load(a.config) if a.config else None
    problems = check_site(a.root, cfg, a.host, check_sitemap=not a.no_sitemap)
    for p in problems:
        print("✗ " + p)
    print("geo check: %s (%d 문제)" % ("실패" if problems else "통과", len(problems)))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
