import json, os, sys, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")

DIST = r"D:\雷达\mammal\dist"
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
P = "worldmammals-git"

# www -> apex, so there is only one canonical host in the index
redirects = ("# www is a redirect only; the canonical host is the apex\n"
             "https://www.worldmammals.com/*  https://worldmammals.com/:splat  301\n")
open(os.path.join(DIST, "_redirects"), "w", encoding="utf-8").write(redirects)
print("wrote _redirects")


def api(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    r = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, data=data,
                               method=method, headers={
                                   "Authorization": "Bearer " + TOKEN,
                                   "Content-Type": "application/json",
                                   "User-Agent": UA, "Accept": "application/json"})
    try:
        return json.loads(OP.open(r, timeout=90).read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"message": "http %s" % e.code}]}


r = api("POST", "/accounts/%s/pages/projects/%s/domains" % (AID, P),
        {"name": "www.worldmammals.com"})
print("add www domain:", "OK" if r.get("success") else "FAIL")
print("   ", json.dumps(r.get("result") or r.get("errors"))[:260])
