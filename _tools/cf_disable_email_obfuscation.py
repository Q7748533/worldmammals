"""Turn off Cloudflare's email address obfuscation.

The zone rewrites every visible address into '[email protected]' and swaps the
mailto href for /cdn-cgi/l/email-protection#..., so the contact page no longer
shows an address and adds a script the privacy page says does not exist. This is
a reference site; the address is meant to be read and copied.
"""
import io
import json
import ssl
import urllib.error
import urllib.request

TOKEN = json.load(io.open(r"D:\雷达\mammal\_tools\cf_api_token.json",
                          encoding="utf-8"))["api_token"]
ZONE = "4c2ef662a101898de1ad1adc8473b245"
CTX = ssl.create_default_context()

API = "https://api.cloudflare.com/client/v4"


def call(method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(API + path, data=data, method=method, headers={
        "Authorization": "Bearer " + TOKEN,
        "Content-Type": "application/json",
        "User-Agent": "worldmammals-build/1.0"})
    try:
        return json.loads(urllib.request.urlopen(req, timeout=30, context=CTX).read())
    except urllib.error.HTTPError as e:
        return {"__http": e.code, "body": e.read().decode()[:400]}


print("before:", call("GET", f"/zones/{ZONE}/settings/email_obfuscation").get("result"))
r = call("PATCH", f"/zones/{ZONE}/settings/email_obfuscation", {"value": "off"})
print("patch :", r.get("result") or r)
print("after :", call("GET", f"/zones/{ZONE}/settings/email_obfuscation").get("result"))
