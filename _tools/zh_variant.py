# -*- coding: utf-8 -*-
"""Traditional -> Simplified Chinese conversion using MediaWiki's own table.

We do not ship a conversion library: zh.wikipedia will convert arbitrary text for
us via action=parse&variant=zh-cn, and its table is the one the Chinese Wikipedia
community actually maintains (it also handles the 一简对多繁 cases that naive
character maps get wrong).  Results are cached so the merge step is offline and
repeatable.

Cache: _tools/zh_variant_cache.json  {traditional: simplified}
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request

os.environ.setdefault("HTTP_PROXY", "http://127.0.0.1:10808")
os.environ.setdefault("HTTPS_PROXY", "http://127.0.0.1:10808")

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "zh_variant_cache.json")
UA = {"User-Agent": "MammalAtlas/0.2 (name conversion; contact: atlas@example.org)"}
API = "https://zh.wikipedia.org/w/api.php?"
CHUNK = 200


def _convert_chunk(names):
    q = urllib.parse.urlencode({
        "action": "parse", "format": "json", "formatversion": "2",
        "prop": "text", "variant": "zh-cn", "contentmodel": "wikitext",
        "text": "\n".join(names),
    }).encode("utf-8")
    for attempt in range(4):
        try:
            # POST: a batch of names blows past the URL length limit
            req = urllib.request.Request(API, data=q,
                                         headers=dict(UA, **{"Content-Type":
                                                 "application/x-www-form-urlencoded"}))
            with urllib.request.urlopen(req, timeout=60) as r:
                d = json.loads(r.read().decode("utf-8"))
            html = d["parse"]["text"]
            txt = re.sub(r"<[^>]+>", "", html).replace("&amp;", "&")
            lines = [x.strip() for x in txt.split("\n")]
            lines = [x for x in lines if x]
            if len(lines) != len(names):
                return None
            return lines
        except Exception as e:  # noqa: BLE001
            print("  convert retry (%s)" % e, flush=True)
            time.sleep(2 * (attempt + 1))
    return None


def to_simplified(names, verbose=True):
    cache = {}
    if os.path.exists(CACHE):
        cache = json.load(open(CACHE, encoding="utf-8"))
    todo = [n for n in dict.fromkeys(names) if n and n not in cache]
    if verbose:
        print("convert: %d unique, %d cached, %d to convert" % (len(set(names)), len(cache), len(todo)),
              flush=True)
    for i in range(0, len(todo), CHUNK):
        chunk = todo[i : i + CHUNK]
        out = _convert_chunk(chunk)
        if out is None:  # fall back to one at a time for this chunk
            out = []
            for n in chunk:
                one = _convert_chunk([n])
                out.append(one[0] if one else n)
                time.sleep(0.2)
        for a, b in zip(chunk, out):
            cache[a] = b
        if verbose and i % (CHUNK * 5) == 0:
            print("  %d/%d" % (i + len(chunk), len(todo)), flush=True)
        time.sleep(0.5)
    json.dump(cache, open(CACHE, "w", encoding="utf-8"), ensure_ascii=False)
    return {n: cache.get(n, n) for n in names}


if __name__ == "__main__":
    # smoke test
    test = ["馬來穿山甲", "艾登堡長吻針鼴", "獅", "臺灣", "托馬斯侏食蟻獸", "長尾鼩"]
    out = to_simplified(test)
    for a in test:
        print(a, "->", out[a])
