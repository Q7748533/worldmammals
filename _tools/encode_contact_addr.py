"""Encode the contact address so Cloudflare stops rewriting it.

The zone's Email Address Obfuscation turns every mailto link into
/cdn-cgi/l/email-protection#... and the visible text into "[email protected]",
which means the contact page shows no address to a reader without JavaScript —
and adds a script the privacy page says does not exist. The zone setting cannot
be changed with this API token (403), so the @ is written as &#64;, which the
browser renders identically and the obfuscator does not match.

JSON-LD is left alone: it is JSON, not HTML, and an entity there would be
literal text.
"""
import io
import re

ADDR = "hello@worldmammals.com"
ENC = "hello&#64;worldmammals.com"

for name in ["privacy", "licences", "terms", "contact"]:
    path = rf"D:\雷达\mammal\proto\{name}.html"
    s = io.open(path, encoding="utf-8").read()

    # split around the JSON-LD block(s) so structured data keeps the real address
    parts = re.split(r'(<script type="application/ld\+json">.*?</script>)', s, flags=re.S)
    changed = 0
    for i, chunk in enumerate(parts):
        if chunk.startswith('<script type="application/ld+json">'):
            continue
        changed += chunk.count(ADDR)
        parts[i] = chunk.replace(ADDR, ENC)
    out = "".join(parts)

    if changed:
        io.open(path, "w", encoding="utf-8", newline="\n").write(out)
    print(f"{name}.html: encoded {changed} occurrence(s); "
          f"plain left in JSON-LD: {out.count(ADDR)}")
