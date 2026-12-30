import sys, math, random, re, subprocess, glob
from PIL import Image, ImageDraw, ImageFont

fid, story = sys.argv[1], sys.argv[2]
W, H, FPS = 540, 960, 20
wav = f"output/voiceover-{fid}.wav"
out = f"output/cartoon-{fid}.mp4"
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav]).decode().strip())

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

def kind(text, i):
    if re.search("धुआँ|गैस|कोहरा|बादल|आग", text): return "fog"
    if re.search("चीख|अचानक|डर|खौफ|भूत|साया", text): return "scare"
    if re.search("घर|गाँव|सो|नींद|कमरा|दरवाज़ा", text): return "house"
    return ["night", "house", "fog"][i % 3]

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
            lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

random.seed(7)
stars = [(random.randint(0, W), random.randint(0, 420), random.random() * 6) for _ in range(40)]

def frame(k, t, text):
    scare = k == "scare"
    top = {"night": (10, 12, 40), "house": (25, 15, 35), "fog": (40, 45, 55), "scare": (60, 5, 10)}[k]
    img = Image.new("RGB", (W, H), top)
    d = ImageDraw.Draw(img)
    for y in range(0, H, 8):
        a = y / H
        d.rectangle([0, y, W, y + 8], fill=tuple(int(c * (1 - 0.5 * a)) for c in top))
    for sx, sy, ph in stars:
        if math.sin(t * 3 + ph) > -0.3:
            d.ellipse([sx, sy, sx + 3, sy + 3], fill=(255, 255, 220))
    mx = 400 + 10 * math.sin(t)
    d.ellipse([mx, 90, mx + 70, 160], fill=(250, 245, 200))
    sh = int(12 * math.sin(t * 2))
    if k in ("night", "scare"):
        d.polygon([(0, 560), (150, 460 + sh), (300, 540), (440, 450 - sh), (W, 540), (W, H), (0, H)], fill=(8, 8, 18))
    if k == "house":
        d.rectangle([60 + sh, 430, 280 + sh, 640], fill=(30, 20, 20))
        d.polygon([(40 + sh, 430), (170 + sh, 340), (300 + sh, 430)], fill=(20, 10, 10))
        d.rectangle([150 + sh, 520, 190 + sh, 640], fill=(255, 200, 80) if int(t * 2) % 5 else (60, 40, 20))
    if k == "fog":
        for i in range(6):
            fx = (i * 120 + t * 30) % (W + 200) - 100
            d.ellipse([fx, 500 + i * 40, fx + 220, 560 + i * 40], fill=(120, 125, 135))
    d.rectangle([0, 640, W, H], fill=(15, 12, 18))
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
    return img

p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out], stdin=subprocess.PIPE)
for f in range(int(dur * FPS) + 1):
    t = f / FPS
    idx = next((i for i, b in enumerate(bounds) if b[0] <= t < b[1]), len(bounds) - 1)
    p.stdin.write(frame(kind(bounds[idx][2], idx), t, bounds[idx][2]).tobytes())
p.stdin.close(); p.wait()
