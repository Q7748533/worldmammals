# -*- coding: utf-8 -*-
"""build_dist.py — assemble the deployable site, then run the publishing gate.

Nothing reaches GitHub unless seo_lint.py returns 0. The gate is not advisory:
this script exits non-zero on any hard failure, so a page that is thin, links
to nothing, hides text, or cannot be quoted by a generative engine never ships.
"""
import os, re, shutil, subprocess, sys, hashlib

sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "proto")
DIST = os.path.join(ROOT, "dist")
SITE = "https://worldmammals.com"
LAST_REVIEWED = "2026-12-02"
IMG = "https://img.worldmammals.com"

# ---------------------------------------------------------------- copy tree --
if os.path.isdir(DIST):
    shutil.rmtree(DIST)
os.makedirs(os.path.join(DIST, "species"))

for f in ["index.html", "method.html", "privacy.html", "licences.html", "terms.html",
          "contact.html", "c.css", "motion.js", "map.svg"]:
    shutil.copy2(os.path.join(SRC, f), os.path.join(DIST, f))

# cards/ are uploaded to R2, not served from Pages; the working .png plates are not shipped
for d in ["font", "img"]:
    shutil.copytree(os.path.join(SRC, d), os.path.join(DIST, d),
                    ignore=shutil.ignore_patterns("cards", "*.png"))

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
    ('<script src="../motion.js"></script>',
     '<script>window.PHOTO_BASE = "../img/";</script>\n<script src="../motion.js"></script>'),
]:
    s = s.replace(a, b)
open(os.path.join(DIST, "species", "panthera-tigris.html"), "w", encoding="utf-8").write(s)

j = open(os.path.join(DIST, "motion.js"), encoding="utf-8").read()
j = j.replace('photo.src = "img/tiger-1920.jpg";',
              'photo.src = (window.PHOTO_BASE || "img/") + "tiger-1920.jpg";')
open(os.path.join(DIST, "motion.js"), "w", encoding="utf-8").write(j)

# ------------------------------------------------------------ cache busting --
# c.css and motion.js keep their filenames across deploys, so a reader can hold
# an old copy while the HTML has already moved on — that is how a redesign went
# unseen. Pages ignores our Cache-Control on these two (the live response says
# max-age=14400), so the version goes in the URL instead: the HTML revalidates
# every time and always points at the stylesheet it was built against.
_stamp = {}
for f in ("c.css", "motion.js"):
    with open(os.path.join(DIST, f), "rb") as fh:
        _stamp[f] = hashlib.sha1(fh.read()).hexdigest()[:8]
    print("cache-bust %-10s ?v=%s" % (f, _stamp[f]))

LINKED = re.compile(r'(?P<attr>href|src)="(?P<lead>\.\./)?(?P<file>c\.css|motion\.js)"')


def _bust(m):
    return '%s="%s%s?v=%s"' % (m.group("attr"), m.group("lead") or "",
                               m.group("file"), _stamp[m.group("file")])


for dirpath, _, files in os.walk(DIST):
    for name in files:
        if not name.endswith(".html"):
            continue
        path = os.path.join(dirpath, name)
        html = open(path, encoding="utf-8").read()
        new = LINKED.sub(_bust, html)
        if new != html:
            open(path, "w", encoding="utf-8", newline="\n").write(new)

