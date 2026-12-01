# -*- coding: utf-8 -*-
"""Pass 2: SVG map hotspots. <a href="#"> wrappers around <path> are not links."""
import re, pathlib, sys
sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT = pathlib.Path(__file__).resolve().parent.parent
p = ROOT / "proto" / "index.html"
s = p.read_text("utf-8")
before = s

s = re.sub(r'<a href="#" aria-label="([^"]*)">([\s\S]*?)</a>',
           r'<g role="img" aria-label="\1">\2</g>', s)

p.write_text(s, "utf-8")
left = len(re.findall(r'<a[^>]*href="#"', s))
print("changed:", s != before, "| remaining a[href='#']:", left)
print("g hotspots:", len(re.findall(r'<g role="img" aria-label=', s)))
