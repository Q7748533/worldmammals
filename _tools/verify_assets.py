import re, sys, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
BASE = "https://worldmammals.com"


def get(path):
    try:
        r = OP.open(urllib.request.Request(BASE + path, headers={"User-Agent": UA}), timeout=45)
        return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)


st, body, hd = get("/species/panthera-tigris.html")
html = body.decode("utf-8", "replace")
print("page:", st, len(html), "bytes")
for label, pat in [
    ("canonical", r'<link rel="canonical" href="([^"]+)"'),
    ("og:image", r'property="og:image" content="([^"]+)"'),
    ("image_src", r'<link rel="image_src" href="([^"]+)"'),
    ("h1", r"<h1[^>]*>([^<]*)</h1>"),
    ("plate-binom", r'class="plate-binom">([^<]*)<'),
    ("jsonld taxa", r'"@type": "Taxon"'),
]:
    m = re.search(pat, html)
    print("  %-12s %s" % (label, (m.group(1)[:70] if m and m.groups() else ("yes" if m else "MISSING"))))

print()
for path in ["/img/tiger-1920.jpg", "/img/panthera-tigris.svg", "/font/fraunces.woff2",
             "/robots.txt", "/_headers", "/sitemap.xml"]:
    st, b, h = get(path)
    print("%-28s %-4s %8d bytes  %s  %s" % (path, st, len(b), (h.get("content-type") or "")[:24],
                                            h.get("cache-control", "")[:34]))
