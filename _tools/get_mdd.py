import os, urllib.request, zipfile, io
OUT = r"D:\雷达\mammal"
os.makedirs(OUT, exist_ok=True)
URL = "https://github.com/mammaldiversity/mammaldiversity.github.io/raw/refs/heads/master/assets/data/MDD.zip"
PROXIES = ["http://127.0.0.1:10808", None]
dest = os.path.join(OUT, "MDD.zip")
if not (os.path.exists(dest) and os.path.getsize(dest) > 100000):
    for p in PROXIES:
        try:
            op = urllib.request.build_opener(urllib.request.ProxyHandler({"http": p, "https": p} if p else {}))
            data = op.open(URL, timeout=300).read()
            open(dest, "wb").write(data)
            print("downloaded", len(data), "via", p)
            break
        except Exception as e:
            print("fail", p, type(e).__name__, str(e)[:120])
else:
    print("exists", os.path.getsize(dest))
z = zipfile.ZipFile(dest)
for n in z.namelist():
    print(n, z.getinfo(n).file_size)
