# -*- coding: utf-8 -*-
"""Source C (gap filler): iNaturalist Chinese common names.

The v1 taxa endpoint lets us page through every species under Mammalia
(taxon 40151) with locale=zh-CN, 200 per page -- about 35 requests for the
whole class.  We keep the scientific name -> zh preferred_common_name map.

Used only where CoL China and Chinese Wikipedia are silent, and flagged as such
in the merged file, so the gap-filler layer can be dropped without a rebuild.

Output: _tools/inat_raw.json  {sci: zh_name}
"""
import json
import os
import sys
import time
import urllib.parse
import urllib.request

os.environ.setdefault("HTTP_PROXY", "http://127.0.0.1:10808")
os.environ.setdefault("HTTPS_PROXY", "http://127.0.0.1:10808")

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "inat_raw.json")
UA = {"User-Agent": "MammalAtlas/0.2 (taxonomy name check; contact: atlas@example.org)"}
API = "https://api.inaturalist.org/v1/taxa"


def page(n):
    q = urllib.parse.urlencode({
        "taxon_id": 40151, "rank": "species", "per_page": 200,
        "page": n, "locale": "zh-CN",
    })
    for attempt in range(4):
        try:
            req = urllib.request.Request(API + "?" + q, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            print("  retry page %d (%s)" % (n, e), flush=True)
            time.sleep(2 * (attempt + 1))
    return None


def main():
    out = {}
    n = 1
    while True:
        d = page(n)
        if not d or not d.get("results"):
            break
        if n == 1:
            print("total_results %s" % d.get("total_results"), flush=True)
        for t in d["results"]:
            nm = (t.get("preferred_common_name") or "").strip()
            sci = t.get("name") or ""
            if nm and sci:
                out[sci] = nm
        print("  page %d -> %d cumulative" % (n, len(out)), flush=True)
        if n * 200 >= d.get("total_results", 0):
            break
        n += 1
        time.sleep(0.4)

    json.dump(out, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    print("DONE %d species with a zh common name" % len(out), flush=True)


if __name__ == "__main__":
    main()
