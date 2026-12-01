# -*- coding: utf-8 -*-
"""Build the Mammalia atlas from the Mammal Diversity Database export.

Reads  MDD.zip  (MDD/MDD_v2.5_6904species.csv)
Writes data/*.json, index.html, realms/, countries/, orders/, species/
"""
import csv, io, json, math, os, re, sys, zipfile, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TOOLS = os.path.join(ROOT, "_tools")
DATA = os.path.join(ROOT, "data")
os.makedirs(DATA, exist_ok=True)
sys.path.insert(0, TOOLS)
import subspecies as SS  # noqa: E402  (MDD packs every subspecies into one string)

LIMIT = int(os.environ.get("SPECIES_LIMIT", "0"))  # 0 = all

E = html.escape

# ---------------------------------------------------------------- load MDD

z = zipfile.ZipFile(os.path.join(ROOT, "MDD.zip"))
raw = z.read("MDD/MDD_v2.5_6904species.csv").decode("utf-8", "replace")
rows = list(csv.DictReader(io.StringIO(raw)))

def clean(v):
    v = (v or "").strip()
    return "" if v in ("NA", "") else v

def splitlist(v, sep="|"):
    v = clean(v)
    if not v:
        return []
    out = []
    for part in v.split(sep):
        p = part.strip().rstrip("?").strip()
        if p and p not in out:
            out.append(p)
    return out

REALM_SLUG = {
    "Afrotropic": "afrotropic",
    "Australasia": "australasia",
    "Indomalaya": "indomalaya",
    "Nearctic": "nearctic",
    "Neotropic": "neotropic",
    "Palearctic": "palearctic",
    "Marine": "marine",
    "Oceania": "oceania",
}
REALM_ZH = {
    "Afrotropic": "非洲热带界",
    "Australasia": "澳新区",
    "Indomalaya": "印度马来界",
    "Nearctic": "新北界",
    "Neotropic": "新热带界",
    "Palearctic": "古北界",
    "Marine": "海洋界",
    "Oceania": "大洋洲界",
}
REALM_NOTE = {
    "Afrotropic": "Sub-Saharan Africa and Madagascar",
    "Australasia": "Australia, New Guinea and island Melanesia",
    "Indomalaya": "South and South-East Asia",
    "Nearctic": "North America north of Mexico",
    "Neotropic": "South America, Central America and the Caribbean",
    "Palearctic": "Eurasia and North Africa",
    "Marine": "Open ocean and coastal waters",
    "Oceania": "Pacific islands",
}
REALM_NOTE_ZH = {
    "Afrotropic": "撒哈拉以南非洲与马达加斯加",
    "Australasia": "澳大利亚、新几内亚与美拉尼西亚群岛",
    "Indomalaya": "南亚与东南亚",
    "Nearctic": "墨西哥以北的北美洲",
    "Neotropic": "南美洲、中美洲与加勒比",
    "Palearctic": "欧亚大陆与北非",
    "Marine": "开阔洋面与近岸水域",
    "Oceania": "太平洋岛屿",
}

def norm_realm(r):
    if r.startswith("Oceania"):
        return "Oceania"
    return r

records = []
for r in rows:
    sci = clean(r["sciName"]).replace("_", " ")
    if not sci:
        continue
    realms = [norm_realm(x) for x in splitlist(r["biogeographicRealm"])]
    realms = [x for x in realms if x in REALM_SLUG]
    iucn = clean(r["iucnStatus"])
    iucn = iucn.split(" (")[0].strip() if iucn else ""
    author = clean(r["authoritySpeciesAuthor"])
    year = clean(r["authoritySpeciesYear"])
    parens = clean(r["authorityParentheses"]) == "1"
    authority = ""
    if author or year:
        authority = "%s, %s" % (author, year) if author and year else (author or year)
        if parens and authority:
            authority = "(%s)" % authority
    rec = {
        "id": clean(r["id"]),
        "sci": sci,
        "en": clean(r["mainCommonName"]),
        "other": splitlist(r["otherCommonNames"]),
        "order": clean(r["order"]),
        "family": clean(r["family"]),
        "genus": clean(r["genus"]),
        "authority": authority,
        "realms": realms,
        "countries": splitlist(r["countryDistribution"]),
        "continents": [c.replace(" (Continent)", "") for c in splitlist(r["continentDistribution"])],
        "subregions": clean(r["subregionDistribution"]),
        "iucn": iucn,
        "extinct": clean(r["extinct"]) == "1",
        "domestic": clean(r["domestic"]) == "1",
        "flagged": clean(r["flagged"]) == "1",
        "notes": clean(r["distributionNotes"]),
        "notesCite": clean(r["distributionNotesCitation"]).split("|")[0],
        "typeLocality": clean(r["typeLocality"]),
        "phylosort": int(clean(r["phylosort"]) or 0),
        "subspecies": splitlist(r["subspecies"]),
    }
    rec["slug"] = sci.lower().replace(" ", "-").replace(".", "")
    records.append(rec)

records.sort(key=lambda x: x["phylosort"])
print("records", len(records))

# ---------------------------------------------------------------- chinese names
# Built by _tools/build_names_zh.py from CoL China + Chinese Wikipedia +
# iNaturalist, merged with a fixed priority order.  Absent species simply have
# no entry: we do not invent or machine-translate a name.
NAMES = {}
_np = os.path.join(DATA, "names-zh.json")
if os.path.exists(_np):
    NAMES = json.load(open(_np, encoding="utf-8"))
print("zh names", len(NAMES))

SRC_LABEL = {
    "col": ("Catalogue of Life China 2026",
            "中国生物物种名录（2026 版）"),
    "wiki": ("Chinese Wikipedia",
             "中文维基百科"),
    "inat": ("iNaturalist, provisional — not checked against a checklist",
             "iNaturalist 中文俗名，未经名录核定"),
}

# ---------------------------------------------------------------- countries

ne = json.load(open(os.path.join(TOOLS, "ne_110m_countries.geojson"), encoding="utf-8"))

NE_OVERRIDE = {
    "United States": "USA", "Russia": "RUS", "South Korea": "KOR", "North Korea": "PRK",
    "Iran": "IRN", "Vietnam": "VNM", "Laos": "LAO", "Syria": "SYR", "Bolivia": "BOL",
    "Venezuela": "VEN", "Tanzania": "TZA", "Czech Republic": "CZE", "Myanmar": "MMR",
    "Ivory Coast": "CIV", "Cape Verde": "CPV", "Swaziland": "SWZ", "Macedonia": "MKD",
    "Turkey": "TUR", "Taiwan": "TWN", "DR Congo": "COD", "Democratic Republic of the Congo": "COD",
    "Republic of the Congo": "COG", "Congo": "COG", "United Kingdom": "GBR",
    "Trinidad and Tobago": "TTO", "Bosnia and Herzegovina": "BIH", "Dominican Republic": "DOM",
    "Central African Republic": "CAF", "South Sudan": "SSD", "Papua New Guinea": "PNG",
    "Solomon Islands": "SLB", "New Zealand": "NZL", "Saudi Arabia": "SAU", "Sri Lanka": "LKA",
    "South Africa": "ZAF", "Costa Rica": "CRI", "El Salvador": "SLV", "Equatorial Guinea": "GNQ",
    "Guinea-Bissau": "GNB", "Burkina Faso": "BFA", "Sierra Leone": "SLE", "Puerto Rico": "PRI",
    "French Guiana": "GUF", "Western Sahara": "ESH", "Timor-Leste": "TLS", "Brunei": "BRN",
    "United Arab Emirates": "ARE", "Cabo Verde": "CPV", "Eswatini": "SWZ",
}

