# -*- coding: utf-8 -*-
"""Header check: a stray x-robots-tag: noindex would de-index the whole site."""
import sys, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
UA = "Mozilla/5.0 (compatible; worldmammals-check/1.0)"
for url in ("https://worldmammals.com/", "https://worldmammals.com/method",
            "https://worldmammals.com/species/panthera-tigris",
            "https://worldmammals.com/llms.txt"):
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=30) as r:
        h = {k.lower(): v for k, v in r.headers.items()}
    xr = h.get("x-robots-tag", "(none)")
    print("%-46s %s  x-robots-tag=%s  cache=%s" % (
        url.replace("https://worldmammals.com", ""), r.status, xr,
        h.get("cache-control", "-")))
