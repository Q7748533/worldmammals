import os, sys
sys.stdout.reconfigure(encoding="utf-8")
DIST = r"D:\雷达\mammal\dist"

# Pages parses _redirects on single spaces; two spaces left empty fields and the
# rule was silently ignored, so www served the site instead of redirecting.
content = ("# www is a redirect only; the canonical host is the apex\n"
           "https://www.worldmammals.com/* https://worldmammals.com/:splat 301\n")
open(os.path.join(DIST, "_redirects"), "w", encoding="utf-8", newline="\n").write(content)
print(repr(content))
