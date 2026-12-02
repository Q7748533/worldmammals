"""Ping the GitHub API the way gh_push.py does, and show the real error."""
import json
import os
import urllib.error
import urllib.request

PROXY = {"http": "http://127.0.0.1:10808", "https": "http://127.0.0.1:10808"}
TOKEN = open(os.path.join(os.environ["TEMP"], "gh_cred.txt"), "rb").read().decode().strip()
print("token prefix:", TOKEN[:4], "len", len(TOKEN))


def try_open(opener, label, url):
    r = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + TOKEN,
        "Accept": "application/vnd.github+json",
        "User-Agent": "worldmammals-build/1.0"})
    try:
        body = opener.open(r, timeout=45).read().decode()
        print(f"{label}: OK {body[:200]}")
    except urllib.error.HTTPError as e:
        print(f"{label}: HTTP {e.code} {e.read().decode()[:200]}")
    except Exception as e:                     # noqa: BLE001
        print(f"{label}: {type(e).__name__} {e}")


url = "https://api.github.com/repos/Q7748533/worldmammals/git/ref/heads/main"
try_open(urllib.request.build_opener(urllib.request.ProxyHandler(PROXY)), "via proxy", url)
try_open(urllib.request.build_opener(), "direct    ", url)
