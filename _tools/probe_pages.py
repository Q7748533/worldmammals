# -*- coding: utf-8 -*-
"""Probe how Pages resolves .html URLs: status codes and redirect targets."""
import sys, urllib.error, urllib.request

sys.stdout.reconfigure(encoding="utf-8")
UA = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/141.0.0.0 Safari/537.36"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise urllib.error.HTTPError(req.full_url, code, msg, headers, fp)


plain = urllib.request.build_opener()
nored = urllib.request.build_opener(NoRedirect())

for path in ["/method.html", "/method", "/llms.txt", "/species/panthera-tigris.html",
             "/species/panthera-tigris", "/index.html", "/"]:
    url = "https://worldmammals.com" + path
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    try:
        r = nored.open(req, timeout=30)
        code, loc, size = r.status, "", len(r.read())
    except urllib.error.HTTPError as e:
        code, loc, size = e.code, e.headers.get("Location", ""), 0
    extra = ""
    if 300 <= code < 400:
        extra = " -> " + loc
    print("%-34s %s%s" % (path, code, extra))
