# -*- coding: utf-8 -*-
"""Print the region of a file around the first match of a needle (ASCII needles only)."""
import sys

sys.stdout.reconfigure(encoding="utf-8")
path, needle = sys.argv[1], sys.argv[2]
before = int(sys.argv[3]) if len(sys.argv) > 3 else 100
after = int(sys.argv[4]) if len(sys.argv) > 4 else 400
h = open(path, encoding="utf-8").read()
i = h.find(needle)
print(h[max(0, i - before) : i + after] if i >= 0 else "NOT FOUND: %s" % needle)
