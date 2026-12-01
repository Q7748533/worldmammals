import json, os, re, sys
sys.stdout.reconfigure(encoding="utf-8")

# ---- move card URLs onto the R2 host ----
p = r"D:\雷达\mammal\proto\species.html"
s = open(p, encoding="utf-8").read()
before = s.count("https://worldmammals.com/cards/")
s = s.replace("https://worldmammals.com/cards/", "https://img.worldmammals.com/cards/")
open(p, "w", encoding="utf-8").write(s)
print("card URLs moved to R2:", before)

m = re.search(r'<script type="application/ld\+json">(.*?)</script>', s, re.S)
d = json.loads(m.group(1))
print("JSON-LD ok · WebPage.primaryImageOfPage.url =",
      d["@graph"][0]["primaryImageOfPage"]["url"])

# ---- keep credentials inside the workspace, out of git ----
creds = {
    "bucket": "worldmammals-img",
    "endpoint": "https://1951a9a781ae5acf500f9ddc0fbcafb7.r2.cloudflarestorage.com",
    "public_base": "https://img.worldmammals.com",
    "access_key_id": "3a06680ee668a1442c652f0968975b7d",
    "secret_access_key": "e849488924d8eeea6071ed1b681d65dfbfaca82352e871abee289dd02ca8f418",
    "account_id": "1951a9a781ae5acf500f9ddc0fbcafb7",
}
cp = r"D:\雷达\mammal\_tools\cf_r2.json"
json.dump(creds, open(cp, "w", encoding="utf-8"), indent=2)
print("credentials stored:", cp)

gi = r"D:\雷达\mammal\.gitignore"
lines = ["_tools/cf_r2.json", "_tools/cf_token.json", "_tools/.npmcache/", "_tools/w/",
         "_tools/*.log", "__pycache__/"]
if not os.path.exists(gi):
    open(gi, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("created .gitignore")
else:
    cur = open(gi, encoding="utf-8").read()
    add = [l for l in lines if l not in cur]
    if add:
        open(gi, "a", encoding="utf-8").write("\n".join(add) + "\n")
    print("gitignore updated,", len(add), "entries added")
