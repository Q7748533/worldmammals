# -*- coding: utf-8 -*-
"""How many of the 6,904 species have a usable free photograph?

Sampling method: take a random sample of species, ask Wikimedia Commons for
bitmap files whose title contains the binomial, and accept the species as
"covered" if at least one hit carries a CC0 / CC BY / CC BY-SA / public-domain
licence and is at least 1000 px wide. Title matching is conservative: a file
titled "Panthera onca ..." almost always depicts the species, but photos filed
under a common name are missed, so the result is a lower bound.

Output: _tools/photo_coverage.json
"""
import json
import os
import random
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor, as_completed

os.environ.setdefault("HTTP_PROXY", "http://127.0.0.1:10808")
os.environ.setdefault("HTTPS_PROXY", "http://127.0.0.1:10808")

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "photo_coverage.json")
UA = {"User-Agent": "MammalAtlas/0.2 (coverage check; contact atlas@example.org)"}
OK_LIC = ("cc0", "cc by", "cc-by", "public domain")
SAMPLE = 160


def commons(sci):
    q = {
        "action": "query", "format": "json", "formatversion": "2",
        "generator": "search",
        "gsrsearch": 'intitle:"%s" filetype:bitmap' % sci,
        "gsrnamespace": "6", "gsrlimit": "12",
        "prop": "imageinfo", "iiprop": "url|size|extmetadata",
    }
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(q)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=45) as r:
                d = json.loads(r.read().decode())
            break
        except Exception:  # noqa: BLE001
            time.sleep(1.5 * (attempt + 1))
            d = None
    if not d:
        return None
    pages = (d.get("query") or {}).get("pages") or []
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        md = ii.get("extmetadata") or {}
        lic = ((md.get("LicenseShortName") or {}).get("value") or "").lower()
        if ii.get("width", 0) < 1000:
            continue
        if any(k in lic for k in OK_LIC):
            return p["title"]
    return ""


def main():
    sp = json.load(open(os.path.join(ROOT, "data", "species.json"), encoding="utf-8"))
    random.seed(20261129)
    sample = random.sample(sp, SAMPLE)
    hits, miss = {}, []
    with ThreadPoolExecutor(max_workers=4) as pool:
        futs = {pool.submit(commons, s["sci"]): s for s in sample}
        for n, f in enumerate(as_completed(futs)):
            s = futs[f]
            try:
                res = f.result()
            except Exception:  # noqa: BLE001
                res = None
            if res:
                hits[s["sci"]] = {"order": s["order"], "title": res}
            else:
                miss.append(s["sci"])
            if n % 20 == 0:
                print("  %d/%d  covered %d" % (n, SAMPLE, len(hits)), flush=True)

    by_order = Counter()
    tot_order = Counter()
    for s in sample:
        tot_order[s["order"]] += 1
        if s["sci"] in hits:
            by_order[s["order"]] += 1

    report = {
        "sample": SAMPLE,
        "covered": len(hits),
        "percent": round(100.0 * len(hits) / SAMPLE, 1),
        "failed_requests": len(miss),
        "by_order": {o: [by_order[o], tot_order[o]] for o in sorted(tot_order, key=lambda x: -tot_order[x])},
        "examples": {k: v["title"] for k, v in list(hits.items())[:10]},
    }
    json.dump(report, open(OUT, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("COVERED %d/%d = %.1f%%" % (len(hits), SAMPLE, report["percent"]), flush=True)
    for o, (a, b) in list(report["by_order"].items())[:12]:
        print("  %-18s %3d/%3d" % (o, a, b), flush=True)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main()
