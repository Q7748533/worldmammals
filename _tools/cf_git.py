import json, sys, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) Chrome/141.0.0.0 Safari/537.36"
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"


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


payload = {
    "name": "worldmammals-git",
    "production_branch": "main",
    "source": {
        "type": "github",
        "config": {"owner": "Q7748533", "repo_name": "worldmammals",
                   "production_branch": "main"},
    },
    "build_config": {"build_command": "", "destination_dir": "dist", "root_dir": ""},
}
r = api("POST", "/accounts/%s/pages/projects" % AID, payload)
print("create (github source):", "OK" if r.get("success") else "FAIL")
print(json.dumps(r.get("errors") or r.get("result"))[:800])
