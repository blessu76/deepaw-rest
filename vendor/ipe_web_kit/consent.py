"""consent — 쿠키 동의 배너(CMP) · Google Consent Mode v2 · **기본 OFF** · 서버·유료 서비스 없음(kit-0007 a). **법률 검토 전 초안.**

동의 전에는 GA4·Meta Pixel 을 불러오지 않는다(EEA·영국·스위스, 또는 지역을 알 수 없을 때). 지역 판별은 브라우저 시간대 +
navigator.languages 의 지역 조각(네트워크 호출 없음 · 법적 지역 차단 아님 — 판별 불가면 배너를 보인다). 선택은 localStorage 1키 `ipe_consent`.

웹 빌더(OFF 면 모두 빈 글자 · copy_assets 는 아무것도 복사하지 않는다 → 사이트 출력이 그대로):

    cfg = consent.load(ROOT / "consent.json")        # 또는 consent.ConsentConfig(enabled=True, ga4_id=..., meta_pixel_id=...)
    hrefs = consent.copy_assets(cfg, OUT / "assets") # {"css","js"} (?v=…) · OFF 면 {}
    consent.head(cfg, hrefs)        # <head> 맨 앞: Consent Mode 기본값 인라인 스크립트 + <link rel="stylesheet">
    consent.script(cfg, hrefs)      # <script src defer data-…> (GA4·Pixel 은 이 스크립트가 동의 뒤에 넣는다 — 사이트가 따로 gtag 태그를 두지 않는다)
    consent.reopen_link(cfg)        # 푸터용 「쿠키 설정」 버튼(다시 열기)
    consent.csp_sources(cfg)        # CSP 에 더할 출처 · consent.csp_hash() = 인라인 스크립트 해시

GA4 측정 ID·Pixel ID 는 사이트가 설정으로 넘긴다 — 킷에 실값을 두지 않는다.
"""
import base64
import hashlib
import json
import re
import shutil
from pathlib import Path

from . import ASSETS, languages
from .seo import esc

CSS = ASSETS / "ipe-consent.css"
JS = ASSETS / "ipe-consent.js"
BOOT = ASSETS / "ipe-consent-boot.js"
CONSENT_REV = "1"          # ?v= 글자 — 자산이 바뀔 때만 올린다
STORAGE_KEY = "ipe_consent"
STORAGE_VERSION = 1        # 문구·범위가 바뀌면 올린다 — 모두에게 다시 묻는다
# Consent Mode 기본 denied 지역(ISO 3166-1): EEA 30 + 영국 + 스위스. ipe-consent-boot.js · ipe-consent.js 와 같아야 한다(시험).
REGIONS = ("AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU", "MT", "NL",
           "PL", "PT", "RO", "SK", "SI", "ES", "SE", "IS", "LI", "NO", "GB", "CH")
LANGS = languages.SUPPORTED
GA4_RE = re.compile(r"G-[A-Z0-9]{4,12}", re.ASCII)
PIXEL_RE = re.compile(r"[0-9]{8,20}", re.ASCII)
PRIVACY_RE = re.compile(r"(/[^/\\\s]\S*|/|https://\S+)")


class ConsentConfig:
    """사이트 하나의 동의 배너 설정(기본 OFF).

    ga4_id: GA4 측정 ID(G-XXXX) · meta_pixel_id: Meta Pixel ID(숫자) — 둘 다 선택. 켰는데 둘 다 비면 ValueError(배너가 지킬 것이 없다).
    privacy_url: 배너의 방침 링크(사이트 경로 또는 https) — 비워도 된다. lang: 문구 언어(비우면 <html lang> 으로 JS 가 고른다).
    """

    def __init__(self, enabled=False, ga4_id=None, meta_pixel_id=None, privacy_url="", lang=None):
        if not isinstance(enabled, bool):
            raise ValueError("enabled must be true/false")
        if ga4_id is not None and not (isinstance(ga4_id, str) and GA4_RE.fullmatch(ga4_id)):
            raise ValueError("ga4Id must look like G-XXXXXXXX: %r" % (ga4_id,))
        if meta_pixel_id is not None and not (isinstance(meta_pixel_id, str) and PIXEL_RE.fullmatch(meta_pixel_id)):
            raise ValueError("metaPixelId must be digits (8-20) as a string: %r" % (meta_pixel_id,))
        if privacy_url and not (isinstance(privacy_url, str) and PRIVACY_RE.fullmatch(privacy_url)):
            raise ValueError("privacyUrl must be a site path (/privacy/) or https URL: %r" % (privacy_url,))
        if lang is not None and lang not in LANGS:
            raise ValueError("lang must be one of %s: %r" % (" ".join(LANGS), lang))
        if enabled and not (ga4_id or meta_pixel_id):
            raise ValueError("consent is ON but neither ga4Id nor metaPixelId is set")
        self.enabled = enabled
        self.ga4_id = ga4_id or ""
        self.meta_pixel_id = meta_pixel_id or ""
        self.privacy_url = privacy_url or ""
        self.lang = lang

    @classmethod
    def from_dict(cls, d):
        known = {"enabled", "ga4Id", "metaPixelId", "privacyUrl", "lang"}
        extra = set(d) - known
        if extra:
            raise KeyError("unknown consent keys: %s" % ", ".join(sorted(extra)))
        return cls(enabled=d.get("enabled", False), ga4_id=d.get("ga4Id"), meta_pixel_id=d.get("metaPixelId"),
                   privacy_url=d.get("privacyUrl", ""), lang=d.get("lang"))


