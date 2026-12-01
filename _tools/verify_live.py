import json, sys, time, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
P = "worldmammals-git"
DOMAIN = "worldmammals.com"


def api(path):
    r = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, headers={
        "Authorization": "Bearer " + TOKEN, "User-Agent": UA, "Accept": "application/json"})
    try:
        return json.loads(OP.open(r, timeout=60).read().decode())
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode())


def fetch(url):
    try:
        r = OP.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=45)
        return r.status, r.read(), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, e.read(), dict(e.headers)
    except Exception as e:
        return None, b"", {"err": "%s %s" % (type(e).__name__, str(e)[:90])}


for i in range(20):
    d = api("/accounts/%s/pages/projects/%s/domains/%s" % (AID, P, DOMAIN))
    r = d.get("result") or {}
    vd = r.get("verification_data") or {}
    print("poll %2d: status=%-12s verify=%-8s cert=%-12s %s"
          % (i, r.get("status"), vd.get("status"),
             (r.get("validation_data") or {}).get("status"), vd.get("error_message") or ""))
    if r.get("status") == "active":
        break
    time.sleep(8)

print()
for u in ["https://worldmammals.com/",
          "https://worldmammals.com/species/panthera-tigris.html",
          "https://worldmammals.com/c.css"]:
    st, body, hd = fetch(u)
    print("%-52s %-4s %8d bytes  robots=%s ct=%s"
          % (u.replace("https://worldmammals.com", ""), st, len(body),
             hd.get("x-robots-tag", "-"), (hd.get("content-type") or hd.get("err") or "")[:28]))
