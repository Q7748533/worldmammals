import json, sys, time, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")

PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
PROJECT = "worldmammals"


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
        body = r.read()
        return r.status, len(body), dict(r.headers)
    except urllib.error.HTTPError as e:
        return e.code, len(e.read()), dict(e.headers)
    except Exception as e:
        return None, 0, {"err": "%s %s" % (type(e).__name__, str(e)[:100])}


for i in range(15):
    d = api("/accounts/%s/pages/projects/%s/domains/worldmammals.com" % (AID, PROJECT))
    r = d.get("result") or {}
    print("poll %d: status=%s cert=%s verify=%s"
          % (i, r.get("status"),
             (r.get("validation_data") or {}).get("status"),
             (r.get("verification_data") or {}).get("status")))
    if r.get("status") == "active":
        break
    time.sleep(8)

print()
for u in ["https://worldmammals.com/",
          "https://worldmammals.com/species/panthera-tigris.html",
          "https://worldmammals.pages.dev/"]:
    st, size, hd = fetch(u)
    print("%-52s %-5s %7s bytes  %s" % (u, st, size, (hd.get("content-type") or hd.get("err") or "")[:40]))
