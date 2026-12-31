from fx import effects 
import sys, math, random, re, subprocess, glob
from PIL import Image, ImageDraw, ImageFont

fid, story = sys.argv[1], sys.argv[2]
W, H, FPS = 540, 960, 20
wav = f"output/voiceover-{fid}.wav"
out = f"output/cartoon-{fid}.mp4"
dur = float(subprocess.check_output(
    ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav]).decode().strip())

fonts = (glob.glob("/usr/share/fonts/**/NotoSansDevanagari-Bold.ttf", recursive=True)
         + glob.glob("/usr/share/fonts/**/Lohit-Devanagari.ttf", recursive=True)
         + glob.glob("/usr/share/fonts/**/FreeSans.ttf", recursive=True))
F = ImageFont.truetype(fonts[0], 38)

parts = [s.strip() for s in re.split(r"[।\.\?\!\n]+", story) if s.strip()] or [story]
total = sum(len(p) for p in parts)
bounds, t0 = [], 0.0
for p in parts:
    d = dur * len(p) / total
    bounds.append((t0, t0 + d, p))
    t0 += d

PLACES = [
    ("scare", "चीख|अचानक|डर|खौफ|भूत|साया"),
    ("fog", "धुआँ|गैस|कोहरा|बादल|आग"),
    ("palace", "महल|राजा|रानी|राजकुमार|दरबार|किला"),
    ("forest", "जंगल|पेड़|शेर|भेड़िया|वन"),
    ("river", "नदी|तालाब|समुद्र|नाव|पानी"),
    ("village", "गाँव|खेत|किसान|मेला|बाज़ार"),
    ("house", "घर|सो|नींद|कमरा|दरवाज़ा"),
    ("night", "रात|चाँद|अंधेरा"),
]

def kind(text):
    for k, pat in PLACES:
        if re.search(pat, text):
            return k
    return None

kinds, last = [], "village"
for a, b, p in bounds:
    k = kind(p)
    if k and k != "scare":
        last = k
    kinds.append("scare" if k == "scare" else last)

def person(d, x, y, t, scare):
    s = math.sin(t * 6)
    c = (230, 200, 170)
    d.line([x, y + 60, x - 18, y + 130 + 12 * s], fill=c, width=7)
    d.line([x, y + 60, x + 18, y + 130 - 12 * s], fill=c, width=7)
    d.line([x, y + 15, x, y + 60], fill=c, width=7)
    d.line([x, y + 25, x - 30, y + 55 + 10 * s], fill=c, width=6)
    d.line([x, y + 25, x + 30, y + 55 - 10 * s], fill=c, width=6)
    d.ellipse([x - 22, y - 30, x + 22, y + 14], fill=c)
    blink = (t % 3.0) < 0.15
    r = 7 if scare else 4
    for ex in (-8, 8):
        if blink:
            d.line([x + ex - 4, y - 8, x + ex + 4, y - 8], fill=(20, 20, 20), width=2)
        else:
            d.ellipse([x + ex - r, y - 8 - r, x + ex + r, y - 8 + r], fill=(255, 255, 255), outline=(20, 20, 20))
            d.ellipse([x + ex - 2, y - 10, x + ex + 2, y - 6], fill=(20, 20, 20))

def wrap(d, text, maxw):
    lines, cur = [], ""
    for w in text.split():
        trial = (cur + " " + w).strip()
        if d.textlength(trial, font=F) <= maxw:
            cur = trial
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)

    return lines


def tree(d, x, base, h, sway, trunk, leaf):
    d.rectangle([x - 8, base - h, x + 8, base], fill=trunk)
    d.ellipse([x - 55 + sway, base - h - 80, x + 55 + sway, base - h + 40], fill=leaf)
SKY = {"night": (10, 12, 40), "house": (25, 15, 35), "fog": (40, 45, 55),
       "scare": (60, 5, 10), "village": (110, 180, 235), "palace": (240, 150, 110),
       "forest": (25, 60, 45), "river": (100, 160, 210)}
DAY = ("village", "palace", "forest", "river")

random.seed(7)
stars = [(random.randint(0, W), random.randint(0, 420), random.random() * 6) for _ in range(40)]

