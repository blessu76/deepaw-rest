"""geo 설정 + robots.txt 생성기 (v0.10.0-dev) — 사이트별 값은 `geo.json` 한 곳, 생성·검사 로직은 킷.

모든 항목은 선택이다(글·sitemap 이 없는 게임 사이트도 `{"host": "x.example"}` 만으로 동작).

    cfg = geo.load("geo.json")                 # dict 읽기 + 검증(오류는 ValueError)
    text = geo.render_robots(cfg)              # robots.txt 글자
    problems = geo.check_robots(cfg, Path("robots.txt").read_text())   # [] 이면 저장소 파일이 생성 결과와 같다

설정 스키마(모두 선택, host 만 필수):
    host        "ipe.rest"                              사이트 호스트
    langs       ["en", "ko", ...]                       sitemap·hreflang 이 쓰는 언어
    org         {"name": ..., "url": ...}               조직 정보(JSON-LD)
    bots        {"GPTBot": "block", "CCBot": "allow"}   킷 기본 표를 덮어씀. 표에 없는 봇 이름도 추가 가능
    disallow    ["/admin/", "/done/"]                   모든 봇 공통 차단 경로
    sitemaps    ["https://ipe.rest/sitemap.xml"]        없으면 host 의 /sitemap.xml
    noindex     false                                   true 면 robots 는 전체 허용(noindex 메타를 읽혀야 하므로 Disallow 안 함)
    allow_default "allow"|"block"                       표의 봇 전체 기본값
호스트가 cms.·stg.·staging.·dev. 로 시작하면 설정과 무관하게 전부 차단한다.
"""
import json
import re

# (봇 이름, 종류) — training 학습 · search 검색 · user 사용자 요청 대리 · other 그 밖. 기본은 모두 allow(현행 사이트와 같다).
AI_BOTS = (
    ("GPTBot", "training"), ("OAI-SearchBot", "search"), ("ChatGPT-User", "user"), ("OAI-AdsBot", "other"),
    ("ClaudeBot", "training"), ("Claude-SearchBot", "search"), ("Claude-User", "user"), ("Claude-Web", "training"),
    ("anthropic-ai", "training"),
    ("PerplexityBot", "search"), ("Perplexity-User", "user"),
    ("Google-Extended", "training"), ("GoogleOther", "other"), ("Google-CloudVertexBot", "other"),
    ("Googlebot", "search"), ("Bingbot", "search"),
    ("Applebot", "search"), ("Applebot-Extended", "training"),
    ("CCBot", "training"), ("Bytespider", "training"), ("TikTokSpider", "training"),
    ("Amazonbot", "search"), ("Amzn-SearchBot", "search"), ("Amzn-User", "user"),
    ("meta-externalagent", "training"), ("meta-externalfetcher", "user"), ("FacebookBot", "training"),
    ("facebookexternalhit", "other"),
    ("cohere-ai", "training"), ("cohere-training-data-crawler", "training"),
    ("DuckAssistBot", "user"), ("DuckDuckBot", "search"),
    ("YouBot", "search"), ("PetalBot", "search"), ("Diffbot", "training"), ("ImagesiftBot", "training"),
    ("Omgilibot", "training"), ("Omgili", "training"), ("Timpibot", "training"), ("VelenPublicWebCrawler", "training"),
    ("Webzio-Extended", "training"), ("img2dataset", "training"), ("Scrapy", "other"),
    ("AI2Bot", "training"), ("Ai2Bot-Dolma", "training"), ("Kangaroo Bot", "training"),
    ("MistralAI-User", "user"), ("PanguBot", "training"), ("Meltwater", "other"),
    ("NaverBot", "search"), ("Yeti", "search"),
)
BOT_NAMES = tuple(n for n, _ in AI_BOTS)
BLOCKED_HOST_PREFIXES = ("cms.", "stg.", "staging.", "dev.")
_POLICIES = ("allow", "block")


def default_config(host):
    return {"host": host}


