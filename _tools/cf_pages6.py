import json, sys, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")

PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
ZID = "4c2ef662a101898de1ad1adc8473b245"
PROJECT = "worldmammals"


def api(path, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    r = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, data=data,
                               method=method, headers={
                                   "Authorization": "Bearer " + TOKEN,
                                   "Content-Type": "application/json",
                                   "User-Agent": UA, "Accept": "application/json"})
    try:
        return json.loads(OP.open(r, timeout=60).read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"message": "http %s" % e.code}]}


d = api("/accounts/%s/pages/projects/%s/deployments?per_page=3" % (AID, PROJECT))
print("deployments:", "OK" if d.get("success") else json.dumps(d.get("errors"))[:200])
for dep in (d.get("result") or []):
    st = dep.get("latest_stage") or {}
    print("  %-46s env=%-10s stage=%-8s files=%s"
          % (dep.get("url"), dep.get("environment"), st.get("status"), dep.get("file_count")))

p = api("/accounts/%s/pages/projects/%s" % (AID, PROJECT))
r = p.get("result") or {}
print("project: production_branch=%s domains=%s" % (r.get("production_branch"), r.get("domains")))

dn = api("/accounts/%s/pages/projects/%s/domains" % (AID, PROJECT))
print("domains:", json.dumps(dn.get("result"))[:400])

rec = api("/zones/%s/dns_records?per_page=100" % ZID)
print("dns:", "OK" if rec.get("success") else json.dumps(rec.get("errors"))[:200])
for x in (rec.get("result") or []):
    print("   %-6s %-30s proxied=%-5s -> %s" % (x["type"], x["name"], x.get("proxied"), x.get("content")))
