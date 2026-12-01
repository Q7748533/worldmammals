import os, sys
sys.stdout.reconfigure(encoding="utf-8")

DIST = r"D:\雷达\mammal\dist"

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
  h1 {
    margin:0; font-weight:300; font-size: clamp(2rem, 6vw, 3.2rem);
    line-height:1.02; letter-spacing:-.02em;
  }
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
    <a href="/species/panthera-tigris.html">Tiger</a>
  </nav>
  <span class="no">No. 404 &middot; worldmammals.com</span>
</main>
</body>
</html>
"""

SITEMAP = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
  <url>
    <loc>https://worldmammals.com/</loc>
    <lastmod>2026-12-02</lastmod>
    <changefreq>weekly</changefreq>
    <priority>1.0</priority>
  </url>
  <url>
    <loc>https://worldmammals.com/species/panthera-tigris.html</loc>
    <lastmod>2026-12-02</lastmod>
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>
</urlset>
"""

ROBOTS = "User-agent: *\nAllow: /\n\nSitemap: https://worldmammals.com/sitemap.xml\n"

open(os.path.join(DIST, "404.html"), "w", encoding="utf-8").write(NOT_FOUND)
open(os.path.join(DIST, "sitemap.xml"), "w", encoding="utf-8").write(SITEMAP)
open(os.path.join(DIST, "robots.txt"), "w", encoding="utf-8").write(ROBOTS)
print("wrote 404.html, sitemap.xml, robots.txt")

n = sum(len(f) for _, _, f in os.walk(DIST))
print("dist files:", n)
