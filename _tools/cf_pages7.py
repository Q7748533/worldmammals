import json, sys, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
PROJECT = "worldmammals"
DEP = "ac462c1b-f149-4bf2-bdd4-9bf2a767d454"


def api(path):
    r = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, headers={
        "Authorization": "Bearer " + TOKEN, "User-Agent": UA, "Accept": "application/json"})
    try:
        return json.loads(OP.open(r, timeout=60).read().decode())
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode())


d = api("/accounts/%s/pages/projects/%s/deployments/%s" % (AID, PROJECT, DEP))
r = d.get("result") or {}
print("success:", d.get("success"))
for k in ("id", "url", "environment", "created_on", "modified_on", "is_skipped",
          "file_count", "aliases", "latest_stage", "deployment_trigger", "stages"):
    if k in r:
        v = r[k]
        if k == "stages":
            print("  stages:", json.dumps(v)[:400])
        else:
            print("  %-20s %s" % (k, json.dumps(v)[:200]))
