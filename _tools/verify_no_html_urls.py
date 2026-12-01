# -*- coding: utf-8 -*-
"""Any absolute .html URL left anywhere in the live pages (og, JSON-LD, share links)?"""
import re, sys, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
PAT = re.compile(r'worldmammals\.com[^"\'\s<]*\.html')
total = 0
for p in ("/", "/method", "/species/panthera-tigris"):
    req = urllib.request.Request("https://worldmammals.com" + p, headers={"User-Agent": UA})
    with urllib.request.urlopen(req, timeout=45) as r:
        h = r.read().decode("utf-8", "replace")
    hits = PAT.findall(h)
    total += len(hits)
    print("%-28s %d 处" % (p, len(hits)))
    for x in dict.fromkeys(hits):
        print("    ", x)
print("\n", "clean" if total == 0 else "%d left" % total)
sys.exit(0 if total == 0 else 1)
