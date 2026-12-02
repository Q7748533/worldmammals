"""What the site actually does with the browser: storage APIs and third parties.

The privacy page has to describe reality, so measure it rather than assume.
"""
import io
import re

ROOT = r"D:\雷达\mammal\proto"

js = io.open(ROOT + r"\motion.js", encoding="utf-8").read()
print("motion.js")
for k in ["localStorage", "sessionStorage", "document.cookie", "fetch(", "XMLHttpRequest",
          "navigator.", "new Image", "sendBeacon"]:
    print(f"  {k:16} {js.count(k)}")

print("\nexternal hosts referenced from HTML (src/href):")
for f in ["index.html", "method.html", "species.html"]:
    t = io.open(ROOT + "\\" + f, encoding="utf-8").read()
    hosts = sorted(set(re.findall(r'(?:src|href)="https?://([^/"]+)', t)))
    print(f"  {f:16} {hosts}")

print("\nany third-party <script src> or <img src> off-site?")
for f in ["index.html", "method.html", "species.html"]:
    t = io.open(ROOT + "\\" + f, encoding="utf-8").read()
    off = re.findall(r'(?:src|href)="https?://(?!worldmammals)([^/"]+)', t)
    print(f"  {f:16} {sorted(set(off))}")
