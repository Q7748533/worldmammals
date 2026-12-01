# -*- coding: utf-8 -*-
"""Append the document-page styles (method / about) to c.css, once."""
import os, sys
sys.stdout.reconfigure(encoding="utf-8")

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
p = os.path.join(ROOT, "proto", "c.css")

ADD = """
/* ---- document pages (method, about) ---- */
.doc-head { padding: clamp(52px, 8vw, 104px) 0 clamp(18px, 3vw, 32px); }
.doc-k {
  display: block; margin-bottom: 16px; font-family: var(--sans);
  font-size: 12px; font-weight: 600; letter-spacing: .22em;
  text-transform: uppercase; color: var(--brass-ink);
}
.doc-h {
  margin: 0; font-family: var(--serif); font-weight: 300;
  font-size: clamp(34px, 5.4vw, 62px); line-height: 1.03; letter-spacing: -.022em;
}
.doc-lede {
  margin: 22px 0 0; max-width: 62ch; font-size: clamp(17px, 1.6vw, 20px);
  line-height: 1.6; color: var(--ink-2);
}
.tbl { width: 100%; border-collapse: collapse; margin: 8px 0 0; font-family: var(--sans); font-size: 14px; }
.tbl caption {
  caption-side: top; text-align: left; padding-bottom: 12px; font-family: var(--sans);
  font-size: 12px; letter-spacing: .14em; text-transform: uppercase; color: var(--muted);
}
.tbl th, .tbl td {
  text-align: left; padding: 12px 18px 12px 0; border-bottom: 1px solid var(--line);
  vertical-align: top; line-height: 1.5;
}
.tbl thead th { font-size: 12px; font-weight: 600; letter-spacing: .08em; text-transform: uppercase; color: var(--muted); }
.tbl tbody th { font-weight: 500; color: var(--ink); }
.tbl td { color: var(--ink-2); }
@media (max-width: 640px) {
  .tbl, .tbl tbody, .tbl tr, .tbl th, .tbl td { display: block; }
  .tbl thead { display: none; }
  .tbl tr { padding: 14px 0; border-bottom: 0; }
  .tbl th, .tbl td { border: 0; padding: 2px 0; }
  .tbl tbody th { border-top: 1px solid var(--line); padding-top: 14px; }
}
"""

css = open(p, encoding="utf-8").read()
if ".doc-head" in css:
    print("already present")
else:
    open(p, "w", encoding="utf-8").write(css.rstrip() + "\n" + ADD)
    print("appended %d chars, c.css now %d" % (len(ADD), os.path.getsize(p)))