# ------------------------------------------------------------ 404 and error --
NOT_FOUND = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Not in the collection — World Mammals</title>
<meta name="robots" content="noindex, follow">
<style>
  :root { --bone:#f4f0e6; --ink:#11140f; --brass:#785a1e; --line:#d8d0be; --muted:#6b695c; }
  * { box-sizing: border-box; }
  body {
    margin:0; min-height:100svh; display:grid; place-items:center;
    background:var(--bone); color:var(--ink);
    font-family: Georgia, "Times New Roman", serif; font-size:17px; line-height:1.6;
    padding: 40px 24px;
  }
  main { max-width: 46ch; width: 100%; }
  .rule { width: 46px; height: 1px; background: var(--brass); margin-bottom: 22px; }
  .k {
    display:block; margin-bottom:10px; font-family: ui-sans-serif, system-ui, Arial, sans-serif;
    font-size:12px; font-weight:600; letter-spacing:.22em; text-transform:uppercase; color:var(--brass);
  }
  h1 { margin:0; font-weight:300; font-size: clamp(2rem, 6vw, 3.2rem); line-height:1.02; letter-spacing:-.02em; }
  p { margin: 18px 0 0; color:#2a2f26; }
  .no { font-family: ui-sans-serif, system-ui, Arial, sans-serif; font-size:12px;
        letter-spacing:.16em; text-transform:uppercase; color:var(--muted); margin-top:26px;
        padding-top:18px; border-top:1px solid var(--line); display:block; }
  a { color: inherit; }
  .links { margin-top: 26px; display:flex; gap: 24px; flex-wrap: wrap;
           font-family: ui-sans-serif, system-ui, Arial, sans-serif; font-size:14px; }
  .links a { text-decoration:none; border-bottom:1px solid var(--brass); padding-bottom:2px; }
</style>
</head>
<body>
<main>
  <div class="rule"></div>
  <span class="k">World Mammals</span>
  <h1>Not in the collection</h1>
  <p>There is no specimen at this address. It may have been renamed,
     or it is a species we have not catalogued yet.</p>
  <nav class="links">
    <a href="/">All species</a>
    <a href="/method">Method</a>
    <a href="/species/panthera-tigris">Tiger</a>
  </nav>
  <span class="no">No. 404 &middot; worldmammals.com</span>
</main>
</body>
</html>
"""
open(os.path.join(DIST, "404.html"), "w", encoding="utf-8").write(NOT_FOUND)

# ------------------------------------------------------------------ sitemap --
# Cloudflare Pages 308-redirects /x.html to /x. The canonical form is therefore
# the extensionless URL, and every internal link uses it: no redirect hop.
def url_for(rel):
    if rel == "index.html":
        return SITE + "/"
    if rel.endswith("/index.html"):
        return SITE + "/" + rel[:-len("/index.html")] + "/"
    return SITE + "/" + (rel[:-5] if rel.endswith(".html") else rel)


pages = [("index.html", "1.0", "weekly"), ("method.html", "0.5", "monthly"),
         ("privacy.html", "0.3", "yearly"), ("licences.html", "0.3", "yearly"),
         ("terms.html", "0.3", "yearly"), ("contact.html", "0.3", "yearly")]
for root, _, files in os.walk(os.path.join(DIST, "species")):
    for f in sorted(files):
        if f.endswith(".html"):
            pages.append((os.path.relpath(os.path.join(root, f), DIST).replace("\\", "/"),
                          "0.8", "monthly"))

sm = ['<?xml version="1.0" encoding="UTF-8"?>',
      '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">']
for rel, pri, chg in pages:
    sm.append("  <url>\n    <loc>%s</loc>\n    <lastmod>%s</lastmod>\n"
              "    <changefreq>%s</changefreq>\n    <priority>%s</priority>\n  </url>"
              % (url_for(rel), LAST_REVIEWED, chg, pri))
sm.append("</urlset>\n")
open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8").write("\n".join(sm))

# ------------------------------------------------------------------- robots --
open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8").write("""# Everything here may be crawled, including the crawlers that quote pages in
# answers. Being quotable is the point; a blocked crawler cannot cite us.
User-agent: *
Allow: /

User-agent: GPTBot
Allow: /

User-agent: OAI-SearchBot
Allow: /

User-agent: ChatGPT-User
Allow: /

User-agent: ClaudeBot
Allow: /

User-agent: Claude-User
Allow: /

User-agent: Claude-SearchBot
Allow: /

User-agent: PerplexityBot
Allow: /

User-agent: Perplexity-User
Allow: /

User-agent: Google-Extended
Allow: /

User-agent: Applebot-Extended
Allow: /

User-agent: CCBot
Allow: /

Sitemap: %s/sitemap.xml
""" % SITE)

# ----------------------------------------------------------------- llms.txt --
ll = ["# World Mammals", "",
      "> A world atlas of every mammal species recognised by science: 6,904 species in 27 orders",
      "> and 169 families, recorded from 232 countries. One page per species, with taxonomy,",
      "> measured size, range, conservation status and observation records.", "",
      "This file describes the site for language models and agents. Pages are static HTML:",
      "no content requires JavaScript, nothing is behind a login or a modal. URLs carry no",
      "file extension; /species/x.html redirects to /species/x.", "",
      "## What this site is", "",
      "- 6,904 species, defined by the Mammal Diversity Database v2.5 — not a selection.",
      "- One canonical URL per species, in English, at /species/<genus>-<species>.",
      "- Every figure on a page names its source in a visible line beside it.",
      "- A species page exists only if it has a licensed photograph and at least three",
      "  measured values. Unpublished species return 404 and are absent from the sitemap.", "",
      "## Pages", "",
      "- [Method and sources](%s/method): the provenance of every figure, and the rule that" % SITE,
      "  decides when a species page may be published",
      "- [All species](%s/): index by realm, country and order" % SITE]
for rel, _, _ in pages:
    if rel.startswith("species/"):
        slug = rel[len("species/"):-5]
        ll.append("- [%s](%s)" % (slug.replace("-", " ").title(), url_for(rel)))
ll += ["",
       "## Data sources", "",
       "- Taxonomy, distribution, IUCN status: Mammal Diversity Database v2.5, CC BY 4.0 —",
       "  https://www.mammaldiversity.org/",
       "- Measurements (mass, length, longevity, litter, gestation, home range): PanTHERIA,",
       "  Jones et al., Ecology 90(9), 2009 — https://esapubs.org/archive/ecol/E090/184/",
       "- Observation records: iNaturalist research-grade, all years to December 2026 —",
       "  https://www.inaturalist.org/",
       "- Descriptions: Wikipedia, CC BY-SA 4.0, attributed on each page", "",
       "## Coverage, stated honestly", "",
       "- Body mass is available for 43% of species; mass and diet together for 25%.",
       "- A country in a range list means native presence, not occupancy of the whole territory.",
       "- A measurement is a species mean; individuals fall outside it.",
       "- An iNaturalist count measures observer attention, not abundance.", "",
       "## Licence", "",
       "- Site text and page structure: CC BY 4.0.",
       "- Taxonomy and distribution: CC BY 4.0, Mammal Diversity Database.",
       "- Descriptions: CC BY-SA 4.0, Wikipedia, attributed per page.",
       "- Photographs: the licence credited beside each image.", "",
       "## Contact", "",
       "- Corrections and reuse: see %s/method" % SITE, ""]
open(os.path.join(DIST, "llms.txt"), "w", encoding="utf-8").write("\n".join(ll))

# ------------------------------------------------------------------ headers --
open(os.path.join(DIST, "_headers"), "w", encoding="utf-8").write(
    "/*\n"
    "  X-Content-Type-Options: nosniff\n"
    "  Referrer-Policy: strict-origin-when-cross-origin\n"
    "\n"
    "/font/*\n"
    "  Cache-Control: public, max-age=31536000, immutable\n"
    "\n"
    "/img/*\n"
    "  Cache-Control: public, max-age=604800\n"
    "\n"
    # c.css and motion.js are shared by every page and cannot be fingerprinted in
    # hand-written HTML, so a long max-age strands returning readers on a stale
    # stylesheet. Revalidate every time; the ETag makes it a 304.
    # Paths listed one by one: Pages does not honour a suffix glob like /*.css.
    "/c.css\n"
    "  Cache-Control: public, max-age=0, must-revalidate\n"
    "\n"
    "/motion.js\n"
    "  Cache-Control: public, max-age=0, must-revalidate\n"
    "\n"
    "/llms.txt\n"
    "  Content-Type: text/plain; charset=utf-8\n")

n = sum(len(files) for _, _, files in os.walk(DIST))
size = sum(os.path.getsize(os.path.join(r, f)) for r, _, fs in os.walk(DIST) for f in fs)
print("dist: %d files, %.1f MB" % (n, size / 1048576))

# ------------------------------------------------------------------- gate --
print("\n" + "=" * 66)
print("PUBLISHING GATE — seo_lint.py")
print("=" * 66)
rc = subprocess.call([sys.executable, os.path.join(ROOT, "_tools", "seo_lint.py"), DIST])
if rc != 0:
    print("\nBUILD BLOCKED: fix the hard failures above. Nothing was pushed.")
sys.exit(rc)
