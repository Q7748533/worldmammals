"""Check the live method page: new sections present, no mojibake, dashes intact."""
import ssl
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (worldmammals-verify)"}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

req = urllib.request.Request("https://worldmammals.com/method", headers=UA)
with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
    html = r.read().decode("utf-8")

print("bytes:", len(html.encode()))
for marker in ["What the data covers", "cov-bar", "doc-sec-head", "doc-index",
               "id=\"coverage\"", "As of"]:
    print(f"  {marker!r}: {marker in html}")
print("  em dashes:", html.count("\u2014"))
print("  mojibake (U+9225):", html.count("\u9225"))
print("  replacement char:", html.count("\ufffd"))
print("  starts with BOM:", html.startswith("\ufeff"))
