import json, sys, time, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")

PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
PROJECT = "worldmammals"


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


def fetch(url, headers=None):
    h = {"User-Agent": UA}
    if headers:
        h.update(headers)
    try:
        r = OP.open(urllib.request.Request(url, headers=h), timeout=45)
        return r.status, r.read()[:160], dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read()[:160], dict(e.headers)
    except Exception as e:
        return None, str(e)[:140], {}


# wait for the deployment to go live
for i in range(12):
    d = api("GET", "/accounts/%s/pages/projects/%s/deployments?per_page=1" % (AID, PROJECT))
    dep = (d.get("result") or [{}])[0]
    stage = (dep.get("latest_stage") or {}).get("status")
    print("poll %d: stage=%s url=%s" % (i, stage, dep.get("url")))
    if stage in ("success", "failure"):
        break
    time.sleep(6)

print()
for u in ["https://worldmammals.pages.dev/",
          "https://worldmammals.pages.dev/species/panthera-tigris.html",
          "https://worldmammals.pages.dev/c.css"]:
    st, body, hd = fetch(u)
    print("%-56s %s  %s" % (u.replace("https://worldmammals.pages.dev", ""), st,
                            (hd.get("content-type") or "")[:40]))

print()
res = api("POST", "/accounts/%s/pages/projects/%s/domains" % (AID, PROJECT),
          {"name": "worldmammals.com"})
print("add domain:", "OK" if res.get("success") else "FAIL")
print("   ", json.dumps(res.get("result") or res.get("errors"))[:400])
