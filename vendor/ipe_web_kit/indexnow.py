#!/usr/bin/env python3
"""Notify IndexNow (Bing, Naver, Yandex, ...) about new or changed URLs.

Run AFTER the site is published (the key file must already be live):

    python3 scripts/indexnow.py                 # every <loc> in sitemap.xml
    python3 scripts/indexnow.py URL [URL ...]   # only these URLs
    python3 scripts/indexnow.py --today         # only <loc> whose <lastmod> is today (KST)
    python3 scripts/indexnow.py --dry-run       # print the payload, send nothing
    python3 scripts/indexnow.py --changed-today # alias of --today
    python3 scripts/indexnow.py --changed-since SHA   # URLs new or with a changed lastmod vs sitemap.xml at git SHA
    python3 scripts/indexnow.py --new-only      # only URLs missing from the LIVE sitemap (https://<host>/sitemap.xml)
    python3 scripts/indexnow.py --wait-key 180  # wait up to 180 s for the live key file before sending
    python3 scripts/indexnow.py --key-env NAME  # take the key from environment variable NAME (file still must be live)
Sitemap index files (sitemap.xml listing sitemap-*.xml) are expanded from the site root.

The key is the site-root file named <32 hex>.txt whose single line is the key
itself. It is a public file (not a secret). Standard library only.

A web keeps a 3-line scripts/indexnow.py that calls main(root=<site root>).
"""
import argparse
import datetime
import os
import json
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import urlsplit

ENDPOINT = "https://api.indexnow.org/indexnow"
KEY_FILE_RE = re.compile(r"^([0-9a-f]{32})\.txt$")
LOC_TAG = "{http://www.sitemaps.org/schemas/sitemap/0.9}loc"
LASTMOD_TAG = "{http://www.sitemaps.org/schemas/sitemap/0.9}lastmod"
KST = datetime.timezone(datetime.timedelta(hours=9))


def find_key(root):
    """Return the key whose <key>.txt file in `root` contains exactly that key."""
    for p in sorted(Path(root).iterdir()):
        m = KEY_FILE_RE.match(p.name)
        if m and p.read_text(encoding="utf-8").strip() == m.group(1):
            return m.group(1)
    raise SystemExit("no IndexNow key file (<32 hex>.txt containing its own name) in " + str(root))


def sitemap_urls(sitemap_path):
    """All <loc> values of a sitemap (xhtml:link alternates are not included)."""
    tree = ET.parse(sitemap_path)
    urls = [e.text.strip() for e in tree.iter(LOC_TAG) if e.text and e.text.strip()]
    return list(dict.fromkeys(urls))


def sitemap_urls_modified(sitemap_path, day):
    """<loc> values whose <lastmod> starts with `day` (YYYY-MM-DD)."""
    out = []
    for u in ET.parse(sitemap_path).getroot():
        loc = u.find(LOC_TAG)
        mod = u.find(LASTMOD_TAG)
        if loc is not None and loc.text and mod is not None and (mod.text or "").strip().startswith(day):
            out.append(loc.text.strip())
    return list(dict.fromkeys(out))


BATCH = 10000
INDEX_TAG = "{http://www.sitemaps.org/schemas/sitemap/0.9}sitemap"


def sitemap_map(xml_text, read_child=None):
    """{loc: lastmod} of a sitemap XML text; a sitemap index is expanded through read_child(url) -> XML text."""
    root = ET.fromstring(xml_text)
    out = {}
    if root.tag.endswith("sitemapindex"):
        for sm in root.findall(INDEX_TAG):
            loc = sm.find(LOC_TAG)
            if loc is not None and loc.text and read_child:
                out.update(sitemap_map(read_child(loc.text.strip()), read_child))
        return out
    for u in root.findall("{http://www.sitemaps.org/schemas/sitemap/0.9}url"):
        loc = u.find(LOC_TAG)
        if loc is not None and loc.text and loc.text.strip():
            mod = u.find(LASTMOD_TAG)
            out[loc.text.strip()] = (mod.text or "").strip() if mod is not None else ""
    return out


def local_map(site):
    """sitemap.xml under `site` (index children are read from the same directory by file name)."""
    site = Path(site)
    return sitemap_map((site / "sitemap.xml").read_text(encoding="utf-8"),
                       lambda u: (site / urlsplit(u).path.lstrip("/")).read_text(encoding="utf-8"))


def changed_urls(now_map, old_map):
    """URLs that are new or whose lastmod differs from old_map (order of now_map)."""
    return [u for u, m in now_map.items() if u not in old_map or old_map[u] != m]


def new_urls(now_map, live_map):
    return [u for u in now_map if u not in live_map]