name2iso = {}
for f in ne["features"]:
    p = f["properties"]
    iso = p.get("ISO_A3") or p.get("ADM0_A3")
    if iso in ("-99", "", None):
        iso = p.get("ADM0_A3")
    for key in ("NAME", "ADMIN", "NAME_LONG", "FORMAL_EN"):
        v = p.get(key)
        if v and iso and iso != "-99":
            name2iso.setdefault(v, iso)
name2iso.update(NE_OVERRIDE)

TERRITORY_ISO = {
    "Cote d'Ivoire": "CIV", "French Guiana": "GUF", "Eswatini": "SWZ",
    "Singapore": "SGP", "Liechtenstein": "LIE", "Grenada": "GRD", "Dominica": "DMA",
    "Guadeloupe": "GLP", "Comoros": "COM", "Saint Vincent and the Grenadines": "VCT",
    "Antigua and Barbuda": "ATG", "Saint Lucia": "LCA", "Bonaire": "BES", "Curaçao": "CUW",
    "Martinique": "MTQ", "Barbados": "BRB", "Cayman Islands": "CYM",
    "Saint Kitts and Nevis": "KNA", "Aruba": "ABW", "São Tomé and Príncipe": "STP",
    "Cape Verde": "CPV", "Cabo Verde": "CPV", "United States Virgin Islands": "VIR",
    "Montserrat": "MSR", "Seychelles": "SYC", "British Virgin Islands": "VGB",
    "Saint Helena": "SHN", "Bermuda": "BMU", "Mauritius": "MUS",
    "Turks and Caicos Islands": "TCA", "Anguilla": "AIA", "Sint Maarten": "SXM",
    "Sint Eustatius": "BES", "Saba": "BES", "Mayotte": "MYT", "Samoa": "WSM",
    "Maldives": "MDV", "Bahrain": "BHR", "Micronesia": "FSM", "Réunion": "REU",
    "Palau": "PLU", "Malta": "MLT", "Northern Marianas": "MNP", "Guam": "GUM",
    "Cook Islands": "COK", "Tonga": "TON", "Kiribati": "KIR", "Cocos Islands": "CCK",
    "American Samoa": "ASM", "Niue": "NIU", "Wallis and Futuna": "WLF",
    "South Georgia and the South Sandwich Islands": "SGS", "French Polynesia": "PYF",
    "Nauru": "NRU", "Tuvalu": "TUV", "Pitcairn": "PCN", "Marshall Islands": "MHL",
    "Canary Islands": "ESP", "Christmas Island": "CXR", "Galápagos Islands": "ECU",
    "Azores": "PRT", "Norfolk Island": "NFK", "Tokelau": "TKL", "Madeira": "PRT",
    "Saint Barthélemy": "BLM", "Prince Edward Islands": "ZAF", "Ascension": "SHN",
    "Bouvet Island": "BVT", "Faroe": "FRO", "Andaman and Nicobar Islands": "IND",
}
SKIP_PLACES = {"Domesticated", "NA"}

import difflib
def to_iso(name):
    if name in SKIP_PLACES:
        return None
    if name in TERRITORY_ISO:
        return TERRITORY_ISO[name]
    if name in name2iso:
        return name2iso[name]
    m = difflib.get_close_matches(name, name2iso.keys(), n=1, cutoff=0.88)
    if m:
        name2iso[name] = name2iso[m[0]]
        return name2iso[name]
    return None

iso_name = {}
for f in ne["features"]:
    p = f["properties"]
    iso = p.get("ISO_A3") or p.get("ADM0_A3")
    if iso and iso != "-99":
        iso_name.setdefault(iso, p.get("NAME") or p.get("ADMIN"))

unmapped = {}
for rec in records:
    isos = []
    for c in rec["countries"]:
        iso = to_iso(c)
        if iso:
            if iso not in isos:
                isos.append(iso)
        else:
            unmapped[c] = unmapped.get(c, 0) + 1
    rec["iso"] = isos
print("unmapped country names:", len(unmapped), list(unmapped.items())[:12])

# ---------------------------------------------------------------- aggregates

by_iso = {}
by_realm = {}
by_order = {}
by_family = {}
for rec in records:
    for iso in rec["iso"]:
        by_iso.setdefault(iso, []).append(rec)
    if rec["realms"]:
        for rm in rec["realms"]:
            by_realm.setdefault(rm, []).append(rec)
    else:
        by_realm.setdefault("Marine", []).append(rec)
    by_order.setdefault(rec["order"], []).append(rec)
    by_family.setdefault(rec["family"], []).append(rec)

print("countries", len(by_iso), "realms", {k: len(v) for k, v in by_realm.items()}, "orders", len(by_order))

# ---------------------------------------------------------------- country names (zh/en)

COUNTRY_NAMES = json.load(open(os.path.join(DATA, "countries.json"), encoding="utf-8"))
TAXA_ZH = json.load(open(os.path.join(DATA, "taxa-zh.json"), encoding="utf-8"))


def zh_taxon(name):
    return TAXA_ZH.get(name, "")


def taxon(name, cls="row-sci", style=""):
    """Latin name, with the Chinese name shown first when the UI is in Chinese."""
    zh = zh_taxon(name)
    st = (' style="%s"' % style) if style else ""
    if not zh:
        return '<span class="%s"%s>%s</span>' % (cls, st, E(name))
    return ('<span class="%s"%s><span data-en="%s" data-zh="%s">%s</span>'
            '<i class="latin">%s</i></span>' % (cls, st, E(name), E(zh), E(name), E(name)))


def bi(en, zh):
    return '<span data-en="%s" data-zh="%s">%s</span>' % (E(en), E(zh), E(en))
EXTRA_ZH = {
    "CXR": "圣诞岛", "CCK": "科科斯（基林）群岛", "NFK": "诺福克岛", "BVT": "布韦岛",
    "SGS": "南乔治亚和南桑威奇群岛", "SHN": "圣赫勒拿", "BES": "荷兰加勒比区",
    "SXM": "荷属圣马丁", "CUW": "库拉索", "BLM": "圣巴泰勒米", "MAF": "法属圣马丁",
    "GUF": "法属圭亚那", "GLP": "瓜德罗普", "MTQ": "马提尼克", "REU": "留尼汪",
    "MYT": "马约特", "PYF": "法属波利尼西亚", "NCL": "新喀里多尼亚",
    "WLF": "瓦利斯和富图纳", "ASM": "美属萨摩亚", "GUM": "关岛", "MNP": "北马里亚纳群岛",
    "COK": "库克群岛", "NIU": "纽埃", "TKL": "托克劳", "PCN": "皮特凯恩群岛",
    "VIR": "美属维尔京群岛", "VGB": "英属维尔京群岛", "CYM": "开曼群岛",
    "TCA": "特克斯和凯科斯群岛", "AIA": "安圭拉", "MSR": "蒙特塞拉特", "BMU": "百慕大",
    "ABW": "阿鲁巴", "PLU": "帕劳", "FRO": "法罗群岛", "SJM": "斯瓦尔巴和扬马延",
    "ALA": "奥兰群岛", "HKG": "中国香港", "MAC": "中国澳门",
}

