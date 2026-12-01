# -*- coding: utf-8 -*-
"""Source A: Chinese Wikipedia names for mammal species.

For every scientific name in data/species.json, ask the English Wikipedia
(where the scientific name is normally a redirect to the common-name article)
for its zh interlanguage link.  The zh article title is the Chinese common name.

Output: _tools/zh_wiki_raw.json  {sci: {"en": <en title or None>, "zh": <zh title or None>}}
Resumable: re-running skips names already in the output file.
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
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "zh_wiki_raw.json")
UA = {"User-Agent": "MammalAtlas/0.2 (taxonomy name check; contact: atlas@example.org)"}
API = "https://en.wikipedia.org/w/api.php"
BATCH = 50


def api(titles):
    q = {
        "action": "query",
        "format": "json",
        "formatversion": "2",
        "redirects": "1",
        "prop": "langlinks",
        "lllang": "zh",
        "lllimit": "500",
        "titles": "|".join(titles),
    }
    url = API + "?" + urllib.parse.urlencode(q)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=60) as r:
                return json.loads(r.read().decode("utf-8"))
        except Exception as e:  # noqa: BLE001
            wait = 2 * (attempt + 1)
            print("  retry %d after %s (%s)" % (attempt + 1, wait, e), flush=True)
            time.sleep(wait)
    return None


def main():
    species = json.load(open(os.path.join(ROOT, "data", "species.json"), encoding="utf-8"))
    names = [s["sci"] for s in species]
    done = {}
    if os.path.exists(OUT):
        done = json.load(open(OUT, encoding="utf-8"))
    todo = [n for n in names if n not in done]
    print("total %d, already %d, todo %d" % (len(names), len(done), len(todo)), flush=True)

    for i in range(0, len(todo), BATCH):
        chunk = todo[i : i + BATCH]
        data = api(chunk)
        if not data:
            print("  FAILED chunk at %d" % i, flush=True)
            continue
        q = data.get("query", {})
        pages = {p["title"]: p for p in q.get("pages", [])}
        mapping = {}
        for n in q.get("normalized", []):
            mapping[n["from"]] = n["to"]
        for r in q.get("redirects", []):
            mapping[r["from"]] = r["to"]

        def resolve(t):
            seen = set()
            while t in mapping and t not in seen:
                seen.add(t)
                t = mapping[t]
            return t

        for sci in chunk:
            fin = resolve(sci)
            p = pages.get(fin)
            if not p or p.get("missing"):
                done[sci] = {"en": None, "zh": None}
                continue
            ll = p.get("langlinks") or []
            done[sci] = {"en": p["title"], "zh": ll[0]["title"] if ll else None}

        if (i // BATCH) % 10 == 0:
            print("  %d/%d" % (i + len(chunk), len(todo)), flush=True)
            json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
        time.sleep(0.25)

    json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    hit = sum(1 for v in done.values() if v["zh"])
    en_only = sum(1 for v in done.values() if v["en"] and not v["zh"])
    none = sum(1 for v in done.values() if not v["en"])
    print("DONE: %d names; zh=%d (%.1f%%); en-no-zh=%d; no-en-article=%d"
          % (len(done), hit, 100.0 * hit / max(1, len(done)), en_only, none), flush=True)


if __name__ == "__main__":
    main()
