import json, mimetypes, os, sys, urllib.error, urllib.request, uuid
sys.stdout.reconfigure(encoding="utf-8")

PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
PROJECT = "worldmammals"
DIST = r"D:\雷达\mammal\dist"


def api(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    r = urllib.request.Request("https://api.cloudflare.com/client/v4" + path, data=data,
                               method=method, headers={
                                   "Authorization": "Bearer " + TOKEN,
                                   "Content-Type": "application/json",
                                   "User-Agent": UA, "Accept": "application/json"})
    try:
        return json.loads(OP.open(r, timeout=120).read().decode())
    except urllib.error.HTTPError as e:
        try:
            return json.loads(e.read().decode())
        except Exception:
            return {"success": False, "errors": [{"message": "http %s" % e.code}]}


def show(label, res, limit=500, dump=True):
    print("%-34s %s" % (label, "OK" if res.get("success") else "FAIL"))
    if not res.get("success"):
        print("    ", json.dumps(res.get("errors"))[:limit])
    elif dump:
        r = res.get("result")
        if isinstance(r, dict):
            keep = {k: r.get(k) for k in ("name", "subdomain", "domains", "url",
                                          "id", "latest_stage", "deployment_trigger") if k in r}
            print("    ", json.dumps(keep)[:limit])
        else:
            print("    ", json.dumps(r)[:limit])
    return res


# 1. project (direct upload, no git source)
res = api("POST", "/accounts/%s/pages/projects" % AID, {"name": PROJECT, "production_branch": "main"})
if not res.get("success") and "already exists" not in json.dumps(res.get("errors")):
    show("create project", res)
else:
    show("create project", res if res.get("success") else {"success": True, "result": {"note": "exists"}})

proj = api("GET", "/accounts/%s/pages/projects/%s" % (AID, PROJECT))
show("get project", proj)

# 2. multipart deployment
files = []
for root, dirs, names in os.walk(DIST):
    for n in names:
        fp = os.path.join(root, n)
        rel = os.path.relpath(fp, DIST).replace("\\", "/")
        files.append((rel, fp))
files.sort()
print("uploading %d files" % len(files))

boundary = "----pages" + uuid.uuid4().hex
body = bytearray()


def field(name, value):
    body.extend(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                 % (boundary, name, value)).encode())


field("branch", "main")
for rel, fp in files:
    ctype = mimetypes.guess_type(rel)[0] or "application/octet-stream"
    body.extend(("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
                 "Content-Type: %s\r\n\r\n" % (boundary, rel, ctype)).encode())
    body.extend(open(fp, "rb").read())
    body.extend(b"\r\n")
body.extend(("--%s--\r\n" % boundary).encode())

req = urllib.request.Request(
    "https://api.cloudflare.com/client/v4/accounts/%s/pages/projects/%s/deployments" % (AID, PROJECT),
    data=bytes(body), method="POST", headers={
        "Authorization": "Bearer " + TOKEN,
        "Content-Type": "multipart/form-data; boundary=" + boundary,
        "User-Agent": UA, "Accept": "application/json"})
try:
    dep = json.loads(OP.open(req, timeout=600).read().decode())
except urllib.error.HTTPError as e:
    dep = json.loads(e.read().decode())
show("create deployment", dep, limit=600)

if dep.get("success"):
    r = dep["result"]
    print("    deployment url:", r.get("url"))
    print("    id:", r.get("id"))