def http_get(url, timeout=30):
    """Return (status, text); network errors give (0, "")."""
    try:
        with urllib.request.urlopen(url, timeout=timeout) as r:
            return r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except (urllib.error.URLError, OSError):
        return 0, ""


def git_show(root, sha, path="sitemap.xml"):
    """sitemap text at git SHA (empty string when the file did not exist there)."""
    r = subprocess.run(["git", "-C", str(root), "show", "%s:%s" % (sha, path)], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def wait_for_key(host, key, seconds, fetch=http_get, sleep=time.sleep, interval=10):
    """Poll https://host/<key>.txt until it serves the key; True when live, False after `seconds`."""
    waited = 0
    while True:
        status, text = fetch("https://%s/%s.txt" % (host, key))
        if status == 200 and text.strip() == key:
            return True
        if waited >= seconds:
            return False
        sleep(interval)
        waited += interval


def today_kst(now=None):
    return (now or datetime.datetime.now(KST)).astimezone(KST).date().isoformat()


def build_payload(key, urls):
    if not urls:
        raise SystemExit("no URLs to submit")
    hosts = {urlsplit(u).netloc for u in urls}
    if len(hosts) != 1 or "" in hosts:
        raise SystemExit("all URLs must share one host, got: " + ", ".join(sorted(hosts)))
    host = hosts.pop()
    return {
        "host": host,
        "key": key,
        "keyLocation": "https://%s/%s.txt" % (host, key),
        "urlList": list(urls),
    }


def send(payload, endpoint=ENDPOINT, timeout=30):
    req = urllib.request.Request(
        endpoint,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code


def main(argv=None, root=None, sender=send, fetch=http_get, git=git_show, sleep=time.sleep):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("urls", nargs="*", help="URLs to submit (default: every <loc> in sitemap.xml)")
    ap.add_argument("--root", default=str(root or Path.cwd()), help="site root (default: the calling web's root)")
    ap.add_argument("--dry-run", action="store_true", help="print the payload, send nothing")
    ap.add_argument("--today", "--changed-today", dest="today", action="store_true",
                    help="only sitemap URLs whose lastmod is today (KST); nothing to send = exit 0")
    ap.add_argument("--changed-since", metavar="SHA", help="only URLs new or with a changed lastmod vs sitemap.xml at this git SHA")
    ap.add_argument("--new-only", action="store_true", help="only URLs missing from the live sitemap")
    ap.add_argument("--wait-key", type=int, default=0, metavar="SECONDS", help="wait up to SECONDS for the live key file")
    ap.add_argument("--key-env", metavar="NAME", help="read the key from this environment variable (name only; never print it)")
    a = ap.parse_args(argv)

    site = Path(a.root)
    nothing = None
    if a.urls:
        urls = a.urls
    elif a.today:
        day = today_kst()
        urls = [u for u, m in local_map(site).items() if m.startswith(day)]
        nothing = "no sitemap URL with lastmod %s" % day
    elif a.changed_since:
        old = git(site, a.changed_since)
        urls = changed_urls(local_map(site), sitemap_map(old) if old else {})
        nothing = "no URL changed since %s" % a.changed_since
    elif a.new_only:
        host0 = urlsplit(next(iter(local_map(site)), "https://")).netloc
        status, text = fetch("https://%s/sitemap.xml" % host0)
        live = {}
        if status == 200:
            try:
                live = sitemap_map(text, lambda u: fetch(u)[1])
            except ET.ParseError:
                live = {}
        urls = new_urls(local_map(site), live)
        nothing = "no URL missing from the live sitemap"
    else:
        urls = list(local_map(site))
    if not urls and nothing:
        print("IndexNow: %s — nothing to submit" % nothing)
        return 0
    key = os.environ.get(a.key_env) if a.key_env else None
    if a.key_env and not key:
        raise SystemExit("environment variable %s is empty" % a.key_env)
    key = key or find_key(site)
    payload = build_payload(key, urls)
    if a.dry_run:
        print("POST " + ENDPOINT)
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    if a.wait_key and not wait_for_key(payload["host"], key, a.wait_key, fetch, sleep):
        print("IndexNow: key file not live after %d s" % a.wait_key, file=sys.stderr)
        return 1
    code = 0
    for i in range(0, len(urls), BATCH):
        part = dict(payload, urlList=urls[i:i + BATCH])
        status = sender(part)
        print("IndexNow %s: HTTP %d (%d URLs)" % (payload["host"], status, len(part["urlList"])))
        if status not in (200, 202):
            print("200/202 = ok; 403 = key file not live yet / key mismatch; 422 = URL host mismatch; 429 = too many requests", file=sys.stderr)
            code = 1
            break
    return code


if __name__ == "__main__":
    sys.exit(main())
