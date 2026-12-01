import sys, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
BASE = "https://img.worldmammals.com"

def probe(path, method="GET", origin="https://worldmammals.com"):
    h = {"User-Agent": UA, "Origin": origin}
    if method == "OPTIONS":
        h["Access-Control-Request-Method"] = "GET"
    req = urllib.request.Request(BASE + path, method=method, headers=h)
    try:
        r = OP.open(req, timeout=45)
        return r.status, r.headers, len(r.read())
    except urllib.error.HTTPError as e:
        return e.code, e.headers, len(e.read())
    except Exception as e:
        return None, {}, str(e)[:120]

for label, path, method in [
    ("GET  card 1200x628", "/cards/panthera-tigris-1200x628.jpg", "GET"),
    ("GET  card 1000x1500", "/cards/panthera-tigris-1000x1500.jpg", "GET"),
    ("GET  photo 1100", "/photos/tiger-1100.jpg", "GET"),
    ("OPTIONS preflight", "/cards/panthera-tigris-1200x628.jpg", "OPTIONS"),
]:
    st, hd, size = probe(path, method)
    print("%-22s %s  %s bytes" % (label, st, size))
    for k in ("content-type", "content-length", "cache-control",
              "access-control-allow-origin", "access-control-allow-methods",
              "cf-cache-status", "etag"):
        v = hd.get(k) if hasattr(hd, "get") else None
        if v:
            print("     %-30s %s" % (k, v))
