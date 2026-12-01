# -*- coding: utf-8 -*-
"""deploy_watch.py — trigger a Pages build on the Git project, wait, then verify live.

The live project is worldmammals-git (Git-connected, root dist, empty build
command). Direct-upload on this project produced empty deployments, so this
only ever asks Pages to rebuild from main.
"""
import json, re, time, sys, urllib.error, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
OP_DIRECT = urllib.request.build_opener(urllib.request.ProxyHandler({}))
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
PROJECT = "worldmammals-git"
BASE = "https://api.cloudflare.com/client/v4/accounts/%s/pages/projects/%s" % (AID, PROJECT)


def api(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(BASE + path, data=data, method=method, headers={
        "Authorization": "Bearer " + TOKEN, "Content-Type": "application/json",
        "User-Agent": UA, "Accept": "application/json"})
    try:
        return json.loads(OP.open(req, timeout=120).read().decode())
    except urllib.error.HTTPError as e:
        return json.loads(e.read().decode())


if len(sys.argv) > 1 and sys.argv[1] == "verify":
    pass
else:
    r = api("POST", "/deployments", {"branch": "main"})
    if not r.get("success"):
        print("trigger FAILED:", json.dumps(r.get("errors"))[:400])
        sys.exit(1)
    dep = r["result"]
    print("triggered:", dep.get("id"), "|", dep.get("url"))
    for i in range(60):
        time.sleep(10)
        d = api("GET", "/deployments/%s" % dep["id"])
        stage = (d.get("result") or {}).get("latest_stage") or {}
        name, status = stage.get("name"), stage.get("status")
        print("  %-12s %s" % (name, status), flush=True)
        if status in ("success", "failure"):
            break
    if status != "success":
        print("build did not succeed")
        sys.exit(1)

# ---------------------------------------------------------------- verify live --
CHECKS = [
    ("https://worldmammals.com/", 200, "<title>World Mammals"),
    ("https://worldmammals.com/method.html", 200, "How these pages are made"),
    ("https://worldmammals.com/llms.txt", 200, "6,904"),
    ("https://worldmammals.com/species/panthera-tigris.html", 200, "Panthera tigris"),
    ("https://worldmammals.com/robots.txt", 200, "GPTBot"),
    ("https://worldmammals.com/sitemap.xml", 200, "<lastmod>"),
    ("https://worldmammals.com/this-does-not-exist", 404, "Not in the collection"),
    ("https://worldmammals.com/c.css", 200, "lead-sub"),
]

print("\n%-56s %-5s %-5s %s" % ("URL", "want", "got", "match"))
ok = True
for url, want, needle in CHECKS:
    try:
        req = urllib.request.Request(url, headers={"User-Agent": UA})
        with urllib.request.urlopen(req, timeout=45) as r:
            code, body = r.status, r.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        code, body = e.code, e.read().decode("utf-8", "replace")
    except Exception as e:
        code, body = None, str(e)
    hit = code == want and needle in body
    ok = ok and hit
    print("%-56s %-5s %-5s %s" % (url.replace("https://worldmammals.com", ""), want, code,
                                  "ok" if hit else "MISMATCH " + needle))
print("\nRESULT:", "all live checks pass" if ok else "CHECK FAILED")
sys.exit(0 if ok else 1)
