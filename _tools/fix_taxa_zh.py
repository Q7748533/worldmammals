import json, sys, io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

PATH = r"D:\雷达\mammal\data\taxa-zh.json"
m = json.load(open(PATH, encoding="utf-8"))

FIX = {
    "Balaenopteridae": "须鲸科",
    "Balaenidae": "露脊鲸科",
    "Diprotodontia": "双门齿目",
    "Eupleridae": "食蚁狸科",
    "Iniidae": "亚河豚科",
    "Kogiidae": "小抹香鲸科",
    "Lipotidae": "白鱀豚科",
    "Notoryctidae": "袋鼹科",
    "Paucituberculata": "鼩负鼠目",
    "Otariidae": "海狮科",
    "Platanistidae": "恒河豚科",
    "Tarsiidae": "眼镜猴科",
    "Talpidae": "鼹科",
    "Spalacidae": "鼹形鼠科",
    "Afrosoricida": "非洲猬目",
    "Proboscidea": "长鼻目",
    "Cingulata": "有甲目",
    "Eulipotyphla": "真盲缺目",
}
m.update(FIX)

data = json.load(open(r"D:\雷达\mammal\data\species.json", encoding="utf-8"))
names = sorted({s["order"] for s in data}) + sorted({s["family"] for s in data})
missing = [n for n in names if n not in m]
print("missing:", missing)

json.dump(m, open(PATH, "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print("entries", len(m))
