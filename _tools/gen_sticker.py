import base64, json, os, sys, urllib.request
from collections import deque
from pathlib import Path
from PIL import Image, ImageFilter

sys.stdout.reconfigure(encoding="utf-8")

API_KEY = os.environ.get("IMG_KEY", "")
URL = "https://api.apikey.fan/v1/images/generations"
OUT = Path(r"D:\雷达\mammal\proto\img")

PROMPT = """1536x1024 landscape canvas. Draw only one animal, complete and centred, with
space all around; nose and tail tip inside the frame. The whole background flat light
grey #D9D9D9, no shadow. No white outline or sticker border around the animal.
Realistic photographic look, crisp fur, like a plate in an authoritative field guide;
not an illustration, not a cartoon, not a painting.

Rules: head toward the left of the frame; camera at the animal's body height, level;
body in full profile, turned slightly toward the viewer, about 10 degrees; head in full
profile with eye, muzzle and facial markings fully visible; mouth closed; standing, all
four legs visible; all four feet flat on an invisible horizontal ground line, soles at
the same height, no branch or rock or ground drawn; tail complete at its true length,
never shortened, folded or cropped.

Draw the typical adult coat, not a cub. No text, no watermark, no arrows, no labels.
Fur smooth and evenly coloured apart from the markings described; do not add grid,
scale or chevron textures or regular highlights; stripes vary naturally in thickness
and spacing like on a real animal, never in a neat pattern.

This animal: Tiger, Panthera tigris, adult. Mean adult body mass about 160 kg; head and
body about 1.8 m; tail about half the head-and-body length, thick, ringed, tip black.
Key points: ground colour warm orange; narrow black vertical stripes over the body,
stripes single, not paired or doubled; belly, throat, cheeks and the inside of the legs
white; a white patch above each eye; ears rounded and black on the back with a white
spot; muzzle broad and white with a short white ruff; nose pad pink; heavy muscular
body, thick neck, large forepaws; hind legs longer than the front in the lower half."""


def generate():
    body = json.dumps({
        "model": "gpt-image-2",
        "prompt": PROMPT,
        "n": 1,
        "size": "1536x1024",
        "quality": "high",
        "response_format": "b64_json",
    }).encode()
    req = urllib.request.Request(URL, data=body, method="POST", headers={
        "Authorization": "Bearer " + API_KEY,
        "Content-Type": "application/json",
    })
    with urllib.request.urlopen(req, timeout=600) as r:
        d = json.loads(r.read().decode("utf-8", "replace"))
    return (d.get("data") or [{}])[0].get("b64_json")


b64 = generate()
raw = OUT / "tiger-fg.png"
raw.write_bytes(base64.b64decode(b64))
print("generated", raw, raw.stat().st_size)

# ---- cut out the flat grey background ----
im = Image.open(raw).convert("RGB")
w, h = im.size
px = im.load()
corners = [px[2, 2], px[w - 3, 2], px[2, h - 3], px[w - 3, h - 3]]
bg = tuple(sum(c[i] for c in corners) // len(corners) for i in range(3))
print("bg", bg)


def close(c, tol=26):
    return (abs(c[0] - bg[0]) <= tol and abs(c[1] - bg[1]) <= tol and abs(c[2] - bg[2]) <= tol)


visited = bytearray(w * h)
q = deque()
for x in range(w):
    for y in (0, h - 1):
        if not visited[y * w + x] and close(px[x, y]):
            visited[y * w + x] = 1
            q.append((x, y))
for y in range(h):
    for x in (0, w - 1):
        if not visited[y * w + x] and close(px[x, y]):
            visited[y * w + x] = 1
            q.append((x, y))
while q:
    x, y = q.popleft()
    for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
        if 0 <= nx < w and 0 <= ny < h:
            k = ny * w + nx
            if not visited[k] and close(px[nx, ny]):
                visited[k] = 1
                q.append((nx, ny))

bgmask = Image.frombytes("L", (w, h), bytes(255 if v else 0 for v in visited))
bgmask = bgmask.filter(ImageFilter.GaussianBlur(2))
alpha = bgmask.point(lambda v: 255 - v)
cut = im.convert("RGBA")
cut.putalpha(alpha)
cut.save(OUT / "tiger-cut.png")
print("cut, transparent %.1f%%" % (100 * sum(visited) / (w * h)))

# ---- sticker: white border behind the animal ----
border = 9
big = alpha.point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(border * 2 + 1))
big = big.filter(ImageFilter.GaussianBlur(1.2)).point(lambda v: 255 if v > 90 else 0)
white = Image.new("RGBA", (w, h), (255, 255, 255, 255))
white.putalpha(big)
sticker = Image.alpha_composite(white, cut)
sticker.save(OUT / "tiger-sticker.png")
print("sticker saved", (OUT / "tiger-sticker.png").stat().st_size)
