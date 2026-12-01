import json, os, sys, urllib.error, urllib.request
sys.stdout.reconfigure(encoding="utf-8")

PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
TOKEN = json.load(open(os.path.join(os.path.dirname(__file__), "cf_api_token.json"), encoding="utf-8"))["api_token"]
STORE = r"D:\雷达\mammal\_tools\cf_api_token.json"
json.dump({"api_token": TOKEN}, open(STORE, "w", encoding="utf-8"))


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
    except Exception as e:
        return {"success": False, "errors": [{"message": "%s %s" % (type(e).__name__, e)}]}


def show(label, res, limit=400, dump=False):
    ok = res.get("success")
    print("%-40s %s" % (label, "OK" if ok else "FAIL"))
    if not ok:
        print("    ", json.dumps(res.get("errors"))[:limit])
    elif dump:
        print("    ", json.dumps(res.get("result"))[:limit])
    return res


show("verify token", api("GET", "/user/tokens/verify"), dump=True)
acc = show("GET /accounts", api("GET", "/accounts"))
if acc.get("success"):
    for a in acc["result"]:
        print("     ", a["name"], a["id"])
show("GET /zones", api("GET", "/zones?per_page=50"))
show("GET /pages/projects", api("GET", "/accounts/1951a9a781ae5acf500f9ddc0fbcafb7/pages/projects"), dump=True)
