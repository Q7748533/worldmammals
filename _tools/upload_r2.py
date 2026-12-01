import datetime, hashlib, hmac, json, os, sys, urllib.error, urllib.parse, urllib.request
sys.stdout.reconfigure(encoding="utf-8")

PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
OP = urllib.request.build_opener(urllib.request.ProxyHandler(PROXY))

CREDS = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cf_r2.json"), encoding="utf-8"))

ACCESS_KEY = CREDS["access_key_id"]
SECRET_KEY = CREDS["secret_access_key"]
HOST = CREDS["endpoint"].split("//")[1]
BUCKET = CREDS["bucket"]
REGION = "auto"
SERVICE = "s3"

ROOT = r"D:\雷达\mammal\proto"
UPLOADS = [
    ("cards/panthera-tigris-1200x628.jpg", os.path.join(ROOT, "cards", "panthera-tigris-1200x628.jpg")),
    ("cards/panthera-tigris-1000x1500.jpg", os.path.join(ROOT, "cards", "panthera-tigris-1000x1500.jpg")),
    ("cards/world-mammals-1200x628.jpg", os.path.join(ROOT, "cards", "world-mammals-1200x628.jpg")),
    ("cards/world-mammals-1000x1500.jpg", os.path.join(ROOT, "cards", "world-mammals-1000x1500.jpg")),
    ("photos/tiger-1100.jpg", os.path.join(ROOT, "img", "tiger-1100.jpg")),
    ("photos/tiger-1920.jpg", os.path.join(ROOT, "img", "tiger-1920.jpg")),
]


def sign(key, msg):
    return hmac.new(key, msg.encode("utf-8"), hashlib.sha256).digest()


def put(key, path):
    body = open(path, "rb").read()
    payload_hash = hashlib.sha256(body).hexdigest()
    now = datetime.datetime.now(datetime.timezone.utc)
    amz_date = now.strftime("%Y%m%dT%H%M%SZ")
    datestamp = now.strftime("%Y%m%d")

    ctype = "image/jpeg"
    canon_uri = "/" + BUCKET + "/" + urllib.parse.quote(key, safe="/")
    signed = "host;x-amz-content-sha256;x-amz-date"
    canon_headers = ("host:%s\nx-amz-content-sha256:%s\nx-amz-date:%s\n"
                     % (HOST, payload_hash, amz_date))
    canon_request = "\n".join(["PUT", canon_uri, "", canon_headers, signed, payload_hash])
    scope = "%s/%s/%s/aws4_request" % (datestamp, REGION, SERVICE)
    to_sign = "\n".join(["AWS4-HMAC-SHA256", amz_date, scope,
                         hashlib.sha256(canon_request.encode()).hexdigest()])

    k = ("AWS4" + SECRET_KEY).encode()
    for part in (datestamp, REGION, SERVICE, "aws4_request"):
        k = sign(k, part)
    signature = hmac.new(k, to_sign.encode(), hashlib.sha256).hexdigest()

    auth = ("AWS4-HMAC-SHA256 Credential=%s/%s, SignedHeaders=%s, Signature=%s"
            % (ACCESS_KEY, scope, signed, signature))

    url = "https://%s/%s/%s" % (HOST, BUCKET, urllib.parse.quote(key, safe="/"))
    req = urllib.request.Request(url, data=body, method="PUT", headers={
        "Host": HOST,
        "x-amz-date": amz_date,
        "x-amz-content-sha256": payload_hash,
        "Authorization": auth,
        "Content-Type": ctype,
        "Cache-Control": "public, max-age=604800",
        "User-Agent": "worldmammals-build/1.0",
    })
    try:
        r = OP.open(req, timeout=180)
        return r.status, r.headers.get("ETag", "")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", "replace")[:300]
    except Exception as e:
        return None, "%s %s" % (type(e).__name__, str(e)[:200])


print("uploading to %s/%s" % (HOST, BUCKET))
for key, path in UPLOADS:
    status, info = put(key, path)
    size = os.path.getsize(path) / 1024
    print("  %-46s %-6s %8.0f KB  %s" % (key, status, size, info[:80]))
