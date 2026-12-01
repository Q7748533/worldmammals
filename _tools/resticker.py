import sys
from collections import deque
from pathlib import Path
from PIL import Image, ImageFilter
sys.stdout.reconfigure(encoding="utf-8")

OUT = Path(r"D:\雷达\mammal\proto\img")
im = Image.open(OUT / "tiger-fg.png").convert("RGB")
w, h = im.size
px = im.load()
corners = [px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3]]
bg = tuple(sum(c[i] for c in corners) // len(corners) for i in range(3))

def close(c, tol=26):
    return all(abs(c[i] - bg[i]) <= tol for i in range(3))

visited = bytearray(w * h)
q = deque()
for x in range(w):
    for y in (0, h - 1):
        if not visited[y * w + x] and close(px[x, y]):
            visited[y * w + x] = 1; q.append((x, y))
for y in range(h):
    for x in (0, w - 1):
        if not visited[y * w + x] and close(px[x, y]):
            visited[y * w + x] = 1; q.append((x, y))
while q:
    x, y = q.popleft()
    for nx, ny in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
        if 0 <= nx < w and 0 <= ny < h:
            k = ny*w + nx
            if not visited[k] and close(px[nx, ny]):
                visited[k] = 1; q.append((nx, ny))

bgmask = Image.frombytes("L", (w, h), bytes(255 if v else 0 for v in visited)).filter(ImageFilter.GaussianBlur(2))
alpha = bgmask.point(lambda v: 255 - v)
cut = im.convert("RGBA"); cut.putalpha(alpha)

# tighter crop to the animal, then a wider white sticker border
bbox = alpha.getbbox()
pad = 26
box = (max(0, bbox[0]-pad), max(0, bbox[1]-pad), min(w, bbox[2]+pad), min(h, bbox[3]+pad))
cut = cut.crop(box)
w2, h2 = cut.size
a2 = cut.getchannel("A")

border = 13
big = a2.point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(border*2+1))
big = big.filter(ImageFilter.GaussianBlur(1.0)).point(lambda v: 255 if v > 96 else 0)
white = Image.new("RGBA", (w2, h2), (255, 255, 255, 255)); white.putalpha(big)
Image.alpha_composite(white, cut).save(OUT / "tiger-sticker.png")
print("sticker", (OUT / "tiger-sticker.png").stat().st_size, "crop", cut.size)

p = r"D:\雷达\mammal\proto\c.css"
s = open(p, encoding="utf-8").read()
s = s.replace(".world.paper .world-img { inset: 4% 0 auto 0; height: 52%; object-fit: contain; }",
              ".world.paper .world-img { inset: 3% 0 auto 0; height: 64%; object-fit: contain; }", 1)
s = s.replace("  .world.paper .world-img { inset: 2% 0 auto 0; height: 58%; }",
              "  .world.paper .world-img { inset: 1% 0 auto 0; height: 52%; }", 1)
open(p, "w", encoding="utf-8").write(s)
print("css ok")
