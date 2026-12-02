"""Cuts the red Negg photo into animation layers for the home page.

    python3 src/make_layers.py

Writes assets/anim/: cap.webp and body.webp (same canvas size as the photo, so they line up),
egg.webp (the egg as it looks through the plastic) and shell.json (the shell pieces as polygons).
"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "assets", "anim")
os.makedirs(OUT, exist_ok=True)
im = Image.open(os.path.join(ROOT, "assets", "hero", "negg-red.webp")).convert("RGBA")
W, H = im.size
a = np.asarray(im).astype(int)

# 1. cap: everything above the bottom edge of the red cap, column by column
red = (a[..., 0] > 150) & (a[..., 1] < 75) & (a[..., 2] < 80) & (a[..., 0] - a[..., 1] > 110) & (a[..., 3] > 128)
edge = np.zeros(W, int)
for x in range(W):
    ys = np.where(red[:320, x])[0]
    if not len(ys): continue
    # lowest red pixel that has a solid run of red above it (skips stray reflections in the plastic)
    for y in ys[::-1]:
        if y >= 20 and red[y - 20:y, x].mean() > .85: edge[x] = y + 1; break
cols = np.where(edge > 0)[0]
x0, x1 = cols.min(), cols.max()
# the cap's lower edge is a smooth arc: fit a parabola to the middle of it
xs = np.arange(x0 + 20, x1 - 20)
c = np.polyfit(xs, edge[xs], 2)
fit = np.polyval(c, np.arange(W))
edge = np.where((np.arange(W) >= x0) & (np.arange(W) <= x1), np.maximum(fit, 0), 0).astype(int) + 3
yy = np.arange(H)[:, None]
capmask = (yy < edge[None, :] + 2)
cap = a.copy(); cap[..., 3] = np.where(capmask, a[..., 3], 0)
body = a.copy(); body[..., 3] = np.where(capmask, 0, a[..., 3])

# 2. egg ellipse (measured on the photo)
EX, EY, RX, RY = 294, 469, 166, 207
emask = Image.new("L", (W, H), 0)
ImageDraw.Draw(emask).ellipse((EX - RX, EY - RY, EX + RX, EY + RY), fill=255)
emask_b = emask.filter(ImageFilter.GaussianBlur(3))
egg = Image.fromarray(a.astype("uint8"), "RGBA"); egg.putalpha(emask_b)
egg.crop((EX - RX - 4, EY - RY - 4, EX + RX + 4, EY + RY + 4)).save(os.path.join(OUT, "egg.webp"), quality=90)

# 3. body without the egg: rebuild the inside of the chamber between its two walls as empty clear plastic
fa = a.copy().astype(float)
LW, RW, TOP, BOT = 92, 558, 250, 596          # inside edges of the chamber walls, measured on the photo
for y in range(TOP, BOT):
    cl = np.median(a[y, LW - 10:LW, :3], axis=0); cr = np.median(a[y, RW:RW + 10, :3], axis=0)
    t = np.linspace(0, 1, RW - LW)[:, None]
    mid = np.array([247, 247, 249.])
    curve = np.sin(t * np.pi) ** .6               # lighter toward the middle, like light through a clear tube
    fa[y, LW:RW, :3] = (cl * (1 - t) + cr * t) * (1 - curve) + mid * curve
    fa[y, LW:RW, 3] = 255
fill = Image.fromarray(fa.clip(0, 255).astype("uint8"), "RGBA")
bimg = Image.fromarray(body.astype("uint8"), "RGBA")
rect = Image.new("L", (W, H), 0)
ImageDraw.Draw(rect).rounded_rectangle((LW + 6, TOP + 10, RW - 6, BOT - 6), radius=40, fill=255)
hole = rect.filter(ImageFilter.GaussianBlur(10))
notred = Image.fromarray(np.where(red, 0, 255).astype("uint8")).filter(ImageFilter.MinFilter(7)).filter(ImageFilter.GaussianBlur(4))
hole = Image.fromarray((np.asarray(hole).astype(float) * np.asarray(notred) / 255).astype("uint8"))
mixed = Image.composite(fill, bimg, hole)
# the bottom of the egg sits down in the red base cup: paint the cup's red back in, row by row
ma = np.asarray(mixed).astype(float)
for y in range(BOT - 20, EY + RY + 6):
    side = np.concatenate([a[y, LW + 4:EX - RX - 4, :3], a[y, EX + RX + 4:RW - 4, :3]])
    reds = side[(side[:, 0] - side[:, 1]) > 90]
    if len(reds) < 5: continue
    col = np.median(reds, axis=0)
    half = RX * math.sqrt(max(0, 1 - ((y - EY) / RY) ** 2)) + 6
    x0, x1 = int(EX - half), int(EX + half)
    w = np.clip(np.minimum(np.arange(x0, x1) - x0, x1 - np.arange(x0, x1)) / 8, 0, 1)[:, None]
    ma[y, x0:x1, :3] = ma[y, x0:x1, :3] * (1 - w) + col * w
mixed = Image.fromarray(ma.clip(0, 255).astype("uint8"), "RGBA")
# the plastic just under the cap reflects the red cap; once the cap is gone that reflection should go too
ma = np.asarray(mixed).astype(float)
near_cap = (yy >= edge[None, :]) & (yy < edge[None, :] + 70) & (yy < 330)
reddish = (ma[..., 0] - ma[..., 1] > 40) & near_cap
alpha = np.where(capmask, 0, a[..., 3]).astype(float)
alpha = np.where(reddish, alpha * .1, alpha)   # clear plastic: let the page show through
ma[..., 3] = alpha
mixed = Image.fromarray(ma.clip(0, 255).astype("uint8"), "RGBA")
mixed.save(os.path.join(OUT, "body.webp"), quality=88)
Image.fromarray(cap.astype("uint8"), "RGBA").save(os.path.join(OUT, "cap.webp"), quality=88)

# 4. shell pieces: Voronoi cells inside the egg ellipse
random.seed(7)
ell = [(EX + RX * math.cos(t), EY + RY * math.sin(t)) for t in [i * 2 * math.pi / 72 for i in range(72)]]
seeds = []
while len(seeds) < 13:
    x, y = random.uniform(-1, 1), random.uniform(-1, 1)
    if x * x + y * y < .85 and all((x - sx) ** 2 + (y - sy) ** 2 > .16 for sx, sy in seeds): seeds.append((x, y))
seeds = [(EX + x * RX, EY + y * RY) for x, y in seeds]
def clip(poly, p, q):
    # keep the side of the bisector of p-q that contains p
    mx, my = (p[0] + q[0]) / 2, (p[1] + q[1]) / 2; nx, ny = q[0] - p[0], q[1] - p[1]
    inside = lambda v: (v[0] - mx) * nx + (v[1] - my) * ny <= 0
    out = []
    for i in range(len(poly)):
        c, n = poly[i], poly[(i + 1) % len(poly)]
        ci, ni = inside(c), inside(n)
        if ci: out.append(c)
        if ci != ni:
            dc = (c[0] - mx) * nx + (c[1] - my) * ny; dn = (n[0] - mx) * nx + (n[1] - my) * ny
            t = dc / (dc - dn); out.append((c[0] + t * (n[0] - c[0]), c[1] + t * (n[1] - c[1])))
    return out
pieces = []
for i, s in enumerate(seeds):
    poly = ell[:]
    for j, o in enumerate(seeds):
        if i != j: poly = clip(poly, s, o)
    cx = sum(p[0] for p in poly) / len(poly); cy = sum(p[1] for p in poly) / len(poly)
    pieces.append({"pts": [[round(p[0], 1), round(p[1], 1)] for p in poly], "c": [round(cx, 1), round(cy, 1)]})
json.dump({"w": W, "h": H, "egg": [EX, EY, RX, RY], "eggbox": [EX - RX - 4, EY - RY - 4, 2 * RX + 8, 2 * RY + 8], "pieces": pieces},
          open(os.path.join(OUT, "shell.json"), "w"))
print("layers written", W, H, len(pieces), "pieces")