def zh_name(iso):
    if iso in COUNTRY_NAMES and COUNTRY_NAMES[iso][0]:
        return COUNTRY_NAMES[iso][0]
    return EXTRA_ZH.get(iso, iso_name.get(iso, iso))

# ---------------------------------------------------------------- world map

def project(lon, lat, W=1000.0, top=84.0, bottom=-58.0):
    x = (lon + 180.0) / 360.0 * W
    y = (top - lat) / (top - bottom) * (W * (top - bottom) / 360.0)
    return x, y

def dp(points, tol):
    if len(points) < 3:
        return points
    def d(p, a, b):
        (x, y), (x1, y1), (x2, y2) = p, a, b
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(x - x1, y - y1)
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
        return math.hypot(x - (x1 + t * dx), y - (y1 + t * dy))
    def rec(pts):
        if len(pts) < 3:
            return pts
        a, b = pts[0], pts[-1]
        idx, dmax = 0, -1
        for i in range(1, len(pts) - 1):
            dd = d(pts[i], a, b)
            if dd > dmax:
                idx, dmax = i, dd
        if dmax > tol:
            left = rec(pts[:idx + 1])
            right = rec(pts[idx:])
            return left[:-1] + right
        return [a, b]
    return rec(points)

MAP_EXCLUDE = {"ATA"}
map_paths = []
for f in ne["features"]:
    p = f["properties"]
    iso = p.get("ISO_A3") or p.get("ADM0_A3")
    if not iso or iso == "-99" or iso in MAP_EXCLUDE:
        continue
    geom = f["geometry"]
    polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
    parts = []
    minx = miny = 1e9
    maxx = maxy = -1e9
    for poly in polys:
        ring = poly[0]
        if len(ring) < 4:
            continue
        pts = []
        for lon, lat in ring:
            x, y = project(lon, lat)
            minx, miny = min(minx, x), min(miny, y)
            maxx, maxy = max(maxx, x), max(maxy, y)
            pts.append((round(x, 1), round(y, 1)))
        pts = dp(pts, 0.55)
        if len(pts) < 3:
            continue
        d = "M" + " ".join(("%.1f %.1f" % (x, y)) for x, y in pts[0:1])
        d += " L" + " ".join(("%.1f %.1f" % (x, y)) for x, y in pts[1:]) + " Z"
        parts.append(d)
    if not parts:
        continue
    n = len(by_iso.get(iso, []))
    nm = iso_name.get(iso, p.get("NAME") or "")
    if n == 0:
        bucket = 0
    elif n <= 40:
        bucket = 1
    elif n <= 120:
        bucket = 2
    elif n <= 300:
        bucket = 3
    else:
        bucket = 4
    map_paths.append({'iso': iso, 'name': nm, 'count': n, 'bucket': bucket, 'd': " ".join(parts),
                      'cx': (minx + maxx) / 2, 'cy': (miny + maxy) / 2,
                      'tiny': (maxx - minx) < 16 or (maxy - miny) < 16})

map_paths.sort(key=lambda x: -x["count"])
MAP_W, MAP_H = 1000.0, 1000.0 * (84 + 58) / 360.0
grat = []
for lon in range(-180, 181, 30):
    x, _ = project(lon, 0)
    grat.append("M%.1f 0 V%.1f" % (x, MAP_H))
for lat in range(-30, 60, 30):
    _, y = project(0, lat)
    grat.append("M0 %.1f H%.1f" % (y, MAP_W))
_, eq_y = project(0, 0)

def map_svg(current_iso=None, link_base="./countries/", link=True):
    out = ['<svg viewBox="0 0 %.1f %.1f" role="img" aria-label="World map of mammals by country">' % (MAP_W, MAP_H)]
    out.append('<rect width="%.1f" height="%.1f" fill="none"/>' % (MAP_W, MAP_H))
    out.append('<path class="map-grat" d="%s"/>' % " ".join(grat))
    out.append('<path class="map-eq" d="M0 %.1f H%.1f"/>' % (eq_y, MAP_W))
    for c in map_paths:
        cls = "map-land m%d" % c["bucket"]
        if current_iso and c["iso"] == current_iso:
            cls += " is-current"
        title = "%s — %s species" % (c["name"], c["count"]) if c["count"] else c["name"]
        hit = ('<circle cx="%.1f" cy="%.1f" r="10" fill="transparent" pointer-events="all"/>'
               % (c["cx"], c["cy"])) if c["tiny"] else ""
        if link:
            out.append('<a href="%s%s.html" aria-label="%s"><path class="%s" d="%s"><title>%s</title></path>%s</a>'
                       % (link_base, c["iso"].lower(), E(c["name"]), cls, c["d"], E(title), hit))
        else:
            out.append('<path class="%s" d="%s"><title>%s</title></path>' % (cls, c["d"], E(title)))
    out.append("</svg>")
    return "".join(out)

# ---------------------------------------------------------------- templates

SITE = "Mammalia"
NAV = [
    ("index.html#realms", "Realms", "生物地理界"),
    ("index.html#countries", "Countries", "国家与地区"),
    ("index.html#orders", "Orders", "目"),
]

def head(title, base, desc=""):
    return """<!DOCTYPE html>
<html lang="en" data-base="{base}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="dsh-design" content="web">
<title>{title}</title>
<meta name="description" content="{desc}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 16 16'%3E%3Crect width='16' height='16' fill='%231b1e22'/%3E%3C/svg%3E">
<link rel="stylesheet" href="{base}tokens.css">
<link rel="stylesheet" href="{base}app.css">
</head>
<body>
""".format(base=base, title=E(title), desc=E(desc))

def masthead(base, current=""):
    nav = []
    for href, en, zh in NAV:
        cls = ' class="is-current"' if current and href.startswith(current) else ""
        nav.append('<a href="%s%s"%s data-en="%s" data-zh="%s">%s</a>' % (base, href, cls, en, zh, en))
    return """<header class="masthead">
  <div class="wrap masthead-in">
    <a class="brand" href="{base}index.html">
      <span class="brand-word">Mammalia</span>
      <span class="brand-sub">World Atlas</span>
    </a>
    <nav class="mast-nav" aria-label="Sections">
      {nav}
    </nav>
    <div class="lang" role="group" aria-label="Language">
      <button type="button" data-lang="en" class="is-on">EN</button>
      <button type="button" data-lang="zh">中文</button>
    </div>
  </div>
</header>
""".format(base=base, nav="".join(nav))

