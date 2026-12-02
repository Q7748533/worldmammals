"""Repair the em dashes destroyed by a PowerShell Set-Content round-trip.

Windows PowerShell read the file as ANSI and wrote it back as UTF-8, so every
U+2014 became U+9225 ('鈥', the GBK reading of the E2 80 bytes) followed by a
stray '?', and the write added a BOM. The source is the only copy, so repair it
in place. seo_lint.py rule S42 now blocks this from ever shipping again.
"""
import io

MANGLE = "\u9225"       # 鈥
EM = "\u2014"
BOM = "\ufeff"

for path in [r"D:\雷达\mammal\proto\method.html",
             r"D:\雷达\mammal\proto\c.css"]:
    s = io.open(path, encoding="utf-8").read()
    before = s.count(MANGLE) + s.count(BOM)
    if not before:
        print(f"{path}: clean")
        continue
    s = s.replace(MANGLE + "?", EM).replace(MANGLE, EM)
    if s.startswith(BOM):
        s = s[1:]
    io.open(path, "w", encoding="utf-8", newline="\n").write(s)
    print(f"{path}: repaired {before} damaged char(s); em dashes now {s.count(EM)}")
