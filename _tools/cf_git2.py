import json, sys, time, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
P = "worldmammals-git"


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


last = None
for i in range(20):
    d = api("GET", "/accounts/%s/pages/projects/%s/deployments?per_page=1" % (AID, P))
    deps = d.get("result") or []
    if not deps:
        print("poll %d: no deployment yet" % i)
        time.sleep(9)
        continue
    dep = deps[0]
    st = (dep.get("latest_stage") or {})
    key = (st.get("name"), st.get("status"))
    if key != last:
        print("poll %d: stage=%-12s status=%-8s url=%s" % (i, st.get("name"), st.get("status"), dep.get("url")))
        last = key
    if st.get("status") in ("success", "failure"):
        break
    time.sleep(9)

dep = (api("GET", "/accounts/%s/pages/projects/%s/deployments?per_page=1" % (AID, P)).get("result") or [{}])[0]
print()
print("final stage:", json.dumps(dep.get("latest_stage")))
print("url:", dep.get("url"))
print("commit:", (dep.get("deployment_trigger") or {}).get("metadata", {}).get("commit_message"))