_n_tot = len(records)
_n_zh = len(NAMES)
_n_cn = sum(1 for r in records if "China" in r["countries"])
_n_cn_zh = sum(1 for r in records if "China" in r["countries"] and r["sci"] in NAMES)
ZH_DATA_EN = ("Chinese names: %s of %s species have one, taken in this order — "
              "Catalogue of Life China (species occurring in China), Chinese Wikipedia, "
              "iNaturalist. Each species page names its source. The remaining %s have no "
              "Chinese name in those sources, and none is invented for them."
              % (format(_n_zh, ","), format(_n_tot, ","), format(_n_tot - _n_zh, ",")))
ZH_DATA_ZH = ("中文名：%s / %s 种有据可查，按优先级取中国生物物种名录（只覆盖中国境内物种）、"
              "中文维基百科、iNaturalist；每个物种页标出来源。中国境内 %d 种中 %d 种有中文名。"
              "其余 %s 种在所查来源中确实没有中文名，不自行拟定。"
              % (format(_n_zh, ","), format(_n_tot, ","), _n_cn, _n_cn_zh, format(_n_tot - _n_zh, ",")))

COLOPHON = """<footer class="colophon">
  <div class="wrap colophon-in">
    <div>
      <h2 data-en="Data" data-zh="数据来源">Data</h2>
      <p data-en="Taxonomy, distribution, conservation status and common names come from the &lt;a href=&quot;https://www.mammaldiversity.org/&quot;&gt;ASM Mammal Diversity Database&lt;/a&gt; v2.5 (28 July 2026), released under CC BY 4.0. Country boundaries: Natural Earth, 1:110m (public domain). This atlas reorganises MDD records; it adds no names or ranges of its own."
         data-zh="分类、分布、保护现状与俗名来自 &lt;a href=&quot;https://www.mammaldiversity.org/&quot;&gt;ASM 哺乳动物多样性数据库（MDD）&lt;/a&gt; v2.5（2026 年 7 月 28 日），CC BY 4.0。国界来自 Natural Earth 1:110m（公有领域）。本站只是重新组织 MDD 的记录，没有自行添加名字或分布。">Taxonomy, distribution, conservation status and common names come from the <a href="https://www.mammaldiversity.org/">ASM Mammal Diversity Database</a> v2.5 (28 July 2026), released under CC BY 4.0. Country boundaries: Natural Earth, 1:110m (public domain). This atlas reorganises MDD records; it adds no names or ranges of its own.</p>
      <p data-en="{zdata_en}" data-zh="{zdata_zh}">{zdata_en}</p>
    </div>
    <div>
      <h2 data-en="About this build" data-zh="关于这一版">About this build</h2>
      <p data-en="Prototype v0.1 — the catalogue and the geographic index are complete (all 6,904 species, 27 orders, 169 families). Drawings and range maps are not made yet: this version is text and taxonomy only, and says so on every page."
         data-zh="原型 v0.1：名录与地理索引是完整的（全部 6,904 种、27 目、169 科）。插画和分布图还没做，所以这一版只有文字与分类，并且每一页都写明了这一点。">Prototype v0.1 — the catalogue and the geographic index are complete (all 6,904 species, 27 orders, 169 families). Drawings and range maps are not made yet: this version is text and taxonomy only, and says so on every page.</p>
      <p class="colophon-fine" data-en="Mammalia · World Atlas · 2026" data-zh="Mammalia · 世界哺乳动物图谱 · 2026">Mammalia · World Atlas · 2026</p>
    </div>
  </div>
</footer>
<script src="{base}app.js"></script>
</body>
</html>
"""


def colophon(base):
    return COLOPHON.format(base=base, zdata_en=html.escape(ZH_DATA_EN),
                           zdata_zh=html.escape(ZH_DATA_ZH))

def write(path, content):
    full = os.path.join(ROOT, path)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8") as f:
        f.write(content)

def rows_html(species):
    out = ['<div class="rows cols">']
    for s in species:
        tag = ""
        if s["extinct"]:
            tag = '<span class="row-tag" data-en="Extinct" data-zh="已灭绝">Extinct</span>'
        elif s["domestic"]:
            tag = '<span class="row-tag" data-en="Domestic" data-zh="家养">Domestic</span>'
        z = NAMES.get(s["sci"])
        if z:
            name = ('<span data-en="%s" data-zh="%s">%s</span>'
                    % (E(s["en"]), E(z["n"]), E(s["en"])))
        else:
            name = E(s["en"])
        out.append(
            '<a class="row" href="../species/%s.html">'
            '<span class="row-sci">%s</span>'
            '<span class="row-en">%s %s</span></a>'
            % (s["slug"], E(s["sci"]), name, tag))
    out.append("</div>")
    return "".join(out)

def grouped_by_order(species, base="../"):
    """Group a species list by order -> family, with headings."""
    orders = {}
    for s in species:
        orders.setdefault(s["order"], {}).setdefault(s["family"], []).append(s)
    out = []
    for order in sorted(orders.keys(), key=lambda o: min(x["phylosort"] for f in orders[o].values() for x in f)):
        fams = orders[order]
        total = sum(len(v) for v in fams.values())
        out.append('<section class="tax-group">')
        en_count = "%d famil%s · %s species" % (len(fams), "y" if len(fams) == 1 else "ies", format(total, ","))
        zh_count = "%d 科 · %s 种" % (len(fams), format(total, ","))
        out.append('<div class="tax-group-head"><h3 class="tax-group-h">%s</h3>'
                   '<span class="tax-group-count" data-en="%s" data-zh="%s">%s</span></div>'
                   % (taxon(order, "tax-group-h"), E(en_count), E(zh_count), E(en_count)))
        for fam in sorted(fams.keys(), key=lambda f: -len(fams[f])):
            out.append('<div class="tax-group-head" style="padding-top:8px">%s'
                       '<span class="tax-group-count">%d</span></div>'
                       % (taxon(fam, "row-sci", "font-style:normal"), len(fams[fam])))
            out.append(rows_html(fams[fam]))
        out.append("</section>")
    return "".join(out)

# ---------------------------------------------------------------- index

stats = {
    "species": len(records),
    "extant": sum(1 for r in records if not r["extinct"]),
    "orders": len(by_order),
    "families": len(by_family),
}

