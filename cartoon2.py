import sys, os, math, re, json, base64, io, time, subprocess, glob, urllib.request
from PIL import Image, ImageDraw, ImageFont

fid, story = sys.argv[1], sys.argv[2]
W, H, FPS = 540, 960, 20
wav = f"output/voiceover-{fid}.wav"
out = f"output/cartoon-{fid}.mp4"
dur = float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav]).decode().strip())

fonts = (glob.glob("/usr/share/fonts/**/NotoSansDevanagari-Bold.ttf", recursive=True)
         + glob.glob("/usr/share/fonts/**/Lohit-Devanagari.ttf", recursive=True)
         + glob.glob("/usr/share/fonts/**/FreeSans.ttf", recursive=True))
F = ImageFont.truetype(fonts[0], 38) if fonts else ImageFont.load_default()

parts = [s.strip() for s in re.split(r"[।\.\?\!\n]+", story) if s.strip()] or [story]
total = sum(len(p) for p in parts)
bounds, t0 = [], 0.0
for p in parts:
    d_ = dur * len(p) / total
    bounds.append((t0, t0 + d_, p))
    t0 += d_

def post(url, data, headers):
    req = urllib.request.Request(url, data=json.dumps(data).encode(), headers=headers)
    return json.loads(urllib.request.urlopen(req, timeout=120).read())

def english_prompts():
    key = os.environ.get("GEMINI_API_KEY", "")
    ask = ("Below are numbered sentences of a Hindi story. For EACH sentence write one short English image prompt "
           "(max 25 words) that shows exactly the place, people, objects and mood that sentence talks about. "
           "No text in the image. Return ONLY a JSON list of strings, one per sentence, same order.\n"
           + "\n".join(f"{i+1}. {p}" for i, (a, b, p) in enumerate(bounds)))
    for model in ("gemini-2.5-flash-lite", "gemini-2.5-flash", "gemini-2.0-flash"):
        try:
            r = post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={key}",
                     {"contents": [{"parts": [{"text": ask}]}]}, {"Content-Type": "application/json"})
            txt = r["candidates"][0]["content"]["parts"][0]["text"]
            arr = json.loads(re.search(r"\[.*\]", txt, re.S).group(0))
            arr = [str(x) for x in arr]
            while len(arr) < len(bounds):
                arr.append(arr[-1] if arr else "a mysterious dramatic scene")
            return arr
        except Exception as e:
            print("gemini fail", model, e)
    return ["a mysterious dramatic scene from a story"] * len(bounds)

def flux(prompt):
    tok, acc = os.environ.get("CF_TOKEN", ""), os.environ.get("CF_ACCOUNT", "")
    for _ in range(3):
        try:
            r = post(f"https://api.cloudflare.com/client/v4/accounts/{acc}/ai/run/@cf/black-forest-labs/flux-1-schnell",
                     {"prompt": "vertical cinematic illustration, rich colours, no text, " + prompt, "steps": 6},
                     {"Authorization": "Bearer " + tok, "Content-Type": "application/json"})
            return Image.open(io.BytesIO(base64.b64decode(r["result"]["image"]))).convert("RGB")
        except Exception as e:
            print("flux fail", e)
            time.sleep(4)
    return None

def fallback():
    im = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(im)
    for y in range(0, H, 8):
        a = y / H
        d.rectangle([0, y, W, y + 8], fill=(int(30 - 20 * a), int(25 - 18 * a), int(60 - 40 * a)))
    return im

def prep(im):
    s = max(W * 1.2 / im.width, H * 1.2 / im.height)
    return im.resize((int(im.width * s) + 1, int(im.height * s) + 1))

prompts = english_prompts()
n_img = min(len(bounds), 60)
bgs = []
for g in range(n_img):
    pr = prompts[int(g * len(bounds) / n_img)]
    print("image", g + 1, "of", n_img, pr)
    bgs.append(prep(flux(pr) or fallback()))
    time.sleep(0.5)

def bg_of(i, t, local):
    im = bgs[min(n_img - 1, int(i * n_img / len(bounds)))]
    z = 1.2 - 0.15 * local
    cw, ch = W * z, H * z
    cx = min(max(im.width / 2 + 20 * math.sin(t * 0.5), cw / 2), im.width - cw / 2)
    cy = min(max(im.height / 2, ch / 2), im.height - ch / 2)
    return im.crop((int(cx - cw / 2), int(cy - ch / 2), int(cx + cw / 2), int(cy + ch / 2))).resize((W, H))

def person(d, x, y, t, scare):
    s = math.sin(t * 6)
    c = (230, 200, 170)
    o = (20, 20, 20)
    for col, w in ((o, 11), (c, 7)):
        d.line([x, y + 60, x - 18, y + 130 + 12 * s], fill=col, width=w)
        d.line([x, y + 60, x + 18, y + 130 - 12 * s], fill=col, width=w)
        d.line([x, y + 15, x, y + 60], fill=col, width=w)
        d.line([x, y + 25, x - 30, y + 55 + 10 * s], fill=col, width=w - 1)
        d.line([x, y + 25, x + 30, y + 55 - 10 * s], fill=col, width=w - 1)
    d.ellipse([x - 24, y - 32, x + 24, y + 16], fill=o)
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

def frame(i, t, local, text):
    scare = bool(re.search("चीख|अचानक|डर|खौफ|भूत|साया", text))
    img = bg_of(i, t, local)
    if scare:
        img = Image.blend(img, Image.new("RGB", (W, H), (120, 0, 0)), 0.25)
    d = ImageDraw.Draw(img)
    px = 80 + (t * 40) % 380
    person(d, px, 520 + 4 * math.sin(t * 12), t, scare)
    if scare:
        gx = W - px * 0.5
        d.ellipse([gx - 40, 300, gx + 40, 400], fill=(230, 230, 240))
        d.ellipse([gx - 18, 330, gx - 6, 350], fill=(0, 0, 0))
        d.ellipse([gx + 6, 330, gx + 18, 350], fill=(0, 0, 0))
        d.ellipse([gx - 10, 362, gx + 10, 385], fill=(0, 0, 0))
    lines = wrap(d, text, W - 60)[:5]
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(ov).rectangle([16, 708, W - 16, 728 + 52 * len(lines)], fill=(0, 0, 0, 150))
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    d = ImageDraw.Draw(img)
    y = 722
    for ln in lines:
        x = (W - d.textlength(ln, font=F)) / 2
        for ox, oy in ((-2, -2), (2, -2), (-2, 2), (2, 2)):
            d.text((x + ox, y + oy), ln, font=F, fill=(0, 0, 0))
        d.text((x, y), ln, font=F, fill=(255, 230, 60))
        y += 52
    return img

p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                      "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                      "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest", out],
                     stdin=subprocess.PIPE)
for f in range(int(dur * FPS) + 1):
    t = f / FPS
    idx = next((i for i, b in enumerate(bounds) if b[0] <= t < b[1]), len(bounds) - 1)
    a, b, txt = bounds[idx]
    p.stdin.write(frame(idx, t, min(1.0, (t - a) / max(0.1, b - a)), txt).tobytes())
p.stdin.close()
p.wait()
