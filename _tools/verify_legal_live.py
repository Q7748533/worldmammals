"""Verify the four legal pages on the wire: status, canonical, and the footer row."""
import ssl
import urllib.request

UA = {"User-Agent": "Mozilla/5.0 (worldmammals-verify)"}
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

PAGES = ["/privacy", "/licences", "/terms", "/contact"]

for path in PAGES + ["/privacy.html"]:
    url = "https://worldmammals.com" + path
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30, context=CTX) as r:
            body = r.read().decode("utf-8", "replace")
            canon = ""
            i = body.find('rel="canonical"')
            if i > 0:
                canon = body[i:i + 120].split('href="')[1].split('"')[0]
            print(f"{path:16} {r.status}  {len(body):6} B  canonical {canon}")
            if r.status == 200 and path in PAGES:
                for probe in ('class="colophon-links"', "hello&#64;worldmammals.com",
                              "mailto:hello&#64;worldmammals.com", 'name="robots"',
                              "cdn-cgi/l/email-protection"):
                    print(f"    {probe:34} {probe in body}")
    except urllib.error.HTTPError as e:
        print(f"{path:16} HTTP {e.code} {e.headers.get('location', '')}")
    except Exception as e:                     # noqa: BLE001
        print(f"{path:16} {type(e).__name__} {e}")
