import os, re, shutil, sys
sys.stdout.reconfigure(encoding="utf-8")

SRC = r"D:\雷达\mammal\proto"
DIST = r"D:\雷达\mammal\dist"

if os.path.isdir(DIST):
    shutil.rmtree(DIST)
os.makedirs(os.path.join(DIST, "species"))

for f in ["index.html", "c.css", "motion.js", "map.svg"]:
    shutil.copy2(os.path.join(SRC, f), os.path.join(DIST, f))

for d in ["font", "img"]:
    shutil.copytree(os.path.join(SRC, d), os.path.join(DIST, d))

# ---- species page lives one level down: fix relative paths ----
s = open(os.path.join(SRC, "species.html"), encoding="utf-8").read()
for a, b in [
    ('href="c.css"', 'href="../c.css"'),
    ('src="motion.js"', 'src="../motion.js"'),
    ('href="font/fraunces.woff2"', 'href="../font/fraunces.woff2"'),
    ('href="font/inter-tight.woff2"', 'href="../font/inter-tight.woff2"'),
    ('src="img/tiger-1920.jpg"', 'src="../img/tiger-1920.jpg"'),
    ('srcset="img/tiger-1100.jpg 1100w, img/tiger-1920.jpg 1920w"',
     'srcset="../img/tiger-1100.jpg 1100w, ../img/tiger-1920.jpg 1920w"'),
    ('img/panthera-tigris.svg', '../img/panthera-tigris.svg'),
]:
    s = s.replace(a, b)
open(os.path.join(DIST, "species", "panthera-tigris.html"), "w", encoding="utf-8").write(s)

# the canvas also needs the prefix
j = open(os.path.join(DIST, "motion.js"), encoding="utf-8").read()
j = j.replace('photo.src = "img/tiger-1920.jpg";', 'photo.src = (window.PHOTO_BASE || "img/") + "tiger-1920.jpg";')
open(os.path.join(DIST, "motion.js"), "w", encoding="utf-8").write(j)
s = s.replace('<script src="../motion.js"></script>',
              '<script>window.PHOTO_BASE = "../img/";</script>\n<script src="../motion.js"></script>')
open(os.path.join(DIST, "species", "panthera-tigris.html"), "w", encoding="utf-8").write(s)

open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8").write(
    "User-agent: *\nAllow: /\n")

open(os.path.join(DIST, "_headers"), "w", encoding="utf-8").write(
    "/*\n"
    "  X-Content-Type-Options: nosniff\n"
    "  Referrer-Policy: strict-origin-when-cross-origin\n"
    "\n"
    "/font/*\n"
    "  Cache-Control: public, max-age=31536000, immutable\n"
    "\n"
    "/img/*\n"
    "  Cache-Control: public, max-age=604800\n")

n = sum(len(files) for _, _, files in os.walk(DIST))
size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(DIST) for f in fs)
print("dist files:", n, "| %.1f MB" % (size / 1048576))
for root, dirs, files in os.walk(DIST):
    rel = os.path.relpath(root, DIST)
    if rel == ".":
        print("  ./", ", ".join(sorted(files)))
