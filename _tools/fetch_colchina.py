# -*- coding: utf-8 -*-
"""Source B: Chinese names from the national checklist (Catalogue of Life China).

Queries the public species-detail page service for every mammal in our dataset
that occurs in China / Taiwan / Hong Kong / Macao:

    http://www.sp2000.org.cn/pageservices/species/accceptedName/{name}/zh

...and records the 中文名 plus any 别名 the checklist lists.

Why not the 2021 中国兽类名录 PDF: its CJK text layer uses subset fonts with no
ToUnicode map, so the table cannot be extracted without OCR.  CoL China is the
same national checklist, maintained by the same institute (IOZ, CAS), released
annually, and machine-readable.

Output: _tools/colchina_raw.json  {sci: {"zh": str|None, "aliases": [str]}}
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
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "colchina_raw.json")
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36"}
BASE = "http://www.sp2000.org.cn/pageservices/species/accceptedName/%s/zh"
CJK = re.compile(r"[\u4e00-\u9fff]")


def html(sci):
    url = BASE % urllib.parse.quote(sci)
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=45) as r:
                return r.read().decode("utf-8", "ignore")
        except Exception as e:  # noqa: BLE001
            time.sleep(1.5 * (attempt + 1))
            if attempt == 3:
                print("  FAIL %s (%s)" % (sci, e), flush=True)
    return None


def _block(h, title):
    """The <td> that follows a details_title cell, and nothing beyond it."""
    i = h.find('details_title">' + title)
    if i < 0:
        return ""
    end = h.find("</td>", i)
    return h[i:end] if end > i else h[i : i + 3000]


def parse(h):
    """中文名 block -> first CJK span; 别名 block -> list of CJK alias names."""
    if not h:
        return None, []
    zh = None
    seg = _block(h, "中文名")
    if seg:
        for m in re.finditer(r"<sapn>\s*([^<]+?)\s*</sapn>", seg):
            t = m.group(1).strip()
            if CJK.search(t) and "(" not in t:
                zh = t
                break
    aliases = []
    seg = _block(h, "别名")
    if seg:
        for m in re.finditer(r"<sapn>\s*([^<]+?)\s*</sapn>", seg):
            t = m.group(1).strip()
            if CJK.search(t) and "(" not in t and t != zh:
                aliases.append(t)
    # de-dup, keep order
    seen = set()
    aliases = [a for a in aliases if not (a in seen or seen.add(a))]
    return zh, aliases[:8]


def main():
    species = json.load(open(os.path.join(ROOT, "data", "species.json"), encoding="utf-8"))
    targets = [s["sci"] for s in species
               if any(c in ("China", "Taiwan", "Hong Kong", "Macao", "Macau") for c in s["countries"])]
    done = {}
    if os.path.exists(OUT):
        done = json.load(open(OUT, encoding="utf-8"))
    todo = [n for n in targets if n not in done]
    print("china-region %d, done %d, todo %d" % (len(targets), len(done), len(todo)), flush=True)

    # The detail page takes 6-8 s server-side, so fetch a few in parallel.
    from concurrent.futures import ThreadPoolExecutor, as_completed

    def work(sci):
        zh, aliases = parse(html(sci))
        return sci, zh, aliases

    with ThreadPoolExecutor(max_workers=6) as pool:
        futs = [pool.submit(work, s) for s in todo]
        for k, f in enumerate(as_completed(futs)):
            sci, zh, aliases = f.result()
            done[sci] = {"zh": zh, "aliases": aliases}
            if k % 25 == 0:
                print("  %d/%d  %s -> %s" % (k, len(todo), sci, zh), flush=True)
                json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)

    json.dump(done, open(OUT, "w", encoding="utf-8"), ensure_ascii=False)
    hit = sum(1 for v in done.values() if v["zh"])
    print("DONE %d names, with 中文名 %d (%.1f%%)" % (len(done), hit, 100.0 * hit / max(1, len(done))),
          flush=True)


if __name__ == "__main__":
    main()
