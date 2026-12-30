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
