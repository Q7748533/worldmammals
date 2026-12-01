import json, urllib.request, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
P = "http://127.0.0.1:10808"
def get(url):
    for p in [P, None]:
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": p, "https": p} if p else {}))
            return json.loads(op.open(url, timeout=90).read().decode("utf-8"))
        except Exception as e:
            print("fail", p, type(e).__name__, str(e)[:80])
    return None

iso = get("https://raw.githubusercontent.com/lukes/ISO-3166-Countries-with-Regional-Codes/master/all/all.json")
zh = get("https://raw.githubusercontent.com/umpirsky/country-list/master/data/zh_CN/country.json")
print("iso rows", len(iso) if iso else None, "zh rows", len(zh) if zh else None)

a3_to_a2 = {}
a3_to_en = {}
for r in iso or []:
    a3_to_a2[r["alpha-3"]] = r["alpha-2"]
    a3_to_en[r["alpha-3"]] = r["name"]

out = {}
missing = []
for a3, a2 in a3_to_a2.items():
    z = (zh or {}).get(a2)
    if z:
        out[a3] = [z, a3_to_en.get(a3, "")]
    else:
        missing.append(a3)
print("mapped", len(out), "missing zh", len(missing))
json.dump(out, open("data/countries.json", "w", encoding="utf-8"), ensure_ascii=False, indent=0)
for k in ["IDN","CHN","BRA","COD","USA","TWN","PRK","CIV","GNQ"]:
    print(k, out.get(k))
