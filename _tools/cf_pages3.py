import hashlib, json, mimetypes, os, sys, urllib.error, urllib.request, uuid
sys.stdout.reconfigure(encoding="utf-8")

PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36")
TOKEN = json.load(open(r"D:\雷达\mammal\_tools\cf_api_token.json", encoding="utf-8"))["api_token"]
AID = "1951a9a781ae5acf500f9ddc0fbcafb7"
PROJECT = "worldmammals"
DIST = r"D:\雷达\mammal\dist"

LEAD = sys.argv[1] if len(sys.argv) > 1 else "slash"

files = []
for root, dirs, names in os.walk(DIST):
    for n in names:
        fp = os.path.join(root, n)
        rel = os.path.relpath(fp, DIST).replace("\\", "/")
        files.append((rel, fp))
files.sort()

manifest = {}
for rel, fp in files:
    key = "/" + rel if LEAD == "slash" else rel
    manifest[key] = hashlib.sha256(open(fp, "rb").read()).hexdigest()

boundary = "----pages" + uuid.uuid4().hex
body = bytearray()


def field(name, value):
    body.extend(("--%s\r\nContent-Disposition: form-data; name=\"%s\"\r\n\r\n%s\r\n"
                 % (boundary, name, value)).encode())


field("branch", "main")
field("manifest", json.dumps(manifest, separators=(",", ":")))
for rel, fp in files:
    name = ("/" + rel) if LEAD == "slash" else rel
    ctype = mimetypes.guess_type(rel)[0] or "application/octet-stream"
    body.extend(("--%s\r\nContent-Disposition: form-data; name=\"file\"; filename=\"%s\"\r\n"
                 "Content-Type: %s\r\n\r\n" % (boundary, name, ctype)).encode())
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

print("mode:", LEAD, "| files:", len(files), "| bytes:", len(body))
if dep.get("success"):
    r = dep["result"]
    print("OK  url:", r.get("url"))
    print("    id:", r.get("id"), "| stage:", json.dumps(r.get("latest_stage", {}))[:160])
else:
    print("FAIL", json.dumps(dep.get("errors"))[:400])
