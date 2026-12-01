# -*- coding: utf-8 -*-
"""Make a root-level copy of a nested page so the preview browser can load
../c.css. Preview scaffolding only: never shipped, never linted."""
import os, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
OUT = os.path.join(ROOT, "_preview")

if os.path.isdir(OUT):
    shutil.rmtree(OUT)
os.makedirs(OUT)

for f in ("c.css", "motion.js"):
    shutil.copy2(os.path.join(DIST, f), os.path.join(OUT, f))
for d in ("img", "font"):
    shutil.copytree(os.path.join(DIST, d), os.path.join(OUT, d))

src = open(os.path.join(DIST, "species", "panthera-tigris.html"), encoding="utf-8").read()
open(os.path.join(OUT, "tiger.html"), "w", encoding="utf-8").write(src.replace("../", ""))
print("wrote", os.path.join(OUT, "tiger.html"))
