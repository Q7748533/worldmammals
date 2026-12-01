# -*- coding: utf-8 -*-
"""Is the .html canonicalisation bug actually fixed on the live site?

Checks the wire, not the source: every page's own HTML must contain no
.html reference, the sitemap must list extensionless URLs only, and the old
.html form must land on exactly the canonical URL.
"""
import re, sys, urllib.error, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"

PAGES = ["/", "/method", "/species/panthera-tigris"]


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)


plain = urllib.request.build_opener()
nored = urllib.request.build_opener(NoRedirect())


def fetch(url, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with plain.open(req, timeout=45) as r:
        b = r.read()
        return r.status, b if raw else b.decode("utf-8", "replace")


print("== 1. 每页 HTML 里还有没有 .html 引用 ==")
bad_total = 0
for p in PAGES:
    _, html = fetch("https://worldmammals.com" + p)
    hits = re.findall(r'[^"\s]*\.html[^"\s<]*', html)
    hits = [h for h in hits if not h.startswith("http")]
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    ogurl = re.search(r'<meta property="og:url" content="([^"]+)"', html)
    jsonld_html = [h for h in hits]
    bad_total += len(jsonld_html)
    print("  %-28s canonical=%-42s .html 引用=%d" % (p, canon.group(1) if canon else "?", len(jsonld_html)))
    if ogurl:
        print("  %-28s og:url=%-45s %s" % ("", ogurl.group(1),
                                           "ok" if ogurl.group(1) == (canon.group(1) if canon else "") else "MISMATCH"))
    for h in jsonld_html[:5]:
        print("       leftover:", h[:90])

print("\n== 2. sitemap 里列的是什么 ==")
_, sm = fetch("https://worldmammals.com/sitemap.xml")
locs = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", sm)
for l in locs:
    flag = "FAIL 含 .html" if l.endswith(".html") else "ok"
    print("  %-58s %s" % (l, flag))
bad_total += sum(1 for l in locs if l.endswith(".html"))

print("\n== 3. 旧 .html 地址跳到哪 ==")
for old, want in (("/method.html", "/method"),
                  ("/species/panthera-tigris.html", "/species/panthera-tigris"),
                  ("/index.html", "/")):
    req = urllib.request.Request("https://worldmammals.com" + old, headers={"User-Agent": UA})
    try:
        r = nored.open(req, timeout=30)
        code, loc = r.status, ""
    except urllib.error.HTTPError as e:
        code, loc = e.code, e.headers.get("Location", "")
    target = loc.replace("https://worldmammals.com", "") if loc else ""
    ok = code == 308 and target == want
    if not ok:
        bad_total += 1
    print("  %-30s %s -> %-32s %s" % (old, code, target or "(no location)", "ok" if ok else "FAIL"))

print("\n== 4. 无扩展名地址本身 ==")
for p in PAGES:
    st, html = fetch("https://worldmammals.com" + p)
    canon = re.search(r'<link rel="canonical" href="([^"]+)"', html)
    want = "https://worldmammals.com" + p
    ok = st == 200 and canon and canon.group(1).rstrip("/") == want.rstrip("/")
    if not ok:
        bad_total += 1
    print("  %-28s %s canonical=%s %s" % (p, st, canon.group(1) if canon else "?", "ok" if ok else "FAIL"))

print("\nRESULT:", "FIXED — 0 处残留" if bad_total == 0 else "还有 %d 处残留" % bad_total)
sys.exit(0 if bad_total == 0 else 1)
