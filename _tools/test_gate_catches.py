# -*- coding: utf-8 -*-
"""Prove the guard, not just the fix: reintroduce the bug in a scratch copy and
confirm seo_lint refuses to pass it."""
import os, re, shutil, subprocess, sys
sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
TMP = os.path.join(ROOT, "_linttest")

if os.path.isdir(TMP):
    shutil.rmtree(TMP)
shutil.copytree(DIST, TMP)

p = os.path.join(TMP, "method.html")
s = open(p, encoding="utf-8").read()
s2 = s.replace('href="https://worldmammals.com/method"',
               'href="https://worldmammals.com/method.html"')
assert s2 != s, "could not inject the regression"
open(p, "w", encoding="utf-8").write(s2)
print("injected: canonical of /method now ends in .html\n")

r = subprocess.run([sys.executable, os.path.join(ROOT, "_tools", "seo_lint.py"), TMP],
                   capture_output=True, text=True, encoding="utf-8", errors="replace")
for line in r.stdout.splitlines():
    if "S09" in line or line.startswith("RESULT") or line.startswith("BLOCKED"):
        print(" ", line.strip())
print("\nexit code:", r.returncode, "(1 = build would be blocked)")

shutil.rmtree(TMP)
sys.exit(0 if r.returncode == 1 else 1)
