"""Final live checks: the mail link, the footer row, and the sitemap."""
import ssl
import urllib.request

CTX = ssl.create_default_context()
HDR = {"User-Agent": "Mozilla/5.0 (worldmammals-verify)"}


def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers=HDR),
                                  timeout=30, context=CTX).read().decode("utf-8", "replace")


contact = get("https://worldmammals.com/contact")
href = "&#109;ailto:hello&#64;worldmammals.com"
print("contact mail href encoded:", href in contact)
print("no obfuscation           :", "email-protection" not in contact)

home = get("https://worldmammals.com/")
print("home footer row          :", 'class="colophon-links"' in home)
for p in ["/privacy", "/licences", "/terms", "/contact"]:
    print(f"  home links {p:10}: {('href=\"%s\"' % p) in home}")

sm = get("https://worldmammals.com/sitemap.xml")
print("sitemap urls             :", sm.count("<loc>"))
for line in sm.splitlines():
    if "<loc>" in line:
        print("   ", line.strip())