realm_cards = []
for name, slug in sorted(REALM_SLUG.items(), key=lambda kv: -len(by_realm.get(kv[0], []))):
    sp = by_realm.get(name, [])
    if not sp:
        continue
    # prefer species that have a Chinese name, so the caption is not Latin-only in zh mode
    picked = [s for s in sp if s["sci"] in NAMES][:3]
    if len(picked) < 3:
        picked += [s for s in sp if s["sci"] not in NAMES][: 3 - len(picked)]
    sample = "".join(
        ('<span class="rs" data-en="%s" data-zh="%s">%s</span>'
         % (E(s["sci"]), E(NAMES[s["sci"]]["n"]), E(s["sci"])))
        if s["sci"] in NAMES else '<span class="rs">%s</span>' % E(s["sci"]) for s in picked)
    realm_cards.append("""<a class="realm-card" href="realms/{slug}.html">
      <span class="realm-meta" data-en="Biogeographic realm" data-zh="生物地理界">Biogeographic realm</span>
      <span class="realm-name"><span data-en="{name}" data-zh="{zh}">{name}</span></span>
      <span class="realm-line"><span class="realm-count">{count:,}</span> <span class="realm-meta" data-en="species" data-zh="种">species</span></span>
      <span class="realm-sample">{sample}</span>
    </a>""".format(slug=slug, name=name, zh=REALM_ZH[name], count=len(sp), sample=sample))

country_links = []
for iso, sp in sorted(by_iso.items(), key=lambda kv: -len(kv[1])):
    country_links.append(
        '<a class="row" href="countries/%s.html" data-iso="%s" data-name-en="%s" data-name-zh="%s">'
        '<span class="row-sci" style="font-style:normal"><span data-country-label>%s</span></span>'
        '<span class="row-en mono">%s</span></a>'
        % (iso.lower(), iso, E(iso_name.get(iso, iso)), E(zh_name(iso)),
           E(iso_name.get(iso, iso)), len(sp)))

order_rows = []
for order, sp in sorted(by_order.items(), key=lambda kv: min(x["phylosort"] for x in kv[1])):
    fams = len(set(x["family"] for x in sp))
    order_rows.append(
        '<a class="row" href="orders/%s.html">%s'
        '<span class="row-en mono" data-en="%d fam · %s" data-zh="%d 科 · %s">%d fam · %s</span></a>'
        % (order.lower().replace(" ", "-"), taxon(order, "row-sci", "font-style:normal"),
           fams, format(len(sp), ","), fams, format(len(sp), ","), fams, format(len(sp), ",")))

index_body = """
<main>
  <section class="wrap hero">
    <div class="hero-top">
      <div class="hero-copy">
        <p class="eyebrow" data-en="Mammal Diversity Database v2.5 · 2026" data-zh="哺乳动物多样性数据库 v2.5 · 2026">Mammal Diversity Database v2.5 · 2026</p>
        <h1 class="hero-h" data-en="Every mammal on Earth." data-zh="地球上的每一种哺乳动物。">Every mammal on Earth.</h1>
        <p class="hero-lede" data-en="One entry per species: taxonomy, the biogeographic realms and countries it lives in, its conservation status, and where the name came from. All of them — no selection, no ranking." data-zh="每个物种一条记录：分类、所在的生物地理界与国家、保护现状、命名出处。全部收录，不筛选、不排名。">One entry per species: taxonomy, the biogeographic realms and countries it lives in, its conservation status, and where the name came from. All of them — no selection, no ranking.</p>
      </div>

      <div class="hero-side">
        <div class="search-wrap">
          <label class="search">
            <svg width="17" height="17" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><circle cx="11" cy="11" r="6.5"></circle><path d="m16 16 4.5 4.5"></path></svg>
            <input id="q" type="text" autocomplete="off" spellcheck="false"
                   data-ph-en="Search a species or family" data-ph-zh="搜索物种或科"
                   data-aria-en="Search species" data-aria-zh="搜索物种"
                   placeholder="Search a species or family">
          </label>
          <div class="results" id="results" hidden></div>
          <p class="search-hint" data-en="Scientific, English or Chinese name — Panthera leo, lion, 狮" data-zh="学名、英文名或中文名 —— Panthera leo、lion、狮">Scientific, English or Chinese name — Panthera leo, lion, 狮</p>
        </div>
        <dl class="hero-stats">
          <div><b>{species:,}</b><span data-en="Species" data-zh="物种">Species</span></div>
          <div><b>{extant:,}</b><span data-en="Extant" data-zh="现存">Extant</span></div>
          <div><b>{orders}</b><span data-en="Orders" data-zh="目">Orders</span></div>
          <div><b>{families}</b><span data-en="Families" data-zh="科">Families</span></div>
        </dl>
      </div>
    </div>

    <figure class="map-figure">
      <div class="map-frame">{map}</div>
      <figcaption>
        <span class="legend">
          <span class="legend-item"><i class="sw sw0"></i><span data-en="none recorded" data-zh="未记录">none recorded</span></span>
          <span class="legend-item"><i class="sw sw1"></i>1–40</span>
          <span class="legend-item"><i class="sw sw2"></i>41–120</span>
          <span class="legend-item"><i class="sw sw3"></i>121–300</span>
          <span class="legend-item"><i class="sw sw4"></i>300+</span>
        </span>
        <span data-en="Species per country · click a country" data-zh="每国物种数 · 点击国家">Species per country · click a country</span>
      </figcaption>
    </figure>
  </section>

  <section class="wrap section" id="realms">
    <div class="section-head">
      <h2 class="section-h" data-en="By biogeographic realm" data-zh="按生物地理界">By biogeographic realm</h2>
      <p class="section-sub" data-en="8 realms" data-zh="8 个界">8 realms</p>
    </div>
    <div class="realm-grid">{realm_cards}</div>
  </section>

  <section class="wrap section" id="countries">
    <div class="section-head">
      <h2 class="section-h" data-en="By country" data-zh="按国家与地区">By country</h2>
      <p class="section-sub" data-en="{n_countries} countries and territories" data-zh="{n_countries} 个国家与地区">{n_countries} countries and territories</p>
    </div>
    <div class="rows cols">{country_links}</div>
  </section>

  <section class="wrap section" id="orders">
    <div class="section-head">
      <h2 class="section-h" data-en="By order" data-zh="按目">By order</h2>
      <p class="section-sub" data-en="27 orders · 169 families" data-zh="27 目 · 169 科">27 orders · 169 families</p>
    </div>
    <div class="rows cols">{order_rows}</div>
  </section>
</main>


""".format(species=stats["species"], extant=stats["extant"], orders=stats["orders"],
           families=stats["families"], map=map_svg(link_base="countries/"),
           realm_cards="".join(realm_cards), country_links="".join(country_links),
           n_countries=len(by_iso), order_rows="".join(order_rows))

write("index.html", head("Mammalia — every mammal on Earth", "./",
      "A world atlas of the 6,904 mammal species recognised by the Mammal Diversity Database v2.5: taxonomy, realms, countries, conservation status.")
      + masthead("./") + index_body + colophon("./"))

# ---------------------------------------------------------------- realms

