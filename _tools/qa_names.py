# -*- coding: utf-8 -*-
"""Spot-check the generated Chinese-name markup."""
import io
import json
import os
import re
import sys

sys.stdout.reconfigure(encoding="utf-8")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NAMES = json.load(open(os.path.join(ROOT, "data", "names-zh.json"), encoding="utf-8"))
SPEC = os.path.join(ROOT, "species")


def snippet(slug):
    p = os.path.join(SPEC, slug + ".html")
    h = open(p, encoding="utf-8").read()
    i = h.find('data-en="Chinese name"')
    return h[i - 40 : i + 420].replace("\n", " ")


for slug in ["macaca-mulatta", "canis-lupus", "orycteropus-afer", "marmosa-chachapoya"]:
    print("==", slug)
    print("  ", snippet(slug)[:420])

# whole-site checks
bad = 0
animalia = 0
rows_named = 0
rows_total = 0
for f in sorted(os.listdir(SPEC)):
    h = open(os.path.join(SPEC, f), encoding="utf-8").read()
    if 'data-en="Chinese name"' not in h:
        bad += 1
    if "动物界" in h:
        animalia += 1
print("\npages without a Chinese-name block:", bad)
print("pages containing 动物界:", animalia)

# a list page: do rows carry data-zh?
h = open(os.path.join(ROOT, "orders", "primates.html"), encoding="utf-8").read()
rows_total = h.count('class="row-sci"')
rows_named = h.count('class="row-en"><span data-en=')
print("order page primates: %d rows, %d with a Chinese name in the row" % (rows_total, rows_named))
