import json, sys, time, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
P = "worldmammals-git"


def api(path):
    r = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, headers={
        "Authorization": "Bearer " + TOKEN, "User-Agent": UA, "Accept": "application/json"})
    try:
        return json.loads(OP.open(r, timeout=60).read().decode())
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode())


def get(url, redirect=True):
    op = OP
    if not redirect:
        class NoRedir(urllib.request.HTTPRedirectHandler):
            def redirect_request(self, *a, **k):
                return None
        op = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY), NoRedir)
    try:
        r = op.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=45)
        return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)
    except Exception as e:
        return None, b"", {"err": "%s %s" % (type(e).__name__, str(e)[:90])}


for i in range(20):
    d = api("/accounts/%s/pages/projects/%s/deployments?per_page=1" % (AID, P))
    dep = (d.get("result") or [{}])[0]
    st = (dep.get("latest_stage") or {}).get("status")
    msg = ((dep.get("deployment_trigger") or {}).get("metadata") or {}).get("commit_message", "")
    print("poll %2d: %-8s %s" % (i, st, msg[:52]))
    if st == "success" and "404" in msg:
        break
    time.sleep(8)

print()
checks = [
    ("/sitemap.xml", True),
    ("/robots.txt", True),
    ("/no-such-page-here", False),
    ("/", True),
    ("/species/panthera-tigris.html", True),
]
for path, follow in checks:
    st, body, hd = get("https://worldmammals.com" + path, follow)
    head = body[:60].decode("utf-8", "replace").replace("\n", " ")
    print("%-32s %-4s %7d  %s" % (path, st, len(body), head))

print()
st, body, hd = get("https://www.worldmammals.com/", redirect=False)
print("www -> status %s  location=%s" % (st, hd.get("location")))
