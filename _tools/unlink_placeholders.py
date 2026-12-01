# -*- coding: utf-8 -*-
"""Remove placeholder href="#" links.

A tile whose destination does not exist yet is not a link. It is a div.
Publishing the link before the page exists is a soft 404 and a crawl-waste
signal; the gate (seo_lint.py, rule S25) refuses to ship one.
"""
import re, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
p = ROOT / "proto" / "index.html"
s = p.read_text("utf-8")
before = s

# 1. realm cards: <a class="realm-card" href="#"> ... </a>  ->  <div class="realm-card"> ... </div>
s = re.sub(r'<a class="realm-card" href="#">([\s\S]*?)</a>', r'<div class="realm-card">\1</div>', s)

# 2. order / country rows
s = re.sub(r'<a href="#">(<span>[^<]*</span><span[^>]*>[^<]*</span>)</a>', r'<div>\1</div>', s)

# 3. brand marks point at the real homepage
s = re.sub(r'<a class="mark" href="#">', '<a class="mark" href="/">', s)
s = re.sub(r'<a class="brand" href="#">', '<a class="brand" href="/">', s)

p.write_text(s, "utf-8")
left = re.findall(r'<a[^>]*href="#"', s)
print("rewritten:", s != before, "| remaining href=\"#\":", len(left))
for m in re.finditer(r".{60}href=\"#\".{80}", s):
    print("  ...", m.group(0).replace("\n", " ").strip())
