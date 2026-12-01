import sys, json, csv, collections
sys.stdout.reconfigure(encoding="utf-8")

PAN = r"D:\雷达\mammal\_tools\Pantheria.txt"
SPEC = r"D:\雷达\mammal\data\species.json"

FIELDS = {
    "5-1_AdultBodyMass_g": "体重",
    "13-1_AdultHeadBodyLen_mm": "头体长",
    "17-1_MaxLongevity_m": "最长寿命",
    "6-2_TrophicLevel": "食性大类",
    "1-1_ActivityCycle": "日活动节律",
    "12-2_Terrestriality": "地栖/树栖",
    "15-1_LitterSize": "窝仔数",
    "9-1_GestationLen_d": "妊娠天数",
    "25-1_WeaningAge_d": "断奶天数",
    "22-1_HomeRange_km2": "家域",
    "10-2_SocialGrpSize": "社群规模",
    "26-1_GR_Area_km2": "分布区面积",
}

rows = []
with open(PAN, encoding="utf-8", errors="replace") as f:
    rd = csv.DictReader(f, delimiter="\t")
    for r in rd:
        rows.append(r)
print("PanTHERIA rows:", len(rows))

pan = {}
for r in rows:
    b = (r.get("MSW05_Binomial") or "").strip()
    if b:
        pan[b.lower()] = r

sp = json.load(open(SPEC, encoding="utf-8"))
print("MDD species:", len(sp))

hit, miss = [], []
for s in sp:
    k = s["sci"].strip().lower()
    r = pan.get(k)
    (hit if r else miss).append((s, r))

print("\n== 学名直接匹配 ==")
print("matched  %5d / %d = %.1f%%" % (len(hit), len(sp), 100 * len(hit) / len(sp)))
print("missing  %5d" % len(miss))

def ok(r, col):
    v = (r.get(col) or "").strip()
    if not v or v.startswith("-999"):
        return False
    try:
        float(v)
    except Exception:
        return v.upper() in ("HERBIVORE", "OMNIVORE", "CARNIVORE", "NOCTURNAL", "DIURNAL",
                             "CREPUSCULAR", "CATHEMERAL", "ARBOREAL", "TERRESTRIAL",
                             "SCANSORIAL", "FOSSORIAL", "AQUATIC", "SEMIAQUATIC", "AERIAL")
    return True

print("\n== 匹配上的物种里，各字段有值的比例 ==")
for col, cn in FIELDS.items():
    n = sum(1 for s, r in hit if r and ok(r, col))
    print("  %-28s %-8s %5d  %5.1f%% of matched  %5.1f%% of all"
          % (col, cn, n, 100 * n / max(1, len(hit)), 100 * n / len(sp)))

# 逐字段：能同时给出 体重+食性 的
both = sum(1 for s, r in hit if r and ok(r, "5-1_AdultBodyMass_g") and ok(r, "6-2_TrophicLevel"))
print("\n体重+食性都有: %d (%.1f%% of all species)" % (both, 100 * both / len(sp)))

# 为什么漏了：按目统计
miss_order = collections.Counter(s["order"] for s, r in miss)
print("\n== 缺失最多的目 ==")
for o, c in miss_order.most_common(8):
    tot = sum(1 for s in sp if s["order"] == o)
    print("  %-20s %4d / %4d" % (o, c, tot))

# 抽样看几个缺失的名字
print("\n== 缺失样本 ==")
for s, r in miss[:8]:
    print("  %-42s %s" % (s["sci"], s["en"]))
