"""Compare the live c.css with the built one, byte for byte.

Why: the hero statement rendered with both paragraphs at display size, which
only happens if the served stylesheet is older than the one in dist/.
"""
import hashlib
import ssl
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (worldmammals-verify)"}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE


def get(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
        return r.status, r.read()


for url, path in [
    ("https://worldmammals.com/c.css", r"D:\雷达\mammal\dist\c.css"),
    ("https://worldmammals.com/", r"D:\雷达\mammal\dist\index.html"),
]:
    try:
        status, live = get(url)
    except Exception as e:                     # noqa: BLE001
        print(f"{url}\n  FETCH FAILED: {e}")
        continue
    local = open(path, "rb").read()
    print(f"{url}\n  status {status}  live {len(live)} B  local {len(local)} B"
          f"  sha live {hashlib.sha256(live).hexdigest()[:12]}"
          f"  sha local {hashlib.sha256(local).hexdigest()[:12]}"
          f"  {'IDENTICAL' if live == local else 'DIFFERS'}")
    for probe in ("lead p.lead-sub", "lead-sub", "lead p.lead-answer"):
        print(f"    live contains {probe!r}: {probe.encode() in live}")
