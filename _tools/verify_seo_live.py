# -*- coding: utf-8 -*-
"""verify_seo_live.py — read the deployed pages the way a crawler does.

Not a lint of local files: it fetches the live URLs, parses what comes back,
and reports the facts Google and a generative engine would actually see.
"""
import json, re, sys, urllib.error, urllib.request
from html.parser import HTMLParser

sys.stdout.reconfigure(encoding="utf-8")
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
PAGES = [
    ("https://worldmammals.com/", "/"),
    ("https://worldmammals.com/method", "/method"),
    ("https://worldmammals.com/species/panthera-tigris", "/species/panthera-tigris"),
]


def get(url, raw=False):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        with urllib.request.urlopen(req, timeout=45) as r:
            b = r.read()
            return r.status, (b if raw else b.decode("utf-8", "replace")), dict(r.headers)
    except urllib.error.HTTPError as e:
        b = e.read()
        return e.code, (b if raw else b.decode("utf-8", "replace")), dict(e.headers)


class Probe(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title = ""
        self._t = False
        self.title_done = False
        self.meta = {}
        self.canon = ""
        self.h1 = 0
        self.ld = []
        self._ld = None
        self.times = []
        self.h2 = 0
        self.h3q = 0
        self.text = []

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == "title":
            self._t = True
        elif tag == "meta":
            k = a.get("name") or a.get("property") or ""
            if k:
                self.meta.setdefault(k.lower(), a.get("content", ""))
        elif tag == "link" and a.get("rel", "").lower() == "canonical":
            self.canon = a.get("href", "")
        elif tag == "h1":
            self.h1 += 1
        elif tag == "h2":
            self.h2 += 1
        elif tag == "time":
            self.times.append(a.get("datetime", ""))
        elif tag == "script" and a.get("type") == "application/ld+json":
            self._ld = []

    def handle_endtag(self, tag):
        if tag == "title":
            self._t = False
            self.title_done = True
        if tag == "script" and self._ld is not None:
            try:
                self.ld.append(json.loads("".join(self._ld)))
            except Exception as e:
                self.ld.append({"__error__": str(e)})
            self._ld = None

    def handle_data(self, d):
        if self._t and not self.title_done:
            self.title += d
        elif self._ld is not None:
            self._ld.append(d)
        elif d.strip():
            self.text.append(d)


def types_of(blocks):
    out = set()

    def rec(o):
        if isinstance(o, dict):
            t = o.get("@type")
            if isinstance(t, str):
                out.add(t)
            elif isinstance(t, list):
                out.update(t)
            for v in o.values():
                if isinstance(v, (dict, list)):
                    rec(v)
        elif isinstance(o, list):
            for x in o:
                rec(x)
    for b in blocks:
        rec(b)
    return out


ok_all = True
for url, want_path in PAGES:
    code, body, _ = get(url)
    pr = Probe()
    pr.feed(body)
    body_text = " ".join(pr.text)
    words = len(body_text.split())
    canon_ok = pr.canon.endswith(want_path) and not pr.canon.endswith(".html")
    ld_err = [b for b in pr.ld if "__error__" in b]
    kinds = types_of(pr.ld)
    ogw = pr.meta.get("og:image:width")
    results = [
        ("status", code == 200, code),
        ("canonical", canon_ok, pr.canon),
        ("title chars", 15 <= len(pr.title) <= 62, len(pr.title)),
        ("desc chars", 60 <= len(pr.meta.get("description", "")) <= 160,
         len(pr.meta.get("description", ""))),
        ("robots", "index" in pr.meta.get("robots", ""), pr.meta.get("robots", "")[:24]),
        ("one h1", pr.h1 == 1, pr.h1),
        ("JSON-LD parses", not ld_err, len(pr.ld)),
        ("schema types", len(kinds) >= 2, ",".join(sorted(kinds))),
        ("time datetime", any(re.match(r"^\d{4}-\d{2}", t) for t in pr.times), pr.times[:2]),
        ("og:image", pr.meta.get("og:image", "").startswith("https://"), pr.meta.get("og:image", "")),
        ("og dims", bool(ogw), "%sx%s" % (ogw, pr.meta.get("og:image:height"))),
        ("words", words >= 300, words),
    ]
    print("\n%s" % url)
    for name, good, val in results:
        ok_all = ok_all and good
        print("  %-16s %-4s %s" % (name, "ok" if good else "FAIL", val))

# the share card itself must be fetchable
img = None
for _, body, _ in [get(PAGES[0][0])]:
    m = re.search(r'<meta property="og:image" content="([^"]+)"', body)
    img = m.group(1) if m else None
if img:
    st, b, h = get(img, raw=True)
    print("\nshare card  %s  %s  %s  %.0f KB" % (
        st, h.get("Content-Type", "?"), len(b) and "bytes ok" or "empty", len(b) / 1024))
    ok_all = ok_all and st == 200

# llms.txt must describe the site
st, b, _ = get("https://worldmammals.com/llms.txt")
print("llms.txt    %s  %d bytes  %s" % (st, len(b), "mentions 6,904" if "6,904" in b else "MISSING FACTS"))
ok_all = ok_all and st == 200 and "6,904" in b

print("\nRESULT:", "PASS" if ok_all else "FAIL")
sys.exit(0 if ok_all else 1)
