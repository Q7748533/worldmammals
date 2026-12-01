# -*- coding: utf-8 -*-
"""Parse MDD's subspecies string into structured records.

MDD packs every subspecies of a species into one field, e.g.

    _L. e. aquilonius_ Blasius, 1842 (synonyms: _biarmicus_ Гептнер, 1948, ...);
    _L. e. carpathous_ De Beaux, 1929;
    _O. r. altus_ (Owen, 1874) (fossil; synonyms: _birdselli_ (Tedford, 1967), ...)

Notes on the format, all of which this parser has to survive:

* `_..._` is MDD's italics markup, not part of the name.
* The trinomial is abbreviated to `L. e. aquilonius`; we expand it back to
  `Lepus europaeus aquilonius` because an abbreviation on its own is unreadable.
* A parenthesised author -- `(Boitard, 1841)` -- is the standard taxonomic signal
  that the taxon was described in a different genus. It is kept as it appears.
* Author strings can contain commas (`Бобринский, Кузнецов & Кузякин, 1944`),
  so splitting on ", " would shred them; the year anchor is used instead.
* The trailing parenthetical can be `(fossil)`, `(synonyms: …)` or both joined by
  `'; '` -- and that inner `;` must not split the subspecies list.
"""
import re

ITEM_NAME = re.compile(r"^_([^_]+)_\s*(.*)$", re.S)
AUTHOR_YEAR = re.compile(r"^(.*?),\s*(\d{4}[a-z]?)$", re.S)
ABBREV = re.compile(r"^([A-Z])\.\s*([a-z])\.\s*(\S+)$")


def split_top(text, sep=";"):
    """Split on `sep` at parenthesis depth 0."""
    out, cur, depth = [], [], 0
    for ch in text:
        if ch == "(":
            depth += 1
        elif ch == ")":
            depth = max(0, depth - 1)
        if ch == sep and depth == 0:
            out.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    out.append("".join(cur))
    return [x.strip() for x in out if x.strip()]


def _peel_meta(item):
    """Pop trailing (fossil) / (synonyms: …) groups off one subspecies entry."""
    metas = []
    while item.endswith(")"):
        i, depth = len(item) - 1, 0
        while i >= 0:
            if item[i] == ")":
                depth += 1
            elif item[i] == "(":
                depth -= 1
                if depth == 0:
                    break
            i -= 1
        if i < 0:
            break
        inner = item[i + 1 : -1].strip()
        head = inner.split(";")[0].split(":")[0].strip().lower()
        if head not in ("fossil", "synonyms"):
            break
        metas.append(inner)
        item = item[:i].rstrip()
    return item, metas


def _author(rest):
    """-> (author, year, parenthesised). A parenthesised author is the taxonomic
    signal that the taxon was first described in another genus."""
    rest = rest.strip().strip(",").strip()
    if not rest:
        return "", "", False
    paren = rest.startswith("(") and rest.endswith(")")
    if paren:
        rest = rest[1:-1].strip()
    m = AUTHOR_YEAR.match(rest)
    if m:
        return m.group(1).strip(), m.group(2), paren
    return rest, "", paren


def _expand(name, genus, epithet):
    m = ABBREV.match(name)
    if m and m.group(1) == genus[0] and m.group(2) == epithet[0]:
        return "%s %s %s" % (genus, epithet, m.group(3))
    return name


def _synonyms(text):
    out = []
    marks = list(re.finditer(r"_([^_]+)_", text))
    for k, m in enumerate(marks):
        stop = marks[k + 1].start() if k + 1 < len(marks) else len(text)
        a, y, p = _author(text[m.end() : stop].strip().rstrip(","))
        out.append({"n": m.group(1).strip(), "a": a, "y": y, "p": p})
    return out


def parse(text, sci):
    """-> [{n, a, y, p, f(fossil), s:[{n,a,y,p}]}, ...]"""
    parts = sci.split()
    if len(parts) < 2 or not text:
        return []
    genus, epithet = parts[0], parts[1]
    out = []
    for item in split_top(text):
        item, metas = _peel_meta(item)
        m = ITEM_NAME.match(item)
        if not m:
            continue
        author, year, paren = _author(m.group(2))
        rec = {"n": _expand(m.group(1).strip(), genus, epithet), "a": author, "y": year,
               "p": paren, "f": False, "s": []}
        for meta in metas:
            for piece in split_top(meta):
                low = piece.lower()
                if low.startswith("fossil"):
                    rec["f"] = True
                elif low.startswith("synonyms"):
                    rec["s"].extend(_synonyms(piece.split(":", 1)[1]))
        out.append(rec)
    return out
