import json, sys, time, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
ZID = "4c2ef662a101898de1ad1adc8473b245"
NEW = "worldmammals-git"
OLD = "worldmammals"
DOMAIN = "worldmammals.com"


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


def show(label, res, limit=300, dump=False):
    print("%-38s %s" % (label, "OK" if res.get("success") else "FAIL"))
    if not res.get("success"):
        print("   ", json.dumps(res.get("errors"))[:limit])
    elif dump:
        print("   ", json.dumps(res.get("result"))[:limit])
    return res


# 1. free the domain from the broken project
show("remove domain from old project",
     api("DELETE", "/accounts/%s/pages/projects/%s/domains/%s" % (AID, OLD, DOMAIN)))

# 2. delete the broken project entirely
show("delete old project", api("DELETE", "/accounts/%s/pages/projects/%s" % (AID, OLD)))

# 3. bind the domain to the Git project
r = show("bind domain to git project",
         api("POST", "/accounts/%s/pages/projects/%s/domains" % (AID, NEW), {"name": DOMAIN}), dump=True)

# 4. try to create the DNS record ourselves (may be forbidden)
rec = api("POST", "/zones/%s/dns_records" % ZID, {
    "type": "CNAME", "name": DOMAIN, "content": NEW + ".pages.dev",
    "proxied": True, "ttl": 1, "comment": "Cloudflare Pages"})
show("create CNAME @ -> pages.dev", rec, dump=True)

# 5. domain status
for i in range(10):
    d = api("GET", "/accounts/%s/pages/projects/%s/domains/%s" % (AID, NEW, DOMAIN))
    res = d.get("result") or {}
    vd = res.get("verification_data") or {}
    print("poll %d: status=%-12s verify=%-8s cert=%-12s %s"
          % (i, res.get("status"), vd.get("status"),
             (res.get("validation_data") or {}).get("status"), vd.get("error_message") or ""))
    if res.get("status") == "active":
        break
    time.sleep(8)
