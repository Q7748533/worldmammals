"""Compare the live c.css with the built one, and read the cache headers.

Why this exists: the hero statement rendered with both paragraphs at display
size, which only happens if the served stylesheet is older than the one in
dist/. A shared, unfingerprinted stylesheet is invisible breakage — the local
build is always right, only a returning visitor gets the stale copy.

Note on line endings: git stores these files LF and the checkout is CRLF, so a
raw byte comparison always reports DIFFERS. Compare after normalising.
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
        return r.status, r.headers, r.read()


def norm(b):
    return b.replace(b"\r\n", b"\n")


for url, path in [
    ("https://worldmammals.com/c.css", r"D:\雷达\mammal\dist\c.css"),
    ("https://worldmammals.com/", r"D:\雷达\mammal\dist\index.html"),
]:
    try:
        status, headers, live = get(url)
    except Exception as e:                     # noqa: BLE001
        print(f"{url}\n  FETCH FAILED: {e}")
        continue
    local = open(path, "rb").read()
    same = norm(live) == norm(local)
    print(f"{url}\n  status {status}  live {len(live)} B  local {len(local)} B"
          f"  {'SAME CONTENT' if same else 'DIFFERS'}"
          f"  (sha live {hashlib.sha256(norm(live)).hexdigest()[:12]}"
          f" / local {hashlib.sha256(norm(local)).hexdigest()[:12]})")
    print(f"  cache-control: {headers.get('cache-control')}"
          f"  etag: {headers.get('etag')}")
    for probe in (".lead-thesis", ".lead-answer", "lead-sub"):
        print(f"    live css contains {probe!r}: {probe.encode() in live}")

# the header policy that caused the stale-stylesheet report
try:
    _, headers, _ = get("https://worldmammals.com/c.css")
    cc = (headers.get("cache-control") or "")
    print("\nSTALE-CSS GUARD: " + ("ok - revalidates" if "must-revalidate" in cc or "max-age=0" in cc
                                   else f"WEAK - {cc!r} lets the browser keep it"))
except Exception as e:                         # noqa: BLE001
    print(f"\nSTALE-CSS GUARD: could not read header ({e})")
