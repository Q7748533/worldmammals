# -*- coding: utf-8 -*-
"""Canonical URLs carry no .html: Cloudflare Pages 308-redirects /x.html to /x.

Pointing a canonical, an og:url, a sitemap entry or an internal link at the
redirecting form is a self-inflicted canonicalisation error, so every one of
them is rewritten to the extensionless form here.
"""
import os, sys
sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROTO = os.path.join(ROOT, "proto")

RULES = [
    # absolute URLs in canonical / og / JSON-LD / share links
    ("https://worldmammals.com/species/panthera-tigris.html",
     "https://worldmammals.com/species/panthera-tigris"),
    ("https://worldmammals.com/method.html", "https://worldmammals.com/method"),
    # internal links: root-absolute, so a page one level down behaves the same
    ('href="../index.html#realms"', 'href="/#realms"'),
    ('href="../index.html#countries"', 'href="/#countries"'),
    ('href="../index.html#orders"', 'href="/#orders"'),
    ('href="../index.html"', 'href="/"'),
    ('href="../method.html"', 'href="/method"'),
    ('href="method.html"', 'href="/method"'),
]

for name in ("index.html", "species.html", "method.html"):
    p = os.path.join(PROTO, name)
    if not os.path.exists(p):
        continue
    s = open(p, encoding="utf-8").read()
    before = s
    hits = []
    for a, b in RULES:
        n = s.count(a)
        if n:
            hits.append("%s x%d" % (a.split("/")[-1][:40], n))
            s = s.replace(a, b)
    open(p, "w", encoding="utf-8").write(s)
    left = s.count(".html")
    print("%-16s changed=%s  .html left=%d  %s" % (name, s != before, left, ", ".join(hits)))
