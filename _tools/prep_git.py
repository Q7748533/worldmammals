import json, os, re, sys
sys.stdout.reconfigure(encoding="utf-8")

ROOT = r"D:\雷达\mammal"

# 1. no credentials in tracked code
p = os.path.join(ROOT, "_tools", "upload_r2.py")
s = open(p, encoding="utf-8").read()
if "ACCESS_KEY = \"3a06" in s:
    s = s.replace('ACCESS_KEY = "3a06680ee668a1442c652f0968975b7d"', 'ACCESS_KEY = CREDS["access_key_id"]')
    s = s.replace('SECRET_KEY = "e849488924d8eeea6071ed1b681d65dfbfaca82352e871abee289dd02ca8f418"',
                  'SECRET_KEY = CREDS["secret_access_key"]')
    s = s.replace('HOST = "1951a9a781ae5acf500f9ddc0fbcafb7.r2.cloudflarestorage.com"',
                  'HOST = CREDS["endpoint"].split("//")[1]')
    s = s.replace('BUCKET = "worldmammals-img"', 'BUCKET = CREDS["bucket"]')
    s = s.replace('ROOT = r"D:\\雷达\\mammal\\proto"',
                  'CREDS = json.load(open(os.path.join(os.path.dirname(__file__), "cf_r2.json"), encoding="utf-8"))\nROOT = r"D:\\雷达\\mammal\\proto"')
    open(p, "w", encoding="utf-8").write(s)
    print("upload_r2.py: credentials externalised")

# 2. drop empty scratch files left behind by earlier sessions
removed = 0
for name in os.listdir(ROOT):
    fp = os.path.join(ROOT, name)
    if os.path.isfile(fp) and os.path.getsize(fp) == 0 and re.match(r"^_?[a-z0-9]+\.(py|css)$", name):
        os.remove(fp)
        removed += 1
print("removed empty scratch files:", removed)

# 3. ignore list
gi = os.path.join(ROOT, ".gitignore")
open(gi, "w", encoding="utf-8").write("""# generated site from the old build (79 MB, superseded by dist/)
/species/
/countries/
/realms/
/orders/
/index.html
/app.css
/app.js

# raw dumps
/MDD.zip

# credentials
_tools/cf_r2.json
_tools/cf_token.json

# caches
_tools/.npmcache/
_tools/w/
__pycache__/
_tools/__pycache__/
_tools/*_raw.json
_tools/zh_variant_cache.json
_tools/中国兽类名录2021.pdf

# scratch
/_t*.py
/_p*.py
""")
print("gitignore rewritten")
