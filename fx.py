import numpy as np, math, random
from PIL import Image, ImageFilter, ImageDraw

W, H = 540, 960
_yy, _xx = np.mgrid[0:H, 0:W].astype(np.float32)
_d = np.sqrt(((_xx - W/2) / (W/2))**2 + ((_yy - H/2) / (H/2))**2)
VIGN = (1 - 0.38 * np.clip(_d - 0.35, 0, 1)**1.5)[..., None].astype(np.float32)
random.seed(11)
FOGS = [(random.random()*W, 380 + random.random()*420, 160 + random.random()*140, random.random()*0.5 + 0.5) for _ in range(7)]
DUST = [(random.random()*W, random.random()*H, random.random()*2 + 1, random.random()*6.28) for _ in range(40)]
GRADE = {
    "village": ((1.06, 1.02, 0.92), 1.12), "palace": ((1.08, 1.0, 0.88), 1.1),
    "forest": ((0.92, 1.04, 0.95), 1.05), "river": ((0.95, 1.02, 1.08), 1.08),
    "night": ((0.85, 0.92, 1.15), 0.9), "house": ((1.05, 0.95, 0.95), 0.9),
    "fog": ((0.92, 0.96, 1.05), 0.7), "scare": ((1.15, 0.85, 0.85), 0.9)}

def effects(img, k, t, grain_seed=0):
    base = img.convert("RGB")
    a = np.asarray(base, dtype=np.float32) / 255.0
    fog = Image.new("L", (W, H), 0)
    fd = ImageDraw.Draw(fog)
    for i, (x, y, r, s) in enumerate(FOGS):
        fx = (x + t * 14 * s) % (W + 400) - 200
        fd.ellipse([fx - r*1.6, y - r*0.35, fx + r*1.6, y + r*0.35], fill=int(70 * s))
    fog = np.asarray(fog.filter(ImageFilter.GaussianBlur(40)), dtype=np.float32)[..., None] / 255.0
    fcol = np.array([0.82, 0.86, 0.92], np.float32) if k not in ("night","scare","house") else np.array([0.35, 0.38, 0.5], np.float32)
    mult = 1.6 if k in ("fog", "forest", "river") else 0.9
    a = a * (1 - fog * mult) + fcol * fog * mult
    small = base.resize((W//4, H//4))
    sa = np.asarray(small, dtype=np.float32) / 255.0
    lum = sa.mean(axis=2, keepdims=True)
    br = np.clip((lum - 0.62) * 2.5, 0, 1) * sa
    bl = Image.fromarray((br * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
    a = 1 - (1 - a) * (1 - np.asarray(bl, dtype=np.float32) / 255.0 * 0.8)
    if k in ("village", "palace", "forest", "river"):
        ray = Image.new("L", (W // 4, H // 4), 0)
        rd = ImageDraw.Draw(ray)
        for j in range(5):
            sx = 70 + 20 * j + 6 * math.sin(t * 0.8 + j)
            rd.polygon([(sx/4, 0), ((sx + 30) / 4, 0), ((sx + 260 + j * 40) / 4, H / 4), ((sx + 120 + j * 40) / 4, H / 4)], fill=int(34 + 10 * math.sin(t + j)))
        ray = np.asarray(ray.filter(ImageFilter.GaussianBlur(6)).resize((W, H), Image.BILINEAR), dtype=np.float32)[..., None] / 255.0
        a = 1 - (1 - a) * (1 - ray * np.array([1.0, 0.92, 0.7], np.float32))
    m, sat = GRADE.get(k, ((1, 1, 1), 1.0))
    a = a * np.array(m, np.float32)
    g = a.mean(axis=2, keepdims=True)
    a = g + (a - g) * sat
    a = np.clip(a, 0, 1)
    a = a * a * (3 - 2 * a) * 0.35 + a * 0.65
    a = a * VIGN
    out = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(out, "RGBA")
    for x, y, s, ph in DUST:
        px = (x + 12 * math.sin(t * 0.7 + ph)) % W
        py = (y - t * 14 * s * 0.5) % H
        col = (255, 240, 170, 150) if k in ("night", "house", "forest", "scare") else (255, 255, 255, 90)
        d.ellipse([px - s, py - s, px + s, py + s], fill=col)
    if k in ("fog", "scare", "river"):
        for i in range(55):
            rx = (i * 97 + t * 60) % W
            ry = (i * 53 + t * 700) % H
            d.line([rx, ry, rx - 4, ry + 16], fill=(200, 215, 235, 110), width=1)
    rng = np.random.default_rng(grain_seed)
    n = rng.normal(0, 5, (H // 2, W // 2, 1)).astype(np.float32)
    n = np.repeat(np.repeat(n, 2, 0), 2, 1)
    arr = np.clip(np.asarray(out, dtype=np.float32) + n, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)
