import math, random
from PIL import Image, ImageDraw, ImageFilter, ImageChops, ImageEnhance

_S = {}

def _setup(W, H):
    rnd = random.Random(7)
    fog = (Image.effect_noise((40, 72), 110)
           .resize((W * 2, H), Image.BICUBIC)
           .filter(ImageFilter.GaussianBlur(25)))
    fog = fog.point(lambda i: max(0, min(255, int((i - 110) * 1.6))))
    rays = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(rays)
    for k in range(5):
        x = W - 40 - k * 90
        d.polygon([(x, 0), (x + 50, 0), (x - 300, H * 0.8), (x - 380, H * 0.8)], fill=90)
    rays = rays.filter(ImageFilter.GaussianBlur(18))
    g = Image.radial_gradient("L").resize((W, H), Image.BICUBIC)
    v = g.point(lambda i: 255 - int(i * 0.5))
    _S["fog"] = fog
    _S["rays"] = rays
    _S["vig"] = Image.merge("RGB", (v, v, v))
    _S["dust"] = [[rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(4, 14), rnd.uniform(1, 2.5)] for _ in range(40)]
    _S["rain"] = [[rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(500, 800)] for _ in range(50)]
    _S["n"] = 0
    _S["prev"] = None

def effects(img):
    img = img.convert("RGB")
    W, H = img.size
    if not _S:
        _setup(W, H)
    _S["n"] += 1
    t = _S["n"] / 20.0
    dt = 1 / 20.0

    # colour grade
    img = ImageEnhance.Contrast(img).enhance(1.1)
    img = ImageEnhance.Color(img).enhance(1.12)
    r, g, b = img.split()
    r = r.point(lambda i: min(255, int(i * 1.05)))
    b = b.point(lambda i: int(i * 0.95))
    img = Image.merge("RGB", (r, g, b))

    # drifting fog
    p = (t * 18) % (2 * W)
    ox = int(p if p < W else 2 * W - p)
    fm = _S["fog"].crop((ox, 0, ox + W, H)).point(lambda i: int(i * 0.45))
    img = Image.composite(Image.new("RGB", (W, H), (190, 200, 215)), img, fm)

    # sun rays
    s = 0.6 + 0.4 * math.sin(t * 0.8)
    rm = _S["rays"].point(lambda i: int(i * s))
    layer = Image.composite(Image.new("RGB", (W, H), (255, 220, 150)),
                            Image.new("RGB", (W, H), (0, 0, 0)), rm)
    img = ImageChops.screen(img, layer)

    # bloom
    bl = img.point(lambda i: max(0, min(255, (i - 170) * 4))).filter(ImageFilter.GaussianBlur(12))
    img = ImageChops.screen(img, bl.point(lambda i: int(i * 0.6)))

    # dust and rain
    pm = Image.new("L", (W, H), 0)
    d = ImageDraw.Draw(pm)
    for q in _S["dust"]:
        q[1] -= q[2] * dt
        q[0] += math.sin(t + q[1] * 0.01) * 0.5
        if q[1] < 0:
            q[1] = H
        d.ellipse([q[0] - q[3], q[1] - q[3], q[0] + q[3], q[1] + q[3]], fill=150)
    for q in _S["rain"]:
        q[1] += q[2] * dt
        q[0] -= q[2] * dt * 0.15
        if q[1] > H or q[0] < 0:
            q[1] = 0
            q[0] = random.uniform(0, W + 100)
        d.line([q[0], q[1], q[0] + 2, q[1] - 12], fill=90)
    pm = pm.filter(ImageFilter.GaussianBlur(0.6))
    img = Image.composite(Image.new("RGB", (W, H), (220, 230, 240)), img, pm)

    # vignette
    img = ImageChops.multiply(img, _S["vig"])

    # film grain
    img = Image.blend(img, Image.effect_noise((W, H), 20).convert("RGB"), 0.04)

    # motion blur
    if _S["prev"] is not None:
        img = Image.blend(_S["prev"], img, 0.72)
    _S["prev"] = img
    return img
