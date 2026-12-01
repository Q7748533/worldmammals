"""Is the c.css cache policy actually ours, or an edge cache leftover?

Cloudflare caches by full URL, so a unique query string forces a miss and shows
what the current deployment declares.
"""
import ssl
import time
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (worldmammals-verify)"}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

bust = str(int(time.time()))
for url in [f"https://worldmammals.com/c.css?cb={bust}",
            "https://worldmammals.com/c.css",
            f"https://worldmammals.com/motion.js?cb={bust}",
            "https://worldmammals.com/motion.js"]:
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            print(f"{url}\n    {r.status}  cache-control: {r.headers.get('cache-control')}"
                  f"  cf-cache-status: {r.headers.get('cf-cache-status')}"
                  f"  age: {r.headers.get('age')}")
    except Exception as e:                     # noqa: BLE001
        print(f"{url}\n    FAILED: {e}")