def frame(k, t, text):
    scare = k == "scare"
    top = SKY[k]
    day = k in DAY
    fade = 0.25 if day else 0.5
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(0, H, 8):
        a = y / H
        d.rectangle([0, y, W, y + 8], fill=tuple(int(c * (1 - fade * a)) for c in top))
    sh = int(12 * math.sin(t * 2))

    if not day:
        for sx, sy, ph in stars:
            if math.sin(t * 3 + ph) > -0.3:
                d.ellipse([sx, sy, sx + 3, sy + 3], fill=(255, 255, 220))
        mx = 400 + 10 * math.sin(t)
        d.ellipse([mx, 90, mx + 70, 160], fill=(250, 245, 200))

    if k in ("night", "scare"):
        d.polygon([(0, 560), (150, 460 + sh), (300, 540), (440, 450 - sh), (W, 540), (W, H), (0, H)], fill=(8, 8, 18))
        d.rectangle([0, 640, W, H], fill=(15, 12, 18))

    if k == "house":
        d.rectangle([0, 640, W, H], fill=(15, 12, 18))
        d.rectangle([60 + sh, 430, 280 + sh, 640], fill=(30, 20, 20))
        d.polygon([(40 + sh, 430), (170 + sh, 340), (300 + sh, 430)], fill=(20, 10, 10))
        d.rectangle([150 + sh, 520, 190 + sh, 640], fill=(255, 200, 80) if int(t * 2) % 5 else (60, 40, 20))

    if k == "fog":
        d.rectangle([0, 640, W, H], fill=(15, 12, 18))
        for i in range(6):
            fx = (i * 120 + t * 30) % (W + 200) - 100
            d.ellipse([fx, 500 + i * 40, fx + 220, 560 + i * 40], fill=(120, 125, 135))

    if k == "village":
        d.ellipse([60, 70, 140, 150], fill=(255, 230, 90))
        for i in range(3):
            cx = (i * 200 + t * 15) % (W + 200) - 100
            d.ellipse([cx, 120 + i * 40, cx + 120, 170 + i * 40], fill=(255, 255, 255))
        d.rectangle([0, 640, W, H], fill=(70, 140, 60))
        for hx in (30, 300):
            d.rectangle([hx, 520, hx + 130, 640], fill=(200, 150, 100))
            d.polygon([(hx - 15, 520), (hx + 65, 450), (hx + 145, 520)], fill=(150, 60, 40))
            d.rectangle([hx + 50, 570, hx + 80, 640], fill=(90, 50, 30))
        tree(d, 220, 640, 120, int(6 * math.sin(t * 2)), (90, 60, 30), (40, 120, 40))
        tree(d, 490, 640, 100, int(6 * math.sin(t * 2 + 1)), (90, 60, 30), (50, 130, 50))

    if k == "palace":
        d.ellipse([200, 250, 340, 390], fill=(255, 210, 120))
        d.rectangle([0, 640, W, H], fill=(200, 170, 120))
        d.rectangle([120, 400, 420, 640], fill=(235, 215, 180))
        d.ellipse([210, 310, 330, 430], fill=(220, 190, 120))
        d.rectangle([90, 440, 140, 640], fill=(225, 200, 160))
        d.rectangle([400, 440, 450, 640], fill=(225, 200, 160))
        d.polygon([(85, 440), (115, 390), (145, 440)], fill=(190, 60, 50))
        d.polygon([(395, 440), (425, 390), (455, 440)], fill=(190, 60, 50))
        d.rectangle([240, 540, 300, 640], fill=(70, 40, 30))
        d.ellipse([240, 510, 300, 570], fill=(70, 40, 30))
        fl = int(6 * math.sin(t * 5))
        d.line([270, 310, 270, 270], fill=(60, 40, 30), width=3)
        d.polygon([(270, 270), (300 + fl, 280), (270, 292)], fill=(220, 40, 40))

    if k == "forest":
        d.rectangle([0, 640, W, H], fill=(20, 45, 30))
        for i, (tx, th) in enumerate(((30, 300), (150, 360), (270, 280), (390, 340), (500, 300))):
            tree(d, tx, 640, th, int(8 * math.sin(t * 1.5 + i)), (60, 40, 25), (20, 90 + i * 8, 40))

    if k == "river":
        d.ellipse([400, 70, 480, 150], fill=(255, 230, 90))
        d.rectangle([0, 500, W, 600], fill=(60, 120, 190))
        for i in range(8):
            wx = (i * 80 + t * 40) % W
            d.line([wx, 520 + i * 10, wx + 40, 520 + i * 10], fill=(200, 230, 255), width=3)
        bx = (t * 30) % (W + 200) - 100
        d.polygon([(bx, 540), (bx + 120, 540), (bx + 100, 575), (bx + 20, 575)], fill=(130, 80, 40))
        d.line([bx + 60, 540, bx + 60, 480], fill=(80, 50, 30), width=4)
        d.polygon([(bx + 60, 485), (bx + 100, 530), (bx + 60, 530)], fill=(255, 255, 255))
        d.rectangle([0, 600, W, H], fill=(80, 130, 70))

    px = 80 + (t * 40) % 380
    person(d, px, 520 + 4 * math.sin(t * 12), t, scare)
    if scare:
        gx = W - px * 0.5
        d.ellipse([gx - 40, 300, gx + 40, 400], fill=(230, 230, 240))
        d.ellipse([gx - 18, 330, gx - 6, 350], fill=(0, 0, 0))
        d.ellipse([gx + 6, 330, gx + 18, 350], fill=(0, 0, 0))
        d.ellipse([gx - 10, 362, gx + 10, 385], fill=(0, 0, 0))
    y = 730
    for ln in wrap(d, text, W - 60)[:5]:
        w = d.textlength(ln, font=F)
        x = (W - w) / 2
        for ox, oy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            d.text((x + ox, y + oy), ln, font=F, fill=(0, 0, 0))
        d.text((x, y), ln, font=F, fill=(255, 230, 60))
        y += 52
    return effects(img)

p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                      "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out],
                     stdin=subprocess.PIPE)
for f in range(int(dur * FPS) + 1):
    t = f / FPS
    idx = next((i for i, b in enumerate(bounds) if b[0] <= t < b[1]), len(bounds) - 1)
    p.stdin.write(frame(kinds[idx], t, bounds[idx][2]).tobytes())
p.stdin.close()
p.wait()