def validate(cfg):
    """설정 문제 목록(빈 목록 = 정상)."""
    out = []
    if not isinstance(cfg, dict):
        return ["설정이 객체가 아님"]
    host = cfg.get("host")
    if not isinstance(host, str) or not re.fullmatch(r"[A-Za-z0-9.-]+", host or ""):
        out.append("host 가 없거나 형식 오류")
    langs = cfg.get("langs", [])
    if not isinstance(langs, list) or not all(isinstance(l, str) and l for l in langs) or len(set(langs)) != len(langs):
        out.append("langs 는 중복 없는 문자열 목록")
    for k, v in (cfg.get("bots") or {}).items():
        if v not in _POLICIES:
            out.append("bots[%s] 는 allow|block 이어야 함: %r" % (k, v))
    if cfg.get("allow_default", "allow") not in _POLICIES:
        out.append("allow_default 는 allow|block")
    for p in cfg.get("disallow") or []:
        if not isinstance(p, str) or not p.startswith("/"):
            out.append("disallow 경로는 / 로 시작: %r" % (p,))
    for s in cfg.get("sitemaps") or []:
        if not str(s).startswith("https://"):
            out.append("sitemaps 는 https:// 주소: %r" % (s,))
    return out


def load(path_or_dict):
    """geo.json 경로(또는 dict)를 읽어 검증한다 — 문제가 있으면 한꺼번에 ValueError."""
    if isinstance(path_or_dict, dict):
        cfg = path_or_dict
    else:
        with open(path_or_dict, encoding="utf-8") as f:
            cfg = json.load(f)
    problems = validate(cfg)
    if problems:
        raise ValueError("geo 설정 오류:\n" + "\n".join(problems))
    return cfg


def is_blocked_host(host):
    return str(host).lower().startswith(BLOCKED_HOST_PREFIXES)


def bot_policies(cfg):
    """{봇 이름: allow|block} — 킷 표 + allow_default + 사이트 bots 덮어쓰기(표 밖 이름은 뒤에 추가)."""
    base = cfg.get("allow_default", "allow")
    pol = {n: base for n in BOT_NAMES}
    for k, v in (cfg.get("bots") or {}).items():
        pol[k] = v
    return pol


def render_robots(cfg):
    """robots.txt 글자. cms·stg 호스트는 전부 차단, noindex 사이트는 전체 허용(메타로 막는다)."""
    problems = validate(cfg)
    if problems:
        raise ValueError("geo 설정 오류:\n" + "\n".join(problems))
    host = cfg["host"]
    if is_blocked_host(host):
        return "User-agent: *\nDisallow: /\n"
    disallow = [] if cfg.get("noindex") else list(cfg.get("disallow") or [])
    lines = []
    pol = bot_policies(cfg)
    names = list(pol)
    # 같은 정책의 봇은 한 그룹으로 묶는다(표 순서 유지)
    for policy in _POLICIES:
        group = [n for n in names if pol[n] == policy]
        if not group:
            continue
        lines += ["User-agent: %s" % n for n in group]
        if policy == "block" and not cfg.get("noindex"):
            lines.append("Disallow: /")
        else:
            lines += ["Disallow: %s" % p for p in disallow] if disallow else []
            lines.append("Allow: /")
        lines.append("")
    lines.append("User-agent: *")
    lines += ["Disallow: %s" % p for p in disallow] if disallow else []
    lines.append("Allow: /")
    lines.append("")
    if not cfg.get("noindex"):
        for s in cfg.get("sitemaps") or ["https://%s/sitemap.xml" % host]:
            lines.append("Sitemap: %s" % s)
    return "\n".join(lines).rstrip("\n") + "\n"


def check_robots(cfg, actual):
    """저장소 robots.txt 가 설정에서 생성한 것과 같은지 — 다르면 이유 목록."""
    want = render_robots(cfg)
    if actual == want:
        return []
    wl, al = want.splitlines(), actual.splitlines()
    out = ["robots.txt 가 geo 설정과 다름 (생성 %d줄 · 실제 %d줄)" % (len(wl), len(al))]
    for l in wl:
        if l not in al:
            out.append("없음: %s" % l)
    for l in al:
        if l not in wl:
            out.append("여분: %s" % l)
    return out
