"""Prove on the wire that the served HTML points at this build's stylesheet.

The redesign looked like it had not happened because the HTML had moved on and
the stylesheet had not. This checks the one thing that closes that gap: the URL
the live page actually asks for, and whether that URL serves the CSS we built.
"""
import hashlib
import re
import ssl
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (worldmammals-verify)"}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        return r.status, r.headers, r.read()


local_css = open(r"D:\雷达\mammal\dist\c.css", "rb").read().replace(b"\r\n", b"\n")
local_sha = hashlib.sha1(local_css).hexdigest()[:8]
print(f"local c.css hash: {local_sha}")

for page in ["/", "/method", "/species/panthera-tigris"]:
    status, _, body = get("https://worldmammals.com" + page)
    html = body.decode("utf-8", "replace")
    m = re.search(r'href="([^"]*c\.css[^"]*)"', html)
    s = re.search(r'src="([^"]*motion\.js[^"]*)"', html)
    print(f"\n{page}  {status}")
    print(f"  stylesheet asked for: {m.group(1) if m else 'MISSING'}")
    print(f"  script asked for:     {s.group(1) if s else 'MISSING'}")
    if m:
        css_url = "https://worldmammals.com/" + m.group(1).lstrip("./")
        cstatus, ch, cbody = get(css_url)
        served = cbody.replace(b"\r\n", b"\n")
        print(f"  that URL: {cstatus}  {len(cbody)} B"
              f"  {'SERVES THIS BUILD' if served == local_css else 'SERVES SOMETHING ELSE'}")
        print(f"  cache-control: {ch.get('cache-control')}")
        print(f"  rule landed: {'yes' if '.lead-thesis' in served.decode('utf-8', 'replace')
                                  else 'NO — .lead-thesis missing'}")