def load(path):
    return ConsentConfig.from_dict(json.loads(Path(path).read_text(encoding="utf-8")))


def asset_version(path):
    return "%s-%s" % (CONSENT_REV, hashlib.sha256(Path(path).read_bytes()).hexdigest()[:8])


def copy_assets(cfg, dest_dir, url_prefix="/assets/"):
    """켜졌을 때만 ipe-consent.css/js 를 dest_dir 로 복사하고 `?v=<개정>-<해시8>` 주소를 돌려준다. OFF 면 {}."""
    if not cfg.enabled:
        return {}
    out = {}
    for kind, src in (("css", CSS), ("js", JS)):
        dest = Path(dest_dir) / src.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        if not dest.exists() or dest.read_bytes() != src.read_bytes():
            shutil.copyfile(src, dest)
        out[kind] = "%s%s?v=%s" % (url_prefix, src.name, asset_version(src))
    return out


def boot_source():
    return BOOT.read_bytes().decode("utf-8")  # 개행 변환 없이 — csp_hash 와 같은 바이트


def csp_hash():
    """CSP script-src 에 넣을 인라인 부트스트랩 해시 — `'sha256-…'`. 태그는 `<script>` + 파일 바이트 + `</script>` 그대로(공백 더하지 않음)."""
    return "'sha256-%s'" % base64.b64encode(hashlib.sha256(BOOT.read_bytes()).digest()).decode("ascii")


def csp_sources(cfg):
    """켠 사이트가 CSP 에 더할 출처 {지시어: [출처…]} — OFF 면 {}."""
    if not cfg.enabled:
        return {}
    out = {"script-src": [csp_hash()]}
    if cfg.ga4_id:
        out["script-src"].append("https://www.googletagmanager.com")
        out["connect-src"] = ["https://www.google-analytics.com", "https://*.google-analytics.com", "https://*.analytics.google.com",
                              "https://*.googletagmanager.com", "https://*.g.doubleclick.net"]
        out["img-src"] = ["https://www.google-analytics.com", "https://*.googletagmanager.com", "https://*.g.doubleclick.net"]
    if cfg.meta_pixel_id:
        out["script-src"].append("https://connect.facebook.net")
        out.setdefault("connect-src", []).append("https://www.facebook.com")
        out.setdefault("img-src", []).append("https://www.facebook.com")
    return out


def head(cfg, hrefs):
    """<head> 맨 앞(다른 gtag·분석 태그보다 앞) — Consent Mode 기본값 인라인 스크립트 + CSS 링크. OFF 면 빈 글자."""
    if not cfg.enabled:
        return ""
    return "<script>%s</script>\n<link rel=\"stylesheet\" href=\"%s\">" % (boot_source(), esc(hrefs["css"]))


def script(cfg, hrefs):
    if not cfg.enabled:
        return ""
    attrs = ' data-ipe-consent'
    if cfg.lang:
        attrs += ' data-lang="%s"' % esc(cfg.lang)
    if cfg.ga4_id:
        attrs += ' data-ga4="%s"' % esc(cfg.ga4_id)
    if cfg.meta_pixel_id:
        attrs += ' data-pixel="%s"' % esc(cfg.meta_pixel_id)
    if cfg.privacy_url:
        attrs += ' data-privacy="%s"' % esc(cfg.privacy_url)
    return '<script src="%s" defer%s></script>' % (esc(hrefs["js"]), attrs)


def reopen_link(cfg, label=""):
    """푸터용 「쿠키 설정」 버튼 — 누르면 배너가 다시 열린다. label 을 비우면 JS 가 페이지 언어 문구를 채운다. OFF 면 빈 글자."""
    if not cfg.enabled:
        return ""
    return '<button type="button" data-ipe-consent-open>%s</button>' % esc(label)
