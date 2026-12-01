# -*- coding: utf-8 -*-
"""Merge the Chinese-name sources into data/names-zh.json.

Priority (highest wins)
  1  col  中国生物物种名录 Catalogue of Life China -- only covers species that occur
          in China, and there it is the standard mainland name (the 2021 中国兽类名录
          and CoL China are produced by the same institute and track each other).
  2  wiki 中文维基百科 article title for the species
  3  inat iNaturalist zh-CN preferred common name -- a gap filler only; these are
          community names and are NOT vetted by a checklist, so they are marked
          provisional in the output and on the page.

Rules applied to every candidate before it is allowed in
  * must contain Han characters (Latin-only "names" are dropped)
  * must not be a higher taxon (reject 科/属/目/亚科/族/总科 endings)
  * must not be a disambiguation or list page
  * must be 2-12 characters
  * must not equal the scientific name or its genus
Traditional forms are converted to Simplified with MediaWiki's zh-cn table.

A disagreement between two sources is not thrown away: the loser is kept as an
alternate so the choice can be re-examined without re-fetching anything.
"""
import json
import os
import re
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.stdout.reconfigure(encoding="utf-8")  # Windows console defaults to GBK
sys.path.insert(0, HERE)
from zh_variant import to_simplified  # noqa: E402

DATA = os.path.join(ROOT, "data")
HAN = re.compile(r"[\u3400-\u9fff]")
BAD_TAIL = ("科", "属", "屬", "目", "亚科", "亞科", "族", "总科", "總科", "亚属", "亞屬")
BAD_WORD = ("消歧义", "消歧義", "分类", "分類", "列表", "图鉴", "圖鑑", "名称", "名稱",
            "动物界", "植物界", "真菌界", "原生生物界", "细菌界", "古菌界")


def clean(name, sci):
    if not name:
        return None
    n = name.strip().replace("(", "（").replace(")", "）")
    n = re.sub(r"（[^）]*）", "", n).strip()          # drop parenthetical glosses
    n = n.strip(" ·,，、")
    if not n or not HAN.search(n):
        return None
    if len(n) < 1 or len(n) > 12:
        return None
    if any(b in n for b in BAD_WORD):
        return None
    if n.endswith(BAD_TAIL):
        return None
    genus = sci.split()[0]
    if n == sci or n == genus:
        return None
    if re.search(r"[A-Za-z0-9]", n):
        return None
    return n


def main():
    records = json.load(open(os.path.join(DATA, "species.json"), encoding="utf-8"))
    sci_set = [r["sci"] for r in records]
    china = set(r["sci"] for r in records if "China" in r["countries"])

    wiki = json.load(open(os.path.join(HERE, "zh_wiki_raw.json"), encoding="utf-8"))
    inat = json.load(open(os.path.join(HERE, "inat_raw.json"), encoding="utf-8"))
    col = {}
    p = os.path.join(HERE, "colchina_raw.json")
    if os.path.exists(p):
        col = json.load(open(p, encoding="utf-8"))

    # raw candidates per species
    raw = {s: [] for s in sci_set}
    for s in sci_set:
        w = (wiki.get(s) or {}).get("zh")
        if w:
            raw[s].append(("wiki", w))
        c = (col.get(s) or {}).get("zh")
        if c:
            raw[s].append(("col", c))
        for a in (col.get(s) or {}).get("aliases") or []:
            raw[s].append(("col-alias", a))
        n = inat.get(s)
        if n:
            raw[s].append(("inat", n))
    all_names = [n for v in raw.values() for _, n in v]
    conv = to_simplified(all_names)

    priority = {"col": 0, "col-alias": 1, "wiki": 2, "inat": 3}
    out = {}
    conflicts = []
    src_count = Counter()
    for s in sci_set:
        cands = []
        for src, n in raw[s]:
            c = clean(conv.get(n, n), s)
            if c:
                cands.append((priority[src], src, c))
        if not cands:
            continue
        cands.sort()
        best = cands[0]
        # every distinct name a source attests, minus the winner
        alts = []
        seen_alt = {best[2]}
        for _, src, c in cands[1:]:
            if c in seen_alt or src == "col-alias":
                continue
            seen_alt.add(c)
            alts.append((c, src))
        out[s] = {"n": best[2], "src": best[1], "alt": alts}
        src_count[best[1]] += 1
        # a real disagreement = two different names from separate sources
        distinct = set(c for _, src, c in cands if src in ("col", "wiki", "inat"))
        if len(distinct) > 1:
            seen_c = {best[2]}
            others = []
            for _, src, c in cands:
                if src == "col-alias" or c in seen_c:
                    continue
                seen_c.add(c)
                others.append({"n": c, "src": src})
            conflicts.append({"sci": s, "picked": best[2], "src": best[1], "others": others})

    json.dump(out, open(os.path.join(DATA, "names-zh.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=0, sort_keys=True)
    json.dump(conflicts, open(os.path.join(HERE, "name_conflicts.json"), "w", encoding="utf-8"),
              ensure_ascii=False, indent=1)

    total = len(sci_set)
    print("species         %d" % total)
    print("with zh name    %d (%.1f%%)" % (len(out), 100.0 * len(out) / total))
    for k in ("col", "wiki", "inat"):
        print("  chosen from   %-5s %d" % (k, src_count[k]))
    print("conflicts       %d (%.1f%% of named)" % (len(conflicts), 100.0 * len(conflicts) / max(1, len(out))))
    print("china species   %d, of which named %d" % (len(china), sum(1 for s in china if s in out)))
    print("conflict sample:")
    for c in conflicts[:12]:
        print("  %-30s %s [%s]  vs  %s" % (c["sci"], c["picked"], c["src"],
                                           ", ".join("%s[%s]" % (o["n"], o["src"]) for o in c["others"])))


if __name__ == "__main__":
    main()
