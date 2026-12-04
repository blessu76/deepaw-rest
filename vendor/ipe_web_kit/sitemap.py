"""sitemap 생성기·검사기 (v0.10.0-dev) — 언어·유형별 분리 + sitemap index + lastmod 자동 + hreflang 정합 검사.

항목(entry) = dict:
    loc        필수. 절대 https 주소
    lang       선택. 이 주소의 언어(분리 기준 · hreflang 자기 참조 검사)
    type       선택. 유형(`home` · `post` · `page` …) — 분리 기준
    lastmod    선택. `YYYY-MM-DD` 또는 ISO 시각. 없으면 source 파일 수정일 → 기본값(today) 순
    source     선택. 원본 파일 경로(lastmod 자동용)
    alternates 선택. {언어: 주소} — 자기 자신 포함해야 정합(아니면 check 가 지적)
    x_default  선택. x-default 주소(alternates 가 있으면 있어야 정합)
    noindex    선택. True 면 sitemap 에 넣지 않고 build 가 ValueError(누출 금지)

    files = sitemap.build(entries, base="https://x.rest", split=("lang", "type"), today="2026-11-20")
    # {"sitemap.xml": index 또는 단일 urlset, "sitemap-ko-post.xml": ...}  — 파일로 쓰는 것은 사이트 몫
    problems = sitemap.check(entries)            # [] 이면 정합
모든 기능은 선택이다 — split=() 면 단일 sitemap.xml, alternates 가 없으면 hreflang 없이 <loc> 만.
"""
import datetime as dt
import re
from xml.etree import ElementTree as ET

from .seo import KST, esc

MAX_URLS = 50000
_DATE = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2}))?$")
NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
XHTML = "http://www.w3.org/1999/xhtml"


def auto_lastmod(entry, today=None):
    """lastmod: 항목 값 → source 파일 수정일(KST) → today(없으면 오늘 KST)."""
    if entry.get("lastmod"):
        return entry["lastmod"]
    src = entry.get("source")
    if src:
        try:
            import os
            return dt.datetime.fromtimestamp(os.path.getmtime(src), KST).date().isoformat()
        except OSError:
            pass
    return today or dt.datetime.now(KST).date().isoformat()


def _url_xml(e, lastmod):
    out = ["<url><loc>%s</loc><lastmod>%s</lastmod>" % (esc(e["loc"]), esc(lastmod))]
    for lang, u in (e.get("alternates") or {}).items():
        out.append('<xhtml:link rel="alternate" hreflang="%s" href="%s"/>' % (esc(lang), esc(u)))
    if e.get("x_default"):
        out.append('<xhtml:link rel="alternate" hreflang="x-default" href="%s"/>' % esc(e["x_default"]))
    out.append("</url>")
    return "".join(out)


def _urlset(items, today):
    return ('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="%s" xmlns:xhtml="%s">\n%s\n</urlset>\n'
            % (NS, XHTML, "\n".join(_url_xml(e, auto_lastmod(e, today)) for e in items)))


def build(entries, base, split=("lang", "type"), today=None):
    """{파일명: XML 글자}. split 에 든 키(lang·type)로 나누고 sitemap.xml 은 index(그룹이 하나뿐이면 urlset 단일).
    noindex 항목이 섞여 있으면 ValueError."""
    leaked = [e["loc"] for e in entries if e.get("noindex")]
    if leaked:
        raise ValueError("noindex 항목이 sitemap 에 들어옴: %s" % ", ".join(leaked))
    base = base.rstrip("/")
    today = today or dt.datetime.now(KST).date().isoformat()
    groups = {}
    for e in entries:
        groups.setdefault(tuple(str(e.get(k) or "_") for k in split), []).append(e)
    if len(groups) <= 1 and len(entries) <= MAX_URLS:
        return {"sitemap.xml": _urlset(entries, today)}
    files, index = {}, []
    for key in sorted(groups):
        items = groups[key]
        stem = "sitemap" + "".join("-" + k for k in key)
        chunks = [items[i:i + MAX_URLS] for i in range(0, len(items), MAX_URLS)]
        for n, chunk in enumerate(chunks, 1):
            name = "%s%s.xml" % (stem, "" if len(chunks) == 1 else "-%d" % n)
            files[name] = _urlset(chunk, today)
            index.append((name, max(auto_lastmod(e, today) for e in chunk)))
    files["sitemap.xml"] = ('<?xml version="1.0" encoding="UTF-8"?>\n<sitemapindex xmlns="%s">\n%s\n</sitemapindex>\n' % (
        NS, "\n".join("<sitemap><loc>%s/%s</loc><lastmod>%s</lastmod></sitemap>" % (esc(base), esc(n), esc(m)) for n, m in index)))
    return files


def parse_urlset(xml):
    """urlset XML 글자 → 항목 목록(check 에 넣어 만든 파일을 검증)."""
    root = ET.fromstring(xml)
    out = []
    for u in root.findall("{%s}url" % NS):
        e = {"loc": (u.findtext("{%s}loc" % NS) or "").strip()}
        lm = u.findtext("{%s}lastmod" % NS)
        if lm:
            e["lastmod"] = lm.strip()
        alts = {}
        for l in u.findall("{%s}link" % XHTML):
            if l.get("rel") == "alternate":
                if l.get("hreflang") == "x-default":
                    e["x_default"] = l.get("href")
                else:
                    alts[l.get("hreflang")] = l.get("href")
        if alts:
            e["alternates"] = alts
        out.append(e)
    return out


def check(entries, langs=None):
    """정합 문제 목록 — loc 형식·중복 · lastmod 형식 · hreflang 상호 참조 · 자기 참조 · x-default · 언어 목록."""
    out, seen = [], {}
    by_loc = {e.get("loc"): e for e in entries}
    for e in entries:
        loc = e.get("loc") or ""
        if not loc.startswith("https://"):
            out.append("loc 가 https 주소가 아님: %r" % loc)
        if loc in seen:
            out.append("loc 중복: %s" % loc)
        seen[loc] = 1
        if e.get("noindex"):
            out.append("noindex 항목이 sitemap 에 있음: %s" % loc)
        lm = e.get("lastmod")
        if lm is not None and not _DATE.match(str(lm)):
            out.append("lastmod 형식 오류(%r): %s" % (lm, loc))
        alts = e.get("alternates")
        if not alts:
            continue
        if loc not in alts.values():
            out.append("hreflang 에 자기 자신이 없음: %s" % loc)
        if not e.get("x_default"):
            out.append("x-default 없음: %s" % loc)
        elif e["x_default"] not in alts.values():
            out.append("x-default 가 alternates 에 없는 주소: %s" % loc)
        for lang, u in alts.items():
            if langs and lang not in langs:
                out.append("허용 언어 밖 hreflang %s: %s" % (lang, loc))
            other = by_loc.get(u)
            if other is None:
                out.append("hreflang 대상이 sitemap 에 없음(%s → %s)" % (loc, u))
                continue
            back = other.get("alternates") or {}
            if loc not in back.values():
                out.append("hreflang 상호 참조 안 됨(%s → %s 가 되돌려 가리키지 않음)" % (loc, u))
            if other.get("x_default") != e.get("x_default"):
                out.append("x-default 불일치(%s ≠ %s)" % (loc, u))
    return out
