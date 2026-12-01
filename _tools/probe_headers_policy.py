"""Read the response headers of the live site and say which _headers rules landed."""
import ssl
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (worldmammals-verify)"}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

for url in ["https://worldmammals.com/",
            "https://worldmammals.com/c.css",
            "https://worldmammals.com/motion.js",
            "https://worldmammals.com/llms.txt",
            "https://worldmammals.com/font/fraunces.woff2"]:
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            h = r.headers
            print(f"{url}  {r.status}")
            for k in ("cache-control", "x-content-type-options", "referrer-policy",
                      "content-type", "etag"):
                print(f"    {k}: {h.get(k)}")
    except Exception as e:                     # noqa: BLE001
        print(f"{url}  FAILED: {e}")