for name, slug in REALM_SLUG.items():
    sp = by_realm.get(name, [])
    if not sp:
        continue
    body = """<main class="wrap sheet">
  <nav class="crumb"><a href="../index.html" data-en="Mammalia" data-zh="哺乳动物">Mammalia</a>
    <span class="sep">/</span><span data-en="Realms" data-zh="生物地理界">Realms</span>
    <span class="sep">/</span><span>{name}</span></nav>
  <div class="section-head">
    <div>
      <p class="eyebrow" data-en="Biogeographic realm" data-zh="生物地理界">Biogeographic realm</p>
      <h1 class="section-h" style="font-size:var(--fs-7)" data-en="{name}" data-zh="{zh}">{name}</h1>
      <p class="prose" style="margin-top:8px" data-en="{note}" data-zh="{notezh}">{note}</p>
    </div>
    <p class="section-sub"><span class="mono">{count}</span> <span data-en="species" data-zh="种">species</span></p>
  </div>
  {list}
  <p class="source-note" data-en="Realm assignment follows the Mammal Diversity Database; a species can belong to more than one realm." data-zh="界别归属依照 MDD；一个物种可以属于多个界。">Realm assignment follows the Mammal Diversity Database; a species can belong to more than one realm.</p>
</main>
""".format(name=E(name), zh=REALM_ZH[name], note=REALM_NOTE[name], notezh=REALM_NOTE_ZH[name],
           count=format(len(sp), ","), list=grouped_by_order(sp))
    write("realms/%s.html" % slug,
          head("%s — Mammalia" % name, "../") + masthead("../", "realms") + body + colophon("../"))

# ---------------------------------------------------------------- countries

for iso, sp in by_iso.items():
    nm = iso_name.get(iso, iso)
    realm_counts = {}
    for sp_ in sp:
        for r_ in sp_["realms"]:
            realm_counts[r_] = realm_counts.get(r_, 0) + 1
    realms_here = sorted(realm_counts.items(), key=lambda kv: -kv[1])
    realm_txt = " · ".join(
        '<span data-en="%s" data-zh="%s">%s</span> %s'
        % (E(r_), REALM_ZH.get(r_, r_), E(r_), format(n_, ","))
        for r_, n_ in realms_here) if realms_here else ""
    body = """<main class="wrap sheet">
  <nav class="crumb"><a href="../index.html" data-en="Mammalia" data-zh="哺乳动物">Mammalia</a>
    <span class="sep">/</span><span data-en="Countries" data-zh="国家与地区">Countries</span>
    <span class="sep">/</span><span data-iso="{iso}" data-name-en="{nm}" data-name-zh="{nmz}">{nm}</span></nav>
  <div class="section-head">
    <div>
      <p class="eyebrow" data-iso="{iso}" data-name-en="{nm}" data-name-zh="{nmz}">{nm}</p>
      <h1 class="section-h" style="font-size:var(--fs-7)" data-iso="{iso}" data-name-en="{nm}" data-name-zh="{nmz}">{nm}</h1>
      <p class="prose" style="margin-top:8px">{realm_txt}</p>
    </div>
    <p class="section-sub"><span class="mono">{count}</span> <span data-en="species" data-zh="种">species</span></p>
  </div>
  {list}
  <p class="source-note" data-en="Country assignment is the MDD countryDistribution field: the country where a species occurs natively, not a map intersection." data-zh="国家归属取自 MDD 的 countryDistribution 字段：物种原生分布的国家，并非地图求交的结果。">Country assignment is the MDD countryDistribution field: the country where a species occurs natively, not a map intersection.</p>
</main>
""".format(iso=iso, nm=E(nm), nmz=E(zh_name(iso)), count=format(len(sp), ","), list=grouped_by_order(sp), realm_txt=realm_txt)
    write("countries/%s.html" % iso.lower(),
          head("%s — %s mammal species — Mammalia" % (nm, format(len(sp), ",")), "../") + masthead("../", "countries") + body + colophon("../"))

# ---------------------------------------------------------------- orders

for order, sp in by_order.items():
    fams = {}
    for s in sp:
        fams.setdefault(s["family"], []).append(s)
    fam_rows = "".join(
        '<div class="row">%s<span class="row-en mono">%d</span></div>'
        % (taxon(f, "row-sci", "font-style:normal"), len(v))
        for f, v in sorted(fams.items(), key=lambda kv: -len(kv[1])))
    body = """<main class="wrap sheet">
  <nav class="crumb"><a href="../index.html" data-en="Mammalia" data-zh="哺乳动物">Mammalia</a>
    <span class="sep">/</span><span data-en="Orders" data-zh="目">Orders</span>
    <span class="sep">/</span>{order_crumb}</nav>
  <div class="section-head">
    <div>
      <p class="eyebrow" data-en="Order" data-zh="目">Order</p>
      <h1 class="section-h" style="font-size:var(--fs-7)">{order_head}</h1>
    </div>
    <p class="section-sub"><span class="mono">{nfam}</span> <span data-en="families" data-zh="科">families</span> · <span class="mono">{count}</span> <span data-en="species" data-zh="种">species</span></p>
  </div>
  <div class="rows">{fams}</div>
  <div class="block"><div class="block-h" data-en="Species" data-zh="物种">Species</div></div>
  {list}
</main>
""".format(order_crumb=taxon(order), order_head=taxon(order, "h1-wash"),
           order=E(order), nfam=len(fams), count=format(len(sp), ","),
           fams=fam_rows, list=grouped_by_order(sp))
    write("orders/%s.html" % order.lower().replace(" ", "-"),
          head("%s — Mammalia" % order, "../") + masthead("../", "orders") + body + colophon("../"))

# ---------------------------------------------------------------- data files

search = [{"i": r["id"], "s": r["sci"], "e": r["en"], "f": r["family"],
           "z": NAMES[r["sci"]]["n"] if r["sci"] in NAMES else ""} for r in records]
