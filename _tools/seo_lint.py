#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
seo_lint.py — 发布闸门 / the publishing gate.

Every page in dist/ must pass. Hard failures block the push; there is no
"remember to do SEO later" path in this project.

Three rule families, each traceable to a published policy or a documented
retrieval mechanism:

  SEO  Google Search Essentials + spam policies + structured-data policies
       (scaled content abuse, doorway pages, thin content, cloaking, hidden
       text, structured-data spam, canonicalisation, crawl hygiene)
  GEO  how generative engines actually extract and cite: answer-first blocks,
       self-contained sentences, question-shaped headings, sourced statistics,
       entity anchoring, dateModified, citations to primary sources
  AI   machine parseability: static text, semantic landmarks, heading order,
       flat text (nothing behind <details>), text/markup ratio, one entity
       per page, no template-cloned bodies

Usage
  python seo_lint.py <dist_dir> [--json out.json] [--quiet] [--page NAME]

Exit code 1 if any page has a hard failure.
"""
import sys, os, re, json, argparse
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit, unquote

try:
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
except Exception:
    pass

# ---------------------------------------------------------------- constants --

VOID = {"area", "base", "br", "col", "embed", "hr", "img", "input",
        "link", "meta", "param", "source", "track", "wbr"}

# Words that make a <dd> self-explanatory as a bare count.
HIDE_HINT = re.compile(r"(display\s*:\s*none|visibility\s*:\s*hidden|font-size\s*:\s*0|"
                       r"text-indent\s*:\s*-\d{3,}|opacity\s*:\s*0(?:\.0+)?\s*[;\"']|"
                       r"position\s*:\s*absolute\s*;\s*left\s*:\s*-\d{4,})", re.I)
MULTI_WS = re.compile(r"[ \t\r\n\f\v]+")
NUM = re.compile(r"\d")
# U+FFFD (undecodable) and U+9225 (the GBK reading of the first two bytes of
# U+2014 and the curly quotes) are what an ANSI round-trip leaves behind.
MOJIBAKE = re.compile("[\ufffd\u9225]")
NUM_UNIT = re.compile(
    r"\d[\d.,]*\s*(?:kg|g\b|mg|t\b|tonnes?|km\u00b2|km2|m\u00b2|m2|km|cm|mm|m\b|mi\b|ft\b|"
    r"ha\b|%|\u00b0C|\u00b0|years?|yrs?\b|yr\b|days?|weeks?|months?|hours?|minutes?|"
    r"individuals?|records?|observations?|countries|species|subspecies|genera|litters?|"
    r"offspring|kg\s*/\s*day|mm\s*/\s*year|per\s+year)", re.I)
YEAR = re.compile(r"\b(1[6-9]\d\d|20\d\d)\b")
DOI = re.compile(r"doi\.org/10\.\d{4,9}/\S+", re.I)
PRIMARY = ("doi.org", "gbif.org", "iucnredlist.org", "mammaldiversity.org",
           "itis.gov", "ncbi.nlm.nih.gov", "eol.org", "esa.org", "journals.",
           "onlinelibrary.wiley", "link.springer", "nature.com", "science.org",
           "biodiversitylibrary.org", "si.edu", "amnh.org")
AI_BOTS = ("GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot",
           "Claude-User", "Claude-SearchBot", "PerplexityBot", "Perplexity-User",
           "Google-Extended", "Applebot-Extended", "CCBot", "Bingbot",
           "DuckDuckBot", "YandexBot", "Amazonbot", "meta-externalagent")
PRONOUN_START = {"it", "its", "they", "their", "this", "these", "those",
                 "he", "she", "his", "her", "such", "the former", "the latter"}

TITLE_MIN, TITLE_MAX = 15, 62
DESC_MIN, DESC_MAX = 60, 160
MIN_RATIO = 0.08            # text chars / markup chars
MIN_WORDS = {"species": 350, "default": 250}
DUP_JACCARD = 0.50
BOILER_DF = 0.60            # shingle shared by >=60% of pages counts as boilerplate
SHINGLE = 10


SITE_HOST = "worldmammals.com"


def canon_path(rel):
    """Cloudflare Pages 308-redirects /x.html to /x, so /x is the canonical form."""
    if rel in ("index.html", ""):
        return "/"
    if rel.endswith("/index.html"):
        return "/" + rel[:-len("/index.html")] + "/"
    return "/" + (rel[:-5] if rel.endswith(".html") else rel)


def canon_url(rel):
    return "https://" + SITE_HOST + canon_path(rel)


def target_exists(dist, page_rel, tgt):
    """Resolve an internal link the way the host does: extensionless wins."""
    if tgt.startswith("/"):
        base = dist / tgt.lstrip("/")
    else:
        base = (dist / page_rel).parent / tgt
    cands = [base]
    if base.suffix != ".html":
        try:
            cands.append(base.with_suffix(".html"))
        except ValueError:
            pass
    cands.append(base / "index.html")
    for c in cands:
        try:
            if c.is_file():
                return True
        except OSError:
            pass
    return False


def norm(s):
    return MULTI_WS.sub(" ", s or "").strip()


# --------------------------------------------------------------------- DOM --

class Text:
    __slots__ = ("data",)
    def __init__(self, data):
        self.data = data


class Node:
    __slots__ = ("tag", "attrs", "children", "parent")
    def __init__(self, tag, attrs, parent):
        self.tag = tag
        self.attrs = attrs
        self.children = []
        self.parent = parent


class DOM(HTMLParser):
    """Tolerant DOM builder — enough for linting, no third-party parser."""

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.root = Node("#root", {}, None)
        self.stack = [self.root]
        self.raw = None            # (node, [chunks]) while inside script/style

    def handle_starttag(self, tag, attrs):
        a = {k: (v if v is not None else "") for k, v in attrs}
        n = Node(tag, a, self.stack[-1])
        self.stack[-1].children.append(n)
        if tag in ("script", "style"):
            self.raw = (n, [])
        if tag not in VOID:
            self.stack.append(n)

    def handle_startendtag(self, tag, attrs):
        self.handle_starttag(tag, attrs)
        if tag not in VOID and len(self.stack) > 1 and self.stack[-1].tag == tag:
            self.stack.pop()

    def handle_endtag(self, tag):
        if self.raw and self.raw[0].tag == tag:
            self.raw[0].children.append(Text("".join(self.raw[1])))
            self.raw = None
        if tag in VOID:
            return
        for i in range(len(self.stack) - 1, 0, -1):
            if self.stack[i].tag == tag:
                del self.stack[i:]
                return

    def handle_data(self, data):
        if self.raw:
            self.raw[1].append(data)
        elif data.strip():
            self.stack[-1].children.append(Text(data))


def walk(node, out=None):
    if out is None:
        out = []
    out.append(node)
    for c in node.children:
        if isinstance(c, Node):
            walk(c, out)
    return out


def find_all(node, tag):
    return [n for n in walk(node) if n.tag == tag]


def first(node, tag):
    for n in walk(node):
        if n.tag == tag:
            return n
    return None


def text_of(node, skip=("script", "style", "template")):
    parts = []
    def rec(n):
        for c in n.children:
            if isinstance(c, Text):
                parts.append(c.data)
            elif c.tag not in skip:
                rec(c)
    rec(node)
    return norm(" ".join(parts))


def has_class(n, name):
    return name in (n.attrs.get("class") or "").split()


class Page:
    def __init__(self, path, dist):
        self.path = path
        self.rel = path.relative_to(dist).as_posix()
        self.html = path.read_text("utf-8", errors="replace")
        d = DOM()
        d.feed(self.html)
        self.dom = d.root
        self.title = (first(self.dom, "title") and text_of(first(self.dom, "title"))) or ""
        self.meta = {}
        for m in find_all(self.dom, "meta"):
            k = m.attrs.get("name") or m.attrs.get("property") or ""
            if k and "content" in m.attrs:
                self.meta.setdefault(k.lower(), m.attrs["content"])
        self.canonical = ""
        for l in find_all(self.dom, "link"):
            if l.attrs.get("rel", "").lower() == "canonical":
                self.canonical = l.attrs.get("href", "")
        self.ld_blocks = []
        self.ld_error = None
        for s in find_all(self.dom, "script"):
            if s.attrs.get("type", "").lower() == "application/ld+json":
                blob = ""
                for c in s.children:
                    if isinstance(c, Text):
                        blob += c.data
                try:
                    self.ld_blocks.append(json.loads(blob))
                except Exception as e:
                    self.ld_error = str(e)
        self.flow = self._flow()
        self.body_text = text_of(find_all(self.dom, "main")[0]) if find_all(self.dom, "main") else text_of(self.dom)
        self.findings = []
        self.words = len(re.findall(r"[A-Za-z\u4e00-\u9fff][\w'\u2019\-]*", self.body_text))

    def _flow(self):
        """Document-order list of block items: (kind, level, text)."""
        items = []
        def rec(n):
            for c in n.children:
                if not isinstance(c, Node):
                    continue
                if c.tag in ("script", "style", "template"):
                    continue
                if has_class(c, "cap") or has_class(c, "src") or has_class(c, "map-note"):
                    continue          # catalogue chrome and source notes are not prose
                if c.tag in ("h1", "h2", "h3", "h4", "h5", "h6"):
                    items.append(("h", int(c.tag[1]), text_of(c)))
                elif c.tag in ("p", "dd", "li", "td", "blockquote"):
                    t = text_of(c)
                    if t:
                        items.append(("p", 0, t))
                else:
                    rec(c)
        main = find_all(self.dom, "main")
        rec(main[0] if main else self.dom)
        return items

    def add(self, level, cat, code, msg):
        self.findings.append({"level": level, "cat": cat, "code": code, "msg": msg})

    # -- helpers ------------------------------------------------------------
    def ld_flat(self):
        out = []
        def rec(o):
            if isinstance(o, dict):
                if "@graph" in o:
                    for x in o["@graph"]:
                        rec(x)
                    if len(o) == 1 or set(o) <= {"@context", "@graph"}:
                        return
                out.append(o)
                for v in o.values():
                    if isinstance(v, (dict, list)):
                        rec(v)
            elif isinstance(o, list):
                for x in o:
                    rec(x)
        for b in self.ld_blocks:
            rec(b)
        return out

    def ld_types(self):
        t = set()
        for o in self.ld_flat():
            ty = o.get("@type")
            if isinstance(ty, str):
                t.add(ty)
            elif isinstance(ty, list):
                t |= set(ty)
        return t


# ------------------------------------------------------------------- rules --

def check_head(p):
    if not p.title:
        p.add("hard", "SEO", "S01", "missing <title>")
    else:
        n = len(p.title)
        if n < TITLE_MIN or n > TITLE_MAX:
            p.add("warn" if n <= 72 else "hard", "SEO", "S02",
                  f"title is {n} chars (target {TITLE_MIN}-{TITLE_MAX}); Google truncates past ~60")
    desc = p.meta.get("description", "")
    if not desc:
        p.add("hard", "SEO", "S03", "missing meta description")
    else:
        n = len(desc)
        if n < DESC_MIN or n > DESC_MAX:
            p.add("hard", "SEO", "S04", f"description is {n} chars (target {DESC_MIN}-{DESC_MAX})")

    if not p.canonical:
        p.add("hard", "SEO", "S05", "missing rel=canonical")
    else:
        sp = urlsplit(p.canonical)
        if sp.scheme != "https":
            p.add("hard", "SEO", "S06", "canonical is not https")
        if "worldmammals.com" not in sp.netloc:
            p.add("hard", "SEO", "S07", f"canonical host is {sp.netloc!r}")
        if sp.query or sp.fragment:
            p.add("hard", "SEO", "S08", "canonical carries a query or fragment")
        want = canon_path(p.rel)
        got = sp.path or "/"
        if got.rstrip("/") != want.rstrip("/") and not (want == "/" and got in ("", "/")):
            p.add("hard", "SEO", "S09", f"canonical path {got!r} does not match the canonical URL ({want!r})")
        if got.endswith(".html"):
            p.add("hard", "SEO", "S09b",
                  f"canonical ends in .html, but the host 308-redirects that to {want!r}")

    robots = p.meta.get("robots", "")
    if "noindex" in robots:
        p.add("hard", "SEO", "S10", "robots meta says noindex — must not ship in sitemap")

    lang = (p.dom.children and "") or ""
    html_n = first(p.dom, "html")
    if html_n is None or not html_n.attrs.get("lang"):
        p.add("hard", "SEO", "S11", "<html lang> missing")
    else:
        lang = html_n.attrs["lang"].strip()
        if not re.match(r"^[a-z]{2}(-[A-Za-z]{2,4})?$", lang):
            p.add("hard", "SEO", "S12", f"lang={lang!r} is not a BCP-47 tag")

    for need in ("og:title", "og:description", "og:url", "og:image", "og:type"):
        if need not in p.meta:
            p.add("hard", "SEO", "S13", f"missing {need}")
    ogimg = p.meta.get("og:image", "")
    if ogimg and not ogimg.startswith("https://"):
        p.add("hard", "SEO", "S14", "og:image must be absolute https")
    if "og:image:width" not in p.meta or "og:image:height" not in p.meta:
        p.add("hard", "SEO", "S15", "og:image dimensions missing (X/Pinterest need them)")
    if p.meta.get("og:url") and p.canonical and p.meta["og:url"] != p.canonical:
        p.add("warn", "SEO", "S16", "og:url differs from canonical")


def check_structure(p):
    mains = find_all(p.dom, "main")
    if len(mains) != 1:
        p.add("hard", "AI", "A01", f"{len(mains)} <main> landmarks (need exactly 1)")
    h1 = find_all(p.dom, "h1")
    if len(h1) != 1:
        p.add("hard", "SEO", "S20", f"{len(h1)} <h1> (need exactly 1)")
    if not find_all(p.dom, "footer"):
        p.add("soft", "AI", "A02", "no <footer> landmark")
    navs = find_all(p.dom, "nav")
    for n in navs:
        if not (n.attrs.get("aria-label") or n.attrs.get("aria-labelledby")):
            p.add("soft", "AI", "A03", "<nav> without aria-label")
    # heading order
    levels = [c for k, c, t in p.flow if k == "h"]
    prev = 0
    for lv in levels:
        if prev and lv > prev + 1:
            p.add("hard", "SEO", "S21", f"heading level jumps h{prev} -> h{lv}")
            break
        prev = lv
    # details = hidden text
    nd = find_all(p.dom, "details")
    if nd:
        p.add("hard", "AI", "A04", f"{len(nd)} <details> block(s) — content must be flat text")
    for t in ("summary",):
        if find_all(p.dom, t):
            p.add("soft", "AI", "A05", f"<{t}> present")
    # hidden text
    for n in walk(p.dom):
        if n.tag in ("script", "style", "template", "#root"):
            continue
        st = n.attrs.get("style", "")
        if st and HIDE_HINT.search(st):
            if "modal" not in (n.attrs.get("class", "") + n.attrs.get("id", "")) and n.attrs.get("role") != "dialog":
                p.add("hard", "SEO", "S22", f"<{n.tag}> hides text via inline style — cloaking risk")
        if "hidden" in n.attrs and n.tag not in ("input", "option", "button", "select", "textarea"):
            cls = n.attrs.get("class", "") + n.attrs.get("id", "")
            if not ("modal" in cls or n.attrs.get("role") == "dialog" or n.attrs.get("aria-hidden") == "true"):
                p.add("warn", "SEO", "S23", f"<{n.tag} hidden> may hide indexable text")
    # text/markup ratio, measured on <main> so decorative chrome does not count
    main = find_all(p.dom, "main")
    denom = len(p.html)
    if main:
        denom = max(1, sum(len(c.data) if isinstance(c, Text) else len(c.tag) for c in main[0].children) + len(p.body_text))
    ratio = len(p.body_text) / max(1, denom)
    if ratio < MIN_RATIO:
        p.add("hard", "AI", "A06", f"text/markup ratio {ratio:.3f} < {MIN_RATIO}")
    # thin content
    kind = "species" if p.rel.startswith("species/") else "default"
    floor = MIN_WORDS[kind]
    if p.words < floor:
        p.add("hard", "SEO", "S24", f"{p.words} words of body text < {floor} (thin content)")


def check_links(p, dist):
    dead, empty = [], []
    for a in find_all(p.dom, "a"):
        href = a.attrs.get("href", "")
        if not href or href.strip() in ("#", "javascript:void(0)", "javascript:;"):
            empty.append(text_of(a)[:40] or "(no text)")
            continue
        if href.startswith(("http://", "https://", "mailto:", "tel:")):
            continue
        if href.startswith("#"):
            continue
        target = href.split("#")[0].split("?")[0]
        if not target:
            continue
        if not target_exists(dist, p.rel, unquote(target)):
            dead.append(href)
    if empty:
        p.add("hard", "SEO", "S25", f"{len(empty)} dead link(s) href='#' or empty: {empty[:4]}")
    if dead:
        p.add("hard", "SEO", "S26", f"{len(dead)} internal link(s) to non-existent files: {dead[:5]}")


def check_ld(p):
    if not p.ld_blocks:
        p.add("hard", "SEO", "S30", "no JSON-LD")
        return
    if p.ld_error:
        p.add("hard", "SEO", "S31", f"JSON-LD does not parse: {p.ld_error}")
        return
    types = p.ld_types()
    if "WebPage" not in types:
        p.add("soft", "SEO", "S32", "no WebPage node")
    if "BreadcrumbList" not in types:
        p.add("warn", "SEO", "S33", "no BreadcrumbList")
    flat = p.ld_flat()
    # absolute urls only
    for o in flat:
        for k in ("url", "@id", "image"):
            v = o.get(k)
            if isinstance(v, str) and v.startswith("/"):
                p.add("hard", "SEO", "S34", f"JSON-LD {k} is relative: {v}")
    # dates
    has_mod = any(o.get("dateModified") for o in flat)
    if not has_mod:
        p.add("warn", "GEO", "G01", "JSON-LD has no dateModified — engines cannot judge freshness")
    # entity anchoring
    same = set()
    for o in flat:
        s = o.get("sameAs")
        if isinstance(s, str):
            same.add(s)
        elif isinstance(s, list):
            same |= {x for x in s if isinstance(x, str)}
    if len(same) < 2:
        p.add("warn", "GEO", "G02", f"only {len(same)} sameAs authority link(s) — entity is under-anchored")
    if not any(o.get("author") or o.get("publisher") for o in flat):
        p.add("soft", "GEO", "G03", "no author/publisher in JSON-LD")

    # structured data must match visible text (spam policy)
    visible = MULTI_WS.sub(" ", text_of(p.dom)).lower()
    for o in flat:
        for k in ("scientificName", "conservationStatus", "name"):
            v = o.get(k)
            if isinstance(v, str) and len(v) > 2:
                if v.split("(")[0].strip().lower() not in visible:
                    p.add("hard", "SEO", "S35",
                          f"JSON-LD {k}={v!r} is not present in the visible text (structured-data spam)")


def check_geo(p):
    # G10 answer-first block
    paras = [t for k, l, t in p.flow if k == "p"]
    if not paras:
        p.add("hard", "GEO", "G10", "no prose at all")
        return
    lead = paras[0]
    lw = len(lead.split())
    if lw < 25 or lw > 90:
        p.add("hard", "GEO", "G11", f"lead answer is {lw} words (want 25-90, extractable)")
    if not NUM.search(lead):
        p.add("hard", "GEO", "G12", "lead answer contains no number — nothing to quote")
    lt = lead.lower()
    if not (p.meta.get("og:title", "").split("(")[0].strip().lower()[:6] in lt or "species" in lt):
        pass

    # G13 question headings answered immediately, self-contained
    qs = [(i, t) for i, (k, l, t) in enumerate(p.flow) if k == "h" and t.strip().endswith("?")]
    if len(qs) < 5:
        p.add("hard", "GEO", "G13", f"only {len(qs)} question heading(s) — want >=5")
    for i, q in qs:
        nxt = p.flow[i + 1] if i + 1 < len(p.flow) else None
        if not nxt or nxt[0] != "p":
            p.add("hard", "GEO", "G14", f"question {q[:50]!r} is not followed by an answer paragraph")
        elif len(nxt[2].split()) < 8:
            p.add("warn", "GEO", "G15", f"answer to {q[:40]!r} is {len(nxt[2].split())} words — too thin to quote")

    # G16 self-contained sentences
    bad = 0
    for t in paras:
        w = t.split()
        if len(w) < 10:
            continue
        if w[0].lower().strip(",.!") in PRONOUN_START:
            bad += 1
            p.add("soft", "GEO", "G16", f"paragraph opens with a bare pronoun: {t[:60]!r}")
    if not paras:
        p.add("hard", "GEO", "G17", "no paragraphs")

    # G18 every statistic carries a unit
    for dl in find_all(p.dom, "dl"):
        for dd in find_all(dl, "dd"):
            t = text_of(dd)
            m = re.search(r"\d[\d.,]*", t)
            if not m:
                continue
            val = m.group(0).replace(",", "")
            try:
                num = float(val)
            except ValueError:
                continue
            if 1600 <= num <= 2100 and not re.search(r"\d", re.sub(r"\b(1[6-9]\d\d|20\d\d)\b", "", t)):
                continue                      # a year (e.g. an authority citation), not a measurement
            if num >= 10 and not NUM_UNIT.search(t):
                p.add("hard", "GEO", "G18", f"bare number with no unit: <dd>{t!r}")

    # G19 a section that reports measurements must show where they came from
    for sec in find_all(p.dom, "section"):
        if has_class(sec, "lead"):
            continue                          # the lead summarises sections that carry the sources
        txt = text_of(sec)
        if len(NUM_UNIT.findall(txt)) < 2:
            continue
        has_src = any(has_class(n, "src") for n in walk(sec)) or find_all(sec, "cite")
        if not has_src:
            p.add("hard", "GEO", "G19",
                  f"section with measurements has no visible source line (.src / <cite>): {txt[:50]!r}")
        else:
            src = " ".join(text_of(n) for n in walk(sec) if has_class(n, "src"))
            if src and not YEAR.search(src) and not DOI.search(src):
                p.add("warn", "GEO", "G20", f"source line has no year or DOI: {src[:60]!r}")

    # G21 citations out
    ext = []
    for a in find_all(p.dom, "a"):
        h = a.attrs.get("href", "")
        if h.startswith("https://"):
            ext.append(h)
    if len(ext) < 3:
        p.add("hard", "GEO", "G21", f"only {len(ext)} outbound citations (want >=3)")
    if not any(any(d in h for d in PRIMARY) for h in ext):
        p.add("warn", "GEO", "G22", "no citation to a primary data source")

    # G23 machine-readable date
    times = find_all(p.dom, "time")
    dts = [t.attrs.get("datetime", "") for t in times]
    if not any(re.match(r"^\d{4}-\d{2}(-\d{2})?", d) for d in dts):
        p.add("hard", "GEO", "G23", "no <time datetime=ISO> — freshness is unreadable")
    for d in dts:
        if d and not re.match(r"^\d{4}-\d{2}(-\d{2})?([T ]\d{2}:\d{2}(:\d{2})?(Z|[+-]\d{2}:?\d{2})?)?$", d):
            p.add("warn", "GEO", "G24", f"<time datetime={d!r}> is not ISO 8601")

    # G25 definition lists for fact pairs
    if not find_all(p.dom, "dl"):
        p.add("soft", "GEO", "G25", "no <dl> — fact pairs are the most-quoted format")


def check_text_quality(p):
    # repeated sentences inside the page
    sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", p.body_text) if len(s.strip()) > 40]
    seen = {}
    for s in sents:
        seen[s] = seen.get(s, 0) + 1
    for s, c in seen.items():
        if c > 1:
            p.add("warn", "SEO", "S40", f"sentence repeated {c}x on the page: {s[:50]!r}")
    # keyword stuffing: a single 2-gram > 4% of words
    words = re.findall(r"[a-z']+", p.body_text.lower())
    if len(words) > 100:
        grams = {}
        for i in range(len(words) - 1):
            g = words[i] + " " + words[i + 1]
            grams[g] = grams.get(g, 0) + 1
        top = max(grams.items(), key=lambda kv: kv[1])
        if top[1] / len(words) > 0.04:
            p.add("warn", "SEO", "S41", f"phrase {top[0]!r} is {top[1]/len(words):.1%} of the body — stuffing risk")


def check_encoding(p):
    """Damaged text is the one defect no other rule can see.

    A file read as ANSI/GBK and written back as UTF-8 turns every em dash, curly
    quote and ellipsis into U+FFFD or into the GBK reading of the E2 80 bytes
    (鈥, U+9225) followed by a stray '?'. The page still parses, still validates,
    still passes every other rule — it just says 鈥?where a dash should be.
    """
    if p.html.startswith("\ufeff"):
        p.add("hard", "SEO", "S42", "file starts with a byte-order mark")
    m = MOJIBAKE.search(p.html)
    if m:
        i = m.start()
        ctx = p.html[max(0, i - 30):i + 30].replace("\n", " ")
        p.add("hard", "SEO", "S42",
              f"{len(MOJIBAKE.findall(p.html))} mojibake character(s) — text was decoded "
              f"as GBK: …{ctx}…")


def shingles(text, n=SHINGLE):
    w = re.findall(r"[a-z0-9']+", text.lower())
    return {" ".join(w[i:i + n]) for i in range(len(w) - n + 1)}


def check_site(pages, dist):
    problems = []
    by_rel = {p.rel: p for p in pages}

    # -- sitemap
    sm = dist / "sitemap.xml"
    listed = []
    if not sm.exists():
        problems.append(("hard", "SEO", "T01", "no sitemap.xml"))
    else:
        raw = sm.read_text("utf-8", errors="replace")
        listed = re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", raw)
        if "<lastmod>" not in raw:
            problems.append(("warn", "SEO", "T02", "sitemap has no <lastmod>"))
        wanted = {canon_url(p.rel) for p in pages if p.rel != "404.html"}
        got = set(listed)
        for u in sorted(wanted - got):
            problems.append(("hard", "SEO", "T04", f"page missing from sitemap: {u}"))
        for u in sorted(got - wanted):
            problems.append(("hard", "SEO", "T03", f"sitemap lists a URL that is not a page here: {u}"))

    # -- noindex pages in sitemap
    for p in pages:
        if "noindex" in p.meta.get("robots", "") and canon_url(p.rel) in listed:
            problems.append(("hard", "SEO", "T05", f"noindex page is in the sitemap: {p.rel}"))

    # -- robots.txt
    rb = dist / "robots.txt"
    if not rb.exists():
        problems.append(("hard", "SEO", "T06", "no robots.txt"))
    else:
        rtxt = rb.read_text("utf-8", errors="replace")
        if "Sitemap:" not in rtxt:
            problems.append(("hard", "SEO", "T07", "robots.txt does not declare the sitemap"))
        if re.search(r"^\s*Disallow:\s*/\s*$", rtxt, re.M):
            problems.append(("hard", "GEO", "T08", "robots.txt disallows everything"))
        for bot in ("GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended", "OAI-SearchBot"):
            if bot not in rtxt:
                problems.append(("warn", "GEO", "T09", f"robots.txt does not name {bot} — citation blocked or undefined"))

    # -- llms.txt
    if not (dist / "llms.txt").exists():
        problems.append(("warn", "GEO", "T10", "no llms.txt (machine-readable site summary)"))

    # -- 404
    if not (dist / "404.html").exists():
        problems.append(("hard", "SEO", "T11", "no 404.html — Pages will serve the homepage with a 404 status (soft 404)"))

    # -- duplicate bodies
    sh = {p.rel: shingles(p.body_text) for p in pages}
    n = len(pages)
    df = {}
    inv = {}
    for rel, s in sh.items():
        for x in s:
            df[x] = df.get(x, 0) + 1
            inv.setdefault(x, set()).add(rel)
    boiler = {x for x, c in df.items() if n >= 3 and c / n >= BOILER_DF}
    for rel, s in sh.items():
        if rel == "404.html":
            continue
        core = s - boiler
        if n >= 3 and len(core) < 40:
            problems.append(("hard", "SEO", "T12",
                             f"{rel}: only {len(core)} non-boilerplate shingles — the page is template with no unique body"))
    if n >= 2:
        pairs = set()
        for x, rels in inv.items():
            if x in boiler or len(rels) < 2:
                continue
            rs = sorted(rels)
            for i in range(len(rs)):
                for j in range(i + 1, len(rs)):
                    pairs.add((rs[i], rs[j]))
        for a, b in pairs:
            ca, cb = sh[a] - boiler, sh[b] - boiler
            if not ca or not cb:
                continue
            j = len(ca & cb) / len(ca | cb)
            if j >= DUP_JACCARD:
                problems.append(("hard", "SEO", "T13",
                                 f"{a} and {b} are {j:.0%} identical (near-duplicate, scaled-content risk)"))

    # -- unique word count
    if n >= 3:
        for rel, s in sh.items():
            if rel == "404.html":
                continue
            core = s - boiler
            uw = len({w for x in core for w in x.split()})
            kind = "species" if rel.startswith("species/") else "default"
            if uw < MIN_WORDS[kind] * 0.7:
                problems.append(("warn", "SEO", "T14",
                                 f"{rel}: only ~{uw} unique words after removing shared boilerplate"))

    # -- duplicate titles / descriptions
    for key, code, label in (("title", "T15", "title"), ("description", "T16", "description")):
        seen = {}
        for p in pages:
            v = p.title if key == "title" else p.meta.get("description", "")
            if not v:
                continue
            seen.setdefault(v.strip().lower(), []).append(p.rel)
        for v, rels in seen.items():
            if len(rels) > 1:
                problems.append(("hard", "SEO", code, f"duplicate {label} on {rels}"))

    return problems


# -------------------------------------------------------------------- main --

def check_404(p):
    """The error page is not content: it only has to be honest about being an error."""
    if not p.title:
        p.add("hard", "SEO", "E01", "404 page has no <title>")
    if "noindex" not in p.meta.get("robots", ""):
        p.add("hard", "SEO", "E02", "404 page must carry robots noindex")
    if find_all(p.dom, "h1") == []:
        p.add("soft", "SEO", "E03", "404 page has no <h1>")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("dist")
    ap.add_argument("--json", dest="json_out")
    ap.add_argument("--quiet", action="store_true")
    ap.add_argument("--page")
    a = ap.parse_args()

    dist = Path(a.dist).resolve()
    files = sorted([p for p in dist.rglob("*.html")])
    if not files:
        print("no html under", dist)
        return 2
    pages = [Page(f, dist) for f in files]
    if a.page:
        pages = [p for p in pages if a.page in p.rel]

    for p in pages:
        if p.rel == "404.html":
            check_404(p)
            continue
        check_head(p)
        check_structure(p)
        check_links(p, dist)
        check_ld(p)
        check_geo(p)
        check_text_quality(p)
        check_encoding(p)

    site = check_site([Page(f, dist) for f in files], dist) if not a.page else []

    hard = warn = soft = 0
    report = {"pages": [], "site": []}
    for p in pages:
        n_h = sum(1 for f in p.findings if f["level"] == "hard")
        n_w = sum(1 for f in p.findings if f["level"] == "warn")
        n_s = sum(1 for f in p.findings if f["level"] == "soft")
        hard += n_h; warn += n_w; soft += n_s
        report["pages"].append({"page": p.rel, "words": p.words,
                                "hard": n_h, "warn": n_w, "soft": n_s,
                                "findings": p.findings})
        if not a.quiet:
            status = "FAIL" if n_h else ("ok  " if not n_w else "warn")
            print(f"\n{status}  {p.rel}   ({p.words} words)")
            for f in sorted(p.findings, key=lambda x: {"hard": 0, "warn": 1, "soft": 2}[x["level"]]):
                mark = {"hard": "  X ", "warn": "  ! ", "soft": "  . "}[f["level"]]
                print(f"{mark}{f['cat']}/{f['code']}  {f['msg']}")

    for lv, cat, code, msg in site:
        report.setdefault("site", []).append({"level": lv, "cat": cat, "code": code, "msg": msg})
        if lv == "hard": hard += 1
        elif lv == "warn": warn += 1
        else: soft += 1
        if not a.quiet:
            mark = {"hard": "  X ", "warn": "  ! ", "soft": "  . "}[lv]
            print(f"\nSITE {mark}{cat}/{code}  {msg}")

    print(f"\n{'-'*64}\n{len(pages)} page(s)  |  {hard} hard  {warn} warn  {soft} soft")
    print("RESULT:", "BLOCKED" if hard else "PASS")

    if a.json_out:
        Path(a.json_out).write_text(json.dumps(report, ensure_ascii=False, indent=1), "utf-8")
    return 1 if hard else 0


if __name__ == "__main__":
    sys.exit(main())
