"""llms.txt(언어별) + 글 .md 미러 생성기 (v0.10.0-dev). 글이 없는 사이트는 소개만 담은 llms.txt 가 나온다.

사이트 값은 geo.json 의 `llms` 키(모두 선택):
    {"host": "ipe.rest", "langs": ["en","ko"],
     "llms": {"name": "ipe()", "summary": "한 줄 소개", "about": "손글 포지셔닝 문단", "links": [["Docs","https://…","설명"]]}}
글(post) = dict: title, url, lang(선택 · 다국어 사이트에서 없으면 langs[0] 기본 언어로 넣는다), summary(선택), date(선택), body(선택 · 마크다운 원고)

    files = llms.build(cfg, posts)   # {"llms.txt": …, "ko/llms.txt": …, "ko/p/x/index.md": …}  — 쓰는 것은 사이트 몫
    llms.md_alternate_link(url)      # 글 HTML <head> 에 넣는 `<link rel="alternate" type="text/markdown">`
"""
from urllib.parse import urlsplit

from .seo import esc


def md_path(url):
    """글 주소 → 미러 경로(사이트 루트 기준): `https://x/ko/p/a/` → `ko/p/a/index.md`, `…/a.html` → `…/a.md`."""
    path = urlsplit(url).path.lstrip("/")
    if not path or path.endswith("/"):
        return path + "index.md"
    for ext in (".html", ".htm"):
        if path.endswith(ext):
            return path[:-len(ext)] + ".md"
    return path + "/index.md"


def md_url(url):
    s = urlsplit(url)
    return "%s://%s/%s" % (s.scheme, s.netloc, md_path(url))


def md_alternate_link(url):
    return '<link rel="alternate" type="text/markdown" href="%s">' % esc(md_url(url))


def post_markdown(post):
    """글 하나의 .md 미러 — 메타 헤더 + 원고. body 가 없으면 None(미러를 만들지 않는다)."""
    body = post.get("body")
    if not body:
        return None
    head = ["# " + post["title"], "", "- URL: " + post["url"]]
    if post.get("lang"):
        head.append("- Language: " + post["lang"])
    if post.get("date"):
        head.append("- Date: " + str(post["date"]))
    return "\n".join(head) + "\n\n" + body.strip() + "\n"


def _meta(cfg):
    m = dict(cfg.get("llms") or {})
    m.setdefault("name", cfg["host"])
    return m


def _lang(cfg, p):
    """글의 언어 — lang 이 없으면 기본 언어(cfg.langs[0])로 본다(조용히 빠지지 않게)."""
    langs = cfg.get("langs") or []
    return p.get("lang") or (langs[0] if len(langs) > 1 else None)


def _line(p, mirror):
    u = md_url(p["url"]) if mirror and p.get("body") else p["url"]
    s = ": " + " ".join(str(p["summary"]).split()) if p.get("summary") else ""
    return "- [%s](%s)%s" % (p["title"].replace("]", ")"), u, s)


def render(cfg, posts=(), lang=None, mirror=True):
    """llms.txt 글자. lang 이 있으면 그 언어 글만, 없으면 루트판(소개 + 언어별 파일 링크 + 글이 한 언어뿐이면 글 목록)."""
    m = _meta(cfg)
    out = ["# " + m["name"], ""]
    if m.get("summary"):
        out += ["> " + m["summary"], ""]
    if m.get("about"):
        out += [m["about"].strip(), ""]
    links = m.get("links") or []
    if links:
        out += ["## Links", ""] + ["- [%s](%s)%s" % (l[0], l[1], ": " + l[2] if len(l) > 2 else "") for l in links] + [""]
    langs = cfg.get("langs") or []
    if lang is None and len(langs) > 1:
        used = [l for l in langs if any(_lang(cfg, p) == l for p in posts)]
        if used:
            out += ["## Languages", ""] + ["- [%s](https://%s/%s/llms.txt)" % (l, cfg["host"], l) for l in used] + [""]
        sel = []
    elif lang is None:
        sel = list(posts)
    else:
        sel = [p for p in posts if _lang(cfg, p) == lang]
    if sel:
        out += ["## Posts", ""] + [_line(p, mirror) for p in sel] + [""]
    return "\n".join(out).rstrip("\n") + "\n"


def build(cfg, posts=(), mirror=True):
    """{경로: 글자} — 루트 llms.txt, 글이 있는 언어마다 `<lang>/llms.txt`(언어가 여럿일 때), body 가 있는 글마다 .md 미러."""
    posts = list(posts)
    files = {"llms.txt": render(cfg, posts, None, mirror)}
    langs = cfg.get("langs") or []
    if len(langs) > 1:
        for l in langs:
            if any(_lang(cfg, p) == l for p in posts):
                files["%s/llms.txt" % l] = render(cfg, posts, l, mirror)
    if mirror:
        for p in posts:
            md = post_markdown(p)
            if md:
                files[md_path(p["url"])] = md
    return files