json.dump(search, open(os.path.join(DATA, "search.json"), "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
json.dump(records, open(os.path.join(DATA, "species.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)

# ---------------------------------------------------------------- species pages

IUCN_LABEL = {
    "LC": ("Least Concern", "无危"), "NT": ("Near Threatened", "近危"),
    "VU": ("Vulnerable", "易危"), "EN": ("Endangered", "濒危"),
    "CR": ("Critically Endangered", "极危"), "EW": ("Extinct in the Wild", "野外灭绝"),
    "EX": ("Extinct", "灭绝"), "DD": ("Data Deficient", "数据缺乏"),
    "NE": ("Not Evaluated", "未评估"),
}

def subspecies_block(s):
    """Render MDD's packed subspecies string as a readable list."""
    if not s["subspecies"]:
        return ""
    recs = SS.parse(s["subspecies"][0], s["sci"])
    if not recs:
        return ('<div class="block"><div class="block-h" data-en="Subspecies recognised" '
                'data-zh="已承认的亚种">Subspecies recognised</div>'
                '<p class="prose mono">%s</p></div>' % E(s["subspecies"][0]))

    n_sub = len(recs)
    n_syn = sum(len(r["s"]) for r in recs)
    expl_en = ("MDD splits this species into %d subspecies. Each line gives the subspecies name and "
               "the author and year who described it; a bracketed author means the name was first "
               "described in another genus. The folded list holds synonyms — names other authors "
               "gave to the same animals, later merged into that subspecies. Where the boundaries "
               "are drawn is a taxonomic judgement, not a fact: this page only repeats what MDD "
               "records." % n_sub)
    expl_zh = ("MDD 把这个种划分为 %d 个亚种。每行是亚种名，以及发表该名的作者与年份；作者加括号表示该名最初被归在别的属。"
               "折叠起来的是异名——别的作者给同一批标本起过、后来被并入这个亚种的名字。"
               "亚种怎么划分是分类学判断而不是事实，这里只转述 MDD 的记录。" % n_sub)

    rows = []
    for r in recs:
        cite = ("%s, %s" % (r["a"], r["y"])) if r["a"] and r["y"] else (r["a"] or r["y"] or "")
        if cite and r["p"]:
            cite = "(%s)" % cite
        flag = ('<span class="sub-flag" data-en="fossil" data-zh="化石">fossil</span>'
                if r["f"] else "")
        syn = ""
        if r["s"]:
            lis = []
            for x in r["s"]:
                c = ("%s, %s" % (x["a"], x["y"])) if x["a"] and x["y"] else (x["a"] or x["y"] or "")
                if c and x["p"]:
                    c = "(%s)" % c
                lis.append('<li><i>%s</i>%s</li>' % (E(x["n"]), (" " + E(c)) if c else ""))
            syn = ('<details class="sub-syn"><summary><span data-en="%d synonym%s" '
                   'data-zh="%d 个异名">%d synonym%s</span></summary><ul>%s</ul></details>'
                   % (len(r["s"]), "" if len(r["s"]) == 1 else "s",
                      len(r["s"]), len(r["s"]), "" if len(r["s"]) == 1 else "s",
                      "".join(lis)))
        rows.append('<li class="sub"><span class="sub-name"><i>%s</i></span>'
                    '<span class="sub-author">%s</span>%s%s</li>'
                    % (E(r["n"]), E(cite), flag, syn))

    return ('<div class="block subs-wrap"><div class="block-h">'
            '<span data-en="Subspecies recognised" data-zh="已承认的亚种">Subspecies recognised</span>'
            ' <span class="mono">%d</span></div>'
            '<p class="prose subs-expl" data-en="%s" data-zh="%s">%s</p>'
            '<ol class="subs">%s</ol></div>'
            % (n_sub, E(expl_en), E(expl_zh), E(expl_en), "".join(rows)))


def species_page(s, idx, total):
    fam_species = by_family[s["family"]]
    fam_sorted = sorted(fam_species, key=lambda x: x["phylosort"])
    pos = fam_sorted.index(s)
    prev_s = fam_sorted[pos - 1] if pos > 0 else None
    next_s = fam_sorted[pos + 1] if pos + 1 < len(fam_sorted) else None

    chips = []
    if s["iucn"] in IUCN_LABEL:
        en, zh = IUCN_LABEL[s["iucn"]]
        chips.append('<span class="chip is-iucn"><span data-en="%s" data-zh="%s">%s</span> · %s</span>'
                     % (en, zh, en, s["iucn"]))
    if s["extinct"]:
        chips.append('<span class="chip is-ex" data-en="Extinct" data-zh="已灭绝">Extinct</span>')
    if s["domestic"]:
        chips.append('<span class="chip is-dom" data-en="Domestic" data-zh="家养">Domestic</span>')
    if s["flagged"]:
        chips.append('<span class="chip" data-en="Flagged in MDD" data-zh="MDD 标记">Flagged</span>')

    realm_links = " · ".join(
        '<a href="../realms/%s.html" style="border-bottom:1px solid var(--line-2)"><span data-en="%s" data-zh="%s">%s</span></a>'
        % (REALM_SLUG[r], r, REALM_ZH[r], r) for r in s["realms"]) or "—"

    CONTINENT_ZH = {"Asia": "亚洲", "Africa": "非洲", "Europe": "欧洲",
                    "North America": "北美洲", "South America": "南美洲",
                    "Oceania": "大洋洲", "Antarctica": "南极洲"}
    if s["continents"]:
        continent_txt = " · ".join(
            ('<span data-en="%s" data-zh="%s">%s</span>' % (E(c), E(CONTINENT_ZH.get(c, c)), E(c)))
            for c in s["continents"])
    else:
        continent_txt = "—"

    countries = sorted(s["iso"])
    country_pills = "".join(
        '<a class="country-pill" href="../countries/%s.html" data-iso="%s" data-name-en="%s" data-name-zh="%s">'
        '<span data-country-label>%s</span></a>'
        % (c.lower(), c, E(iso_name.get(c, c)), E(zh_name(c)), E(iso_name.get(c, c))) for c in countries)
    if not country_pills:
        country_pills = '<p class="prose" data-en="No country recorded in MDD." data-zh="MDD 未记录所属国家。">No country recorded in MDD.</p>'

    aliases = ""
    if s["other"]:
        aliases = ('<div class="block"><div class="block-h" data-en="Also called" data-zh="其他英文俗名">Also called</div>'
                   '<p class="prose">%s</p></div>' % E(" · ".join(s["other"])))

    notes = ""
    if s["notes"]:
        cite = (' <span class="source-note" style="display:inline">%s</span>' % E(s["notesCite"])) if s["notesCite"] else ""
        notes = ('<div class="block"><div class="block-h" data-en="Distribution" data-zh="分布">Distribution</div>'
                 '<p class="prose">%s</p><p class="source-note" data-en="Quoted from the Mammal Diversity Database; the citation is the source MDD gives for this statement." data-zh="引自考据自 MDD；文献为 MDD 为该段文字给出的出处。">Quoted from the Mammal Diversity Database; the citation is the source MDD gives for this statement.</p>%s</div>'
                 % (E(s["notes"]), cite))

    subs = subspecies_block(s)

    links = [
        ('https://www.mammaldiversity.org/taxon/%s' % s["id"], "Mammal Diversity Database", "MDD 物种页"),
        ('https://www.gbif.org/species/search?q=%s' % s["sci"].replace(" ", "+"), "GBIF", "GBIF"),
        ('https://www.inaturalist.org/search?q=%s' % s["sci"].replace(" ", "+"), "iNaturalist", "iNaturalist"),
        ('https://en.wikipedia.org/w/index.php?search=%s' % s["sci"].replace(" ", "+"), "Wikipedia", "维基百科"),
    ]
    link_html = "".join('<a class="ext" href="%s" rel="noopener">%s ↗</a>' % (u, E(t)) for u, t, z in links)

    pager = ""
    if prev_s or next_s:
        left = ('<a href="%s.html"><span class="pg-label" data-en="Previous in %s" data-zh="%s 中前一种">Previous</span>'
                '<span class="pg-sci">%s</span></a>' % (prev_s["slug"], E(s["family"]), E(s["family"]), E(prev_s["sci"]))) if prev_s else "<span></span>"
        right = ('<a class="next" href="%s.html"><span class="pg-label" data-en="Next in %s" data-zh="%s 中后一种">Next</span>'
                 '<span class="pg-sci">%s</span></a>' % (next_s["slug"], E(s["family"]), E(s["family"]), E(next_s["sci"]))) if next_s else "<span></span>"
        pager = '<nav class="pager">%s%s</nav>' % (left, right)

    others = [x for x in fam_sorted if x is not s][:8]
    family_more = ""
    if others:
        family_more = ('<div class="block"><div class="block-h"><span class="mono">%s</span> · '
                       '<span data-en="also in this family" data-zh="同科其他物种">also in this family</span></div>'
                       '<div class="rows">%s</div></div>'
                       % (E(s["family"]),
                          "".join(
                              '<a class="row" href="%s.html"><span class="row-sci">%s</span>'
                              '<span class="row-en">%s</span></a>'
                              % (o["slug"], E(o["sci"]),
                                 ('<span data-en="%s" data-zh="%s">%s</span>'
                                  % (E(o["en"]), E(NAMES[o["sci"]]["n"]), E(o["en"])))
                                 if o["sci"] in NAMES else E(o["en"]))
                              for o in others)))

    z = NAMES.get(s["sci"])
    if z:
        lab_en, lab_zh = SRC_LABEL.get(z["src"], ("", ""))
        alts = [(a[0], a[1]) for a in (z.get("alt") or [])]
        alt_html = ""
        if alts:
            short_en = {"wiki": "Wikipedia", "inat": "iNaturalist", "col": "CoL China"}
            short_zh = {"wiki": "维基百科", "inat": "iNaturalist", "col": "中国生物物种名录"}
            a_en = E(" · ".join("%s (%s)" % (n, short_en.get(s, s)) for n, s in alts))
            a_zh = E(" · ".join("%s（%s）" % (n, short_zh.get(s, s)) for n, s in alts))
            alt_html = ('<p class="source-note" data-en="Also recorded as %s." data-zh="亦作：%s。">'
                        'Also recorded as %s.</p>' % (a_en, a_zh, a_en))
        zhblock = ('<div class="block">'
                   '<div class="block-h" data-en="Chinese name" data-zh="中文名">Chinese name</div>'
                   '<p class="species-name">%s</p>'
                   '<p class="source-note" data-en="Source: %s." data-zh="来源：%s。">Source: %s.</p>'
                   '%s</div>' % (E(z["n"]), E(lab_en), E(lab_zh), E(lab_en), alt_html))
    else:
        zhblock = ('<div class="block">'
                   '<div class="block-h" data-en="Chinese name" data-zh="中文名">Chinese name</div>'
                   '<p class="prose" data-en="No Chinese common name in the sources consulted '
                   '(Catalogue of Life China, Chinese Wikipedia, iNaturalist), so none is invented here." '
                   'data-zh="所查来源（中国生物物种名录、中文维基百科、iNaturalist）中未见中文名，因此不自行拟定。"'
                   '>No Chinese common name in the sources consulted (Catalogue of Life China, '
                   'Chinese Wikipedia, iNaturalist), so none is invented here.</p>'
                   '</div>')

    body = """<main class="wrap sheet">
  <nav class="crumb">
    <a href="../index.html" data-en="Mammalia" data-zh="哺乳动物">Mammalia</a>
    <span class="sep">/</span><a href="../orders/{oslug}.html">{order_crumb}</a>
    <span class="sep">/</span><span>{family_crumb}</span>
    <span class="sep">/</span><span>{genus}</span>
  </nav>

  <div class="sheet-lead">
    <p class="eyebrow"><span data-en="Species" data-zh="物种">Species</span> · <span class="mono">{order_fact}</span></p>
    <h1 class="species-title">{sci}</h1>
    <div class="chips">{chips}</div>
    <div class="block">
      <div class="block-h" data-en="Common name (English)" data-zh="英文俗名">Common name (English)</div>
      <p class="species-name">{en}</p>
      {authority}
    </div>
    {zhblock}
    {aliases}
  </div>

  <dl class="facts facts-3">
    <div><dt data-en="Order" data-zh="目">Order</dt><dd><a href="../orders/{oslug}.html">{order_fact}</a></dd></div>
    <div><dt data-en="Family" data-zh="科">Family</dt><dd>{family_fact}</dd></div>
    <div><dt data-en="Genus" data-zh="属">Genus</dt><dd class="is-sci">{genus}</dd></div>
    <div><dt data-en="Realm" data-zh="生物地理界">Realm</dt><dd>{realms}</dd></div>
    <div><dt data-en="Continent" data-zh="大洲">Continent</dt><dd>{continents}</dd></div>
    <div><dt data-en="Countries" data-zh="国家">Countries</dt><dd class="mono">{ncountries}</dd></div>
    <div><dt data-en="Status" data-zh="现状">Status</dt><dd>{status}</dd></div>
  </dl>

  <div class="block">
    <div class="block-h" data-en="Where it occurs" data-zh="分布国家">Where it occurs</div>
    <div class="country-list">{countries_html}</div>
  </div>

  {notes}
  {subs}
  {family_more}

  <div class="block">
    <div class="block-h" data-en="Elsewhere" data-zh="外部链接">Elsewhere</div>
    <div class="link-row">{links}</div>
  </div>

  <p class="source-note"><span data-en="Record from the Mammal Diversity Database v2.5. No drawing or range map has been made for this species yet." data-zh="记录来自 MDD v2.5。本物种尚无插画与分布图。">Record from the Mammal Diversity Database v2.5. No drawing or range map has been made for this species yet.</span></p>

  {pager}
</main>
""".format(oslug=s["order"].lower().replace(" ", "-"), order=E(s["order"]), family=E(s["family"]),
           order_crumb=taxon(s["order"], "span"), family_crumb=taxon(s["family"], "span"),
           genus=E(s["genus"]), sci=E(s["sci"]), en=E(s["en"]), num=("%04d" % (idx + 1)),
           chips="".join(chips), authority=('<p class="species-author">%s</p>' % E(s["authority"])) if s["authority"] else "",
           realms=realm_links, continents=continent_txt, ncountries=len(countries),
           status=(('<span data-en="%s" data-zh="%s">%s</span> · %s'
                    % (E(IUCN_LABEL[s["iucn"]][0]), E(IUCN_LABEL[s["iucn"]][1]),
                       E(IUCN_LABEL[s["iucn"]][0]), s["iucn"]))
                   if s["iucn"] in IUCN_LABEL else (s["iucn"] or "—")),
           countries_html=country_pills, notes=notes, subs=subs, links=link_html, pager=pager,
           aliases=aliases, family_more=family_more, zhblock=zhblock,
           order_fact=taxon(s["order"], "span"), family_fact=taxon(s["family"], "span"))

    return (head("%s — Mammalia" % s["sci"], "../",
                 "%s (%s): taxonomy, biogeographic realms, countries and conservation status." % (s["sci"], s["en"]))
            + masthead("../", "species") + body + colophon("../"))

limit = LIMIT if LIMIT else len(records)
written = 0
for i, s in enumerate(records[:limit]):
    write("species/%s.html" % s["slug"], species_page(s, i, len(records)))
    written += 1

print("wrote species pages:", written, "of", len(records))
print("countries pages:", len(by_iso), "realm pages:", len(by_realm), "order pages:", len(by_order))


