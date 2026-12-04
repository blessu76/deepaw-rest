"""JSON-LD 생성기 (v0.10.0-dev) — 유형별 함수 11종 + 전 페이지 BreadcrumbList + FAQPage, 출력은 `script()` 하나로.

유형 11종: blogposting(journal.blogposting 도 있다) · newsarticle(보도자료) · article(사례) · faqpage · breadcrumblist ·
website · webpage · aboutpage · softwareapplication(mobile=True 면 MobileApplication) · itemlist · howto.
회사 Organization 은 seo.org_jsonld. 사이트 고유 유형(MusicAlbum 등)은 `extra=` 로 넘기거나 `node()` 로 만든다.
모든 함수는 `@context` 없는 노드 dict 를 돌려준다 — `graph(*nodes)` 가 @context 한 번 + @graph 로 묶고,
`script(obj)` 가 `<script type="application/ld+json">` 로 출력한다(`</script>` 이스케이프는 여기 한 곳).
"""
import json

CONTEXT = "https://schema.org"


def dumps(obj):
    """안전한 JSON 글자 — `</`·`<!--`·U+2028/2029 를 이스케이프해 본문이 script 를 닫지 못하게."""
    body = json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
    return (body.replace("</", "<\\/").replace("<!--", "\\u003c!--")
            .replace("\u2028", "\\u2028").replace("\u2029", "\\u2029"))


def script(obj):
    """`<script type="application/ld+json">…</script>` — 킷에서 JSON-LD 를 HTML 로 내는 유일한 자리."""
    return '<script type="application/ld+json">%s</script>' % dumps(obj)


def _put(obj, **kw):
    for k, v in kw.items():
        if v not in (None, "", [], {}):
            obj[k] = v
    return obj


def node(type_, extra=None, **props):
    """아무 유형의 노드 — 빈 값은 생략, extra(dict)는 덮어써 합친다."""
    o = {"@type": type_}
    _put(o, **props)
    if extra:
        o.update(extra)
    return o


def graph(*nodes):
    """노드들을 `{"@context", "@graph": [...]}` 하나로(@context 는 노드에서 떼어낸다)."""
    items = []
    for n in nodes:
        if n:
            items.append({k: v for k, v in n.items() if k != "@context"})
    return {"@context": CONTEXT, "@graph": items}


def standalone(n):
    """노드 하나에 @context 를 붙인다."""
    return dict({"@context": CONTEXT}, **n)


def breadcrumblist(items):
    """items = [(이름, 주소), ...] 홈부터 현재 페이지까지. 비면 ValueError(모든 페이지에 넣는 규칙)."""
    items = list(items)
    if not items:
        raise ValueError("breadcrumblist needs at least one item")
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i, "name": n, "item": u} for i, (n, u) in enumerate(items, 1)]}


def faqpage(qas):
    """qas = [(질문, 답), ...] — 화면에 보이는 FAQ 와 같은 글이어야 한다. 비면 ValueError."""
    qas = list(qas)
    if not qas:
        raise ValueError("faqpage needs at least one Q&A")
    return {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": q, "acceptedAnswer": {"@type": "Answer", "text": a}} for q, a in qas]}


def _article(type_, headline, url, date_published=None, date_modified=None, description=None, author=None,
             publisher=None, image=None, lang=None, extra=None):
    if not headline or not url:
        raise ValueError("%s needs headline and url" % type_)
    o = {"@type": type_, "headline": headline, "url": url, "mainEntityOfPage": url}
    _put(o, datePublished=date_published, dateModified=date_modified, description=description,
         author=author, publisher=publisher, image=image, inLanguage=lang)
    if extra:
        o.update(extra)
    return o


def blogposting(headline, url, **kw):
    return _article("BlogPosting", headline, url, **kw)


def newsarticle(headline, url, **kw):
    """보도자료."""
    return _article("NewsArticle", headline, url, **kw)


def article(headline, url, **kw):
    """사례(케이스 스터디) 등 일반 글."""
    return _article("Article", headline, url, **kw)


def website(name, url, lang=None, search_url=None, publisher=None, extra=None):
    o = {"@type": "WebSite", "name": name, "url": url}
    _put(o, inLanguage=lang, publisher=publisher)
    if search_url:  # 예: https://x/search?q={q}
        o["potentialAction"] = {"@type": "SearchAction", "target": search_url, "query-input": "required name=q"}
    if extra:
        o.update(extra)
    return o


def _page(type_, name, url, description=None, lang=None, date_modified=None, breadcrumb=None, is_part_of=None, extra=None):
    o = {"@type": type_, "name": name, "url": url}
    _put(o, description=description, inLanguage=lang, dateModified=date_modified, breadcrumb=breadcrumb, isPartOf=is_part_of)
    if extra:
        o.update(extra)
    return o


def webpage(name, url, **kw):
    return _page("WebPage", name, url, **kw)


def aboutpage(name, url, **kw):
    return _page("AboutPage", name, url, **kw)


def softwareapplication(name, url=None, category=None, os=None, price=None, currency="USD", mobile=False,
                        description=None, image=None, same_as=None, publisher=None, extra=None):
    """price=None → Offer 생략, 0 → 무료. mobile=True → MobileApplication(+category 기본 GameApplication 아님, 그대로 사용)."""
    o = {"@type": "MobileApplication" if mobile else "SoftwareApplication", "name": name}
    _put(o, url=url, applicationCategory=category, operatingSystem=os, description=description, image=image,
         sameAs=same_as, publisher=publisher)
    if price is not None:
        o["offers"] = {"@type": "Offer", "price": str(price), "priceCurrency": currency}
    if extra:
        o.update(extra)
    return o


def itemlist(items, name=None, ordered=True):
    """items = [(이름, 주소), ...]."""
    items = list(items)
    o = {"@type": "ItemList", "itemListOrder": "https://schema.org/ItemListOrderAscending" if ordered
         else "https://schema.org/ItemListUnordered", "numberOfItems": len(items),
         "itemListElement": [{"@type": "ListItem", "position": i, "name": n, "url": u} for i, (n, u) in enumerate(items, 1)]}
    _put(o, name=name)
    return o


def howto(name, steps, description=None, total_time=None, image=None):
    """steps = [글] 또는 [(이름, 글)] — HowToStep 으로. total_time 은 ISO 8601(예 PT10M)."""
    steps = list(steps)
    if not steps:
        raise ValueError("howto needs at least one step")
    out = []
    for i, s in enumerate(steps, 1):
        n, t = (s if isinstance(s, (tuple, list)) else (None, s))
        out.append(_put({"@type": "HowToStep", "position": i, "text": t}, name=n))
    return _put({"@type": "HowTo", "name": name, "step": out}, description=description, totalTime=total_time, image=image)


TYPES = ("BlogPosting", "NewsArticle", "Article", "FAQPage", "BreadcrumbList", "WebSite", "WebPage", "AboutPage",
         "SoftwareApplication", "MobileApplication", "ItemList", "HowTo")
