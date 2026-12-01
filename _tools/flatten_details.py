# -*- coding: utf-8 -*-
"""Flatten <details> synonym blocks into plain text (project rule: no <details>)."""
import re, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
targets = [ROOT / "proto" / "species.html", ROOT / "proto" / "species-b.html",
           ROOT / "proto" / "species-plate.html", ROOT / "proto" / "index.html"]

for p in targets:
    if not p.exists():
        continue
    s = p.read_text("utf-8")
    before = s
    s = re.sub(r'<details class="sub-syn"><summary>(\d+) synonyms</summary>',
               r'<span class="sub-syn"><span class="sub-k">\1 synonyms</span>', s)
    # only close the ones we just opened
    if '<span class="sub-syn">' in s:
        out, depth = [], 0
        pos = 0
        for m in re.finditer(r'<span class="sub-syn">|</details>', s):
            out.append(s[pos:m.start()])
            if m.group(0) == "</details>" and depth > 0:
                out.append("</span>")
                depth -= 1
            else:
                out.append(m.group(0))
                depth += 1
            pos = m.end()
        out.append(s[pos:])
        s = "".join(out)
    s = re.sub(r"<details>\s*", "", s)
    s = re.sub(r"</details>", "", s) if "<details>" not in s else s
    if s != before:
        p.write_text(s, "utf-8")
        print("flattened", p.name, s.count('class="sub-syn"'), "blocks")
    else:
        print("unchanged", p.name)
