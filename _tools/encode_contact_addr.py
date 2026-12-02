"""Stop Cloudflare rewriting the contact address.

The zone's Email Address Obfuscation replaces every `href="mailto:..."` with
/cdn-cgi/l/email-protection#... and the visible address with "[email protected]".
The zone setting is not reachable with this token (403), so the address is
written so the obfuscator cannot match it while the browser still sees a normal
mailto link:

    hello&#64;worldmammals.com              -> the @ as a character reference
    &#109;ailto:hello&#64;worldmammals.com  -> the "m" of the scheme as well

HTML character references are decoded in attribute values before the URL is
resolved, so the href arrives as mailto:hello@worldmammals.com. JSON-LD is left
alone: it is JSON, and an entity there would be literal text.
"""
import io
import re

ADDR = "hello@worldmammals.com"
ENC = "hello&#64;worldmammals.com"
ENC_HREF = "&#109;ailto:" + ENC

for name in ["privacy", "licences", "terms", "contact"]:
    path = rf"D:\雷达\mammal\proto\{name}.html"
    s = io.open(path, encoding="utf-8").read()

    parts = re.split(r'(<script type="application/ld\+json">.*?</script>)', s, flags=re.S)
    touched = 0
    for i, chunk in enumerate(parts):
        if chunk.startswith('<script type="application/ld+json">'):
            continue
        before = chunk
        # 1. a plain mailto with the raw address
        chunk = chunk.replace("mailto:" + ADDR, ENC_HREF)
        # 2. a mailto whose @ is already encoded
        chunk = chunk.replace("mailto:" + ENC, ENC_HREF)
        # 3. any remaining bare address
        chunk = chunk.replace(ADDR, ENC)
        if chunk != before:
            touched += 1
        parts[i] = chunk
    out = "".join(parts)

    io.open(path, "w", encoding="utf-8", newline="\n").write(out)
    print(f"{name}.html: hrefs now {out.count(ENC_HREF)}  encoded text {out.count(ENC)}"
          f"  raw left {out.count(ADDR)}")
