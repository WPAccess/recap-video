"""Year-in-numbers recap by WPAccess. Works offline with Pillow and NumPy; OpenCV cuts people out and ffmpeg saves the video.

  python recap.py check            what this computer has
  python recap.py photos           unpack photos and make photos.jpg, a numbered sheet
  python recap.py stills           check plan.json and make stills.jpg, three stills of every scene
  python recap.py render [SECONDS] draw frames for at most SECONDS (default 30). Run again until it prints DONE

Every command stops by itself after about 30 seconds. If it prints NOT FINISHED, run the same command again.
"""
import base64, glob, io, json, math, os, re, shutil, subprocess, sys, time, wave, zipfile, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
try:
    import cv2
    cv2.setNumThreads(2)
except ImportError:
    cv2 = None

W, H, FPS, BEAT = 1080, 1920, 30, 15  # 15 pictures to a beat: 120 beats a minute
HOME = os.path.dirname(os.path.abspath(__file__))
WORK, FRAMES, PHOTOS = (os.path.join(HOME, d) for d in ("work", "work/frames", "work/photos"))
INK, LIME, CREAM = "#101014", "#D6FF3F", "#FFF5E2"
# background: (number, words, chip, words on the chip)
LOOK = {"lime": (INK, INK, INK, "#D6FF3F"), "ink": (LIME, CREAM, LIME, INK), "sky": (INK, INK, LIME, INK), "coral": (CREAM, INK, LIME, INK),
        "pink": ("#5A3DF0", INK, LIME, INK), "violet": (CREAM, CREAM, LIME, INK), "cream": ("#E8431F", INK, "#5A3DF0", CREAM)}
PAPER = {"lime": LIME, "ink": INK, "sky": "#7CC4FF", "coral": "#FF5A3C", "pink": "#FF9ECB", "violet": "#5A3DF0", "cream": CREAM}
TYPES = {"count": "ink", "places": "sky", "pile": "coral", "person": "pink", "change": "violet", "grid": "cream", "plain": "ink"}


# ---------- the kit file: it carries the two fonts and the person finder ----------
def kit():
    if not KIT:
        for d in (HOME, os.path.dirname(HOME), os.getcwd(), "/mnt/data", "/mnt/user-data/uploads"):
            for p in sorted(glob.glob(os.path.join(d, "recap-numbers*.json"))):
                try:
                    k = json.load(open(p, encoding="utf-8"))
                    KIT.update({n: base64.b64decode(k[n]) for n in ("font_big", "font_small", "person_finder")}); return KIT
                except (ValueError, KeyError):
                    continue
        sys.exit("I cannot find recap-numbers.json. Put it next to recap.py or in the folder above it.")
    return KIT


KIT, FONTS, SPRITES, MASKS = {}, {}, {}, {}


def font(which, size):
    if (which, size) not in FONTS: FONTS[which, size] = ImageFont.truetype(io.BytesIO(kit()["font_" + which]), size)
    return FONTS[which, size]


# ---------- movement ----------
def ramp(f, a, b):
    t = min(1, max(0, (f - a) / (b - a)))
    return 1 - (1 - t) ** 3


def back(f, a, b):  # goes a little too far, then settles
    t = min(1, max(0, (f - a) / (b - a))) - 1
    return 1 + 2.4 * t ** 3 + 1.4 * t ** 2


def punch(f, at, by=.12, n=7):
    return 1 + by * max(0, 1 - (f - at) / n) if f >= at else 1


# ---------- pieces ----------
def words(text, size, colour, which="small", wide=980, chip=None):
    """Text as a picture, made smaller until it fits."""
    key = (str(text), size, colour, which, wide, chip)
    if key not in SPRITES:
        pad = (30, 16) if chip else (4, 4)
        while font(which, size).getlength(str(text)) + 2 * pad[0] > wide and size > 24: size -= 2
        f = font(which, size); l, t, r, b = f.getbbox(str(text)); up, down = f.getmetrics()
        top, low = (t, b) if which == "big" else (min(t, up - int(size * .76)), max(b, up + int(size * .2)))
        im = Image.new("RGBA", (int(r - l) + 2 * pad[0], int(low - top) + 2 * pad[1]), chip or (0, 0, 0, 0))
        if not chip: im = Image.new("RGBA", im.size, colour); im.putalpha(0)
        d = ImageDraw.Draw(im); d.text((pad[0] - l, pad[1] - top), str(text), font=f, fill=colour)
        SPRITES[key] = im
    return SPRITES[key]


def put(out, im, x, y, scale=1.0, turn=0.0, fade=1.0):
    """Paste a picture with its middle at x, y."""
    if scale <= .02: return
    if abs(scale - 1) > .002: im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.BILINEAR)
    if turn: im = im.rotate(turn, Image.BICUBIC, expand=True)
    if fade < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * fade)))
    out.paste(im, (round(x - im.width / 2), round(y - im.height / 2)), im)


def rise(out, im, y, f, at, x=W / 2):
    """Words come up from behind an invisible line."""
    k = ramp(f, at, at + 9); hide = round((1 - k) * im.height)
    if hide < im.height:
        part = im.crop((0, 0, im.width, im.height - hide)); out.paste(part, (round(x - im.width / 2), round(y - im.height / 2) + hide), part)


def load(name):
    im = Image.open(os.path.join(PHOTOS, name)); im.load()
    return im


def tile(spec, w, h, rim=0, round_=26):
    """A photo with round corners. "box" chooses the part of the photo to show."""
    spec = {"photo": spec} if isinstance(spec, str) else spec
    key = ("tile", json.dumps(spec, sort_keys=True), w, h, rim, round_)
    if key not in SPRITES:
        im = load(spec["photo"]); l, t, r, b = spec.get("box", (0, 0, 1, 1))
        if im.mode == "RGBA": bg = Image.new("RGB", im.size, "#CFE8FF"); bg.paste(im, (0, 0), im); im = bg
        im = im.crop((int(l * im.width), int(t * im.height), int(r * im.width), int(b * im.height)))
        im = ImageOps.fit(im, (w - 2 * rim, h - 2 * rim), Image.LANCZOS, centering=(.5, .5 if "box" in spec else .35))
        big = Image.new("L", (w * 2, h * 2), 0); ImageDraw.Draw(big).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), min(round_, h // 2, w // 2) * 2, fill=255)
        out = Image.new("RGB", (w, h), CREAM); out.paste(im, (rim, rim)); out.putalpha(big.resize((w, h), Image.LANCZOS))
        SPRITES[key] = out
    return SPRITES[key]


def find_person(im, spec):
    """Google's small selfie segmentation model, run by OpenCV: look at the whole photo, then again close up. The box chooses between people."""
    if cv2 is None: return None
    try:
        if "net" not in KIT: KIT["net"] = cv2.dnn.readNetFromTFLite(np.frombuffer(kit()["person_finder"], "uint8"))
    except Exception as e:
        KIT["net"] = None; KIT["why"] = str(e)[:120]
    net = KIT["net"]
    if net is None: return None
    small = im.convert("RGB"); small.thumbnail((640, 640)); a = np.asarray(small); h, w = a.shape[:2]
    def look(b):
        net.setInput(cv2.dnn.blobFromImage(b, 1 / 255, (256, 256)))
        return cv2.resize(net.forward().reshape(256, 256), b.shape[1::-1])
    n, lab, st, _ = cv2.connectedComponentsWithStats((look(a) > .5).astype("uint8"), 8)
    if n < 2: return None
    x0, y0, x1, y1 = (int(v * q) for v, q in zip(spec.get("box", (0, 0, 1, 1)), (w, h, w, h)))
    inside = np.bincount(lab[y0:y1, x0:x1].ravel(), minlength=n); inside[0] = 0
    if not inside.any(): return None
    best = int(inside.argmax())
    if st[best, 4] < h * w * .02: return None
    l, t, bw, bh = st[best, :4]; px, py = int(bw * .15) + 8, int(bh * .15) + 8
    l, t, r, b = max(0, l - px), max(0, t - py), min(w, l + bw + px), min(h, t + bh + py)
    near = np.zeros((h, w), bool); near[t:b, l:r] = look(a[t:b, l:r].copy()) > .5
    k = max(9, int(min(bw, bh) * .12)) | 1
    m = near & (cv2.dilate((lab == best).astype("uint8"), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype("uint8"), 8)
    if n < 2: return None
    m = lab == 1 + int(st[1:, 4].argmax())
    n, lab, st, _ = cv2.connectedComponentsWithStats((~m).astype("uint8"), 4)
    for i in range(1, n):
        if st[i, 4] < m.size * .004: m |= lab == i
    m = Image.fromarray((m * 255).astype("uint8")).resize(im.size, Image.BICUBIC)
    return m.filter(ImageFilter.GaussianBlur(4)).point(lambda v: max(0, min(255, (v - 120) * 8)))


def figure(spec, height, width):
    """A person cut out of a photo, or a photo card if there is nobody to cut out. Returns the picture and how it was made."""
    spec = {"photo": spec} if isinstance(spec, str) else spec
    key = ("figure", json.dumps(spec, sort_keys=True), height, width)
    if key in SPRITES: return SPRITES[key]
    im, mask, how = load(spec["photo"]), None, "photo card, as the plan says"
    if spec.get("cut") != "card":
        if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 40: mask, how = im.getchannel("A"), "own transparency"
        else:
            mk = json.dumps(spec, sort_keys=True)
            if mk not in MASKS: MASKS[mk] = find_person(im, spec)
            mask = MASKS[mk]; how = "cut out" if mask else "NO PERSON FOUND, so it is a photo card"
    if mask is None:
        w = min(round(width * .75), round(height * .75)); art = tile(spec, w, round(w / .75), 14)
    else:
        box = mask.point(lambda v: 255 * (v > 127)).getbbox(); art = im.convert("RGB").crop(box); art.putalpha(mask.crop(box))
        s = min(height / art.height, width / art.width); art = art.resize((max(1, round(art.width * s)), max(1, round(art.height * s))), Image.LANCZOS)
    p = 40; big = Image.new("RGBA", (art.width + 2 * p, art.height + p), (0, 0, 0, 0))  # room for a shadow at the sides and top only
    dark = Image.new("L", big.size, 0); dark.paste(art.getchannel("A").point(lambda v: int(v * .3)), (p, p + 10))
    big.putalpha(dark.filter(ImageFilter.GaussianBlur(14))); big.alpha_composite(art, (p, p))
    SPRITES[key] = (big, how)
    return SPRITES[key]


def stand(out, spec, x, floor, height, width, f, at, side="up"):
    im = figure(spec, height, width)[0]; o = 1 - back(f, at, at + 11)
    if f >= at: put(out, im, x + (o * 1100 if side == "right" else 0), floor - im.height / 2 + (o * 1300 if side == "up" else math.sin(f / 14) * 3 + 3))


MEDAL = []


def medal(ribbon):
    im = Image.new("RGBA", (300, 570), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(84, 0), (138, 288), (162, 288), (216, 0)], fill=ribbon); d.ellipse((18, 258, 282, 522), fill="#FFCF3F", outline=INK, width=18)
    d.polygon([(150 + r * math.sin(i * math.pi / 5), 392 - r * math.cos(i * math.pi / 5)) for i in range(10) for r in ((84, 36)[i % 2],)], fill=INK)
    return im.resize((100, 190), Image.LANCZOS)


# ---------- numbers that roll ----------
def split(v):
    m = re.fullmatch(r"(\D*)(\d[\d,]*(?:\.\d+)?|\d+(?::\d\d){1,2})(\D*)", str(v).strip())
    if not m: return None
    n = m[2]
    if ":" in n:
        s = 0
        for q in n.split(":"): s = s * 60 + int(q)
        return m[1], float(s), m[3], n.count(":"), 0, False
    return m[1], float(n.replace(",", "")), m[3], 0, len(n.split(".")[1]) if "." in n else 0, "," in n


def between(a, b, k):
    p, q = split(a), split(b)
    if k <= 0 or not p or not q or p[3] != q[3]: return str(a) if k < .5 else str(b)
    if k >= 1: return str(b)
    v = p[1] + (q[1] - p[1]) * k
    if p[3] == 0: return q[0] + format(v, f"{',' if p[5] or q[5] else ''}.{max(p[4], q[4])}f") + q[2]
    v = round(v); t = f"{v // 3600}:{v // 60 % 60:02d}:{v % 60:02d}" if p[3] == 2 else f"{v // 60}:{v % 60:02d}"
    return q[0] + t + q[2]


def upto(total, k):
    return between("0", str(total), k) if split(total) else str(total)


# ---------- scenes: each one draws itself at frame f ----------
def photos_of(sc):
    return sc.get("photos") or []


def beats(sc):
    n = len(sc.get("items", [])) or len(photos_of(sc))
    return {"opening": 5, "count": 6, "places": 3 + max(3, n), "pile": math.ceil(n * 11 / BEAT) + 3, "person": 6, "change": 7,
            "grid": math.ceil((n * 3 + 24) / BEAT) + (5 if sc.get("highlight") else 1) + 1, "plain": 5, "ending": 8}[sc["type"]]


def draw(sc, f, plan):
    kind = sc["type"]; num, word, chip, chipword = LOOK[sc["colour"]]
    out = Image.new("RGB", (W, H), PAPER[sc["colour"]]); d = ImageDraw.Draw(out)
    if kind == "opening":
        rise(out, words(sc["title"], 70, word), 268, f + 9, 0)
        a, b = str(plan["year"] - 1), str(plan["year"]); k = ramp(f, 8, 24); size = 500
        same = os.path.commonprefix([a, b]); fnt = font("big", size); x = (W - fnt.getlength(b)) / 2; l, t, r, low = fnt.getbbox(b); tall = low - t + 30
        d.text((x, 350 - t), same, font=fnt, fill=num)
        roll = Image.new("RGB", (int(fnt.getlength(b[len(same):])) + 30, low - t + 6), PAPER[sc["colour"]]); q = ImageDraw.Draw(roll)
        q.text((0, 2 - t - k * tall), a[len(same):], font=fnt, fill=num); q.text((0, 2 - t + (1 - k) * tall), b[len(same):], font=fnt, fill=num)
        out.paste(roll, (int(x + fnt.getlength(same)), 348))
        stand(out, plan["cover"], W / 2, H, 1010, 940, f + 20, 0)
    elif kind == "count":
        ph = photos_of(sc)[:24]; cols = 4 if len(ph) > 12 else 3 if len(ph) > 6 else 2; rows = -(-len(ph) // cols) if ph else 1
        tw, th = (W - 48 - 10 * (cols - 1)) // cols, (H - 48 - 10 * (rows - 1)) // rows
        for i, p in enumerate(ph):
            at = i * 40 / len(ph)
            if f >= at: put(out, tile(p, tw, th, 0, 18), 24 + tw / 2 + i % cols * (tw + 10), 24 + th / 2 + i // cols * (th + 10), back(f, at, at + 7))
        if ph: out.paste(Image.new("RGB", out.size, PAPER[sc["colour"]]), (0, 0), Image.new("L", out.size, int(168 * ramp(f, 0, 20))))
        put(out, words(upto(sc["number"], ramp(f, 2, 58)), 620, num, "big", 1000), W / 2, 860, punch(f, 56, .08))
        rise(out, words(sc["label"], 84, word), 1240, f, 14)
        if sc.get("note"): rise(out, words(sc["note"], 58, num), 1350, f, 30)
    elif kind == "places":
        it = sc["items"]; n = len(it); gap = BEAT; total = sc.get("number", n); i = max(0, min(n - 1, (f - 8) // gap))
        put(out, words(upto(total, (i + 1) / n), 640, num, "big", 960), W / 2, 500, punch(f, 8 + i * gap))
        rise(out, words(sc["label"], 84, word), 870, f, 4)
        cols = 1 if n == 1 else 2; rows = -(-n // cols); tw = 980 if cols == 1 else 480; th = min(640 if rows == 1 else 320, (660 - 20 * (rows - 1)) // rows)
        for j, p in enumerate(it):
            at = 8 + j * gap
            if f < at: continue
            x, y = (W / 2 if cols == 1 or (j == n - 1 and n % 2) else 290 + j % 2 * 500), 950 + th / 2 + j // cols * (th + 20)
            put(out, tile({k: v for k, v in p.items() if k != "tag"}, tw, th), x, y, back(f, at, at + 7))
            if p.get("tag") and f >= at + 4: t = words(p["tag"], 40, chipword, "small", tw - 40, chip); put(out, t, x - tw / 2 + 18 + t.width / 2, y + th / 2 - 18 - t.height / 2)
    elif kind == "pile":
        it = sc["items"]; n = len(it); i = max(0, min(n - 1, f // 11)); total = sc.get("number", n)
        put(out, words(upto(total, (i + 1) / n), 680, num, "big", 420), 280, 560, punch(f, i * 11))
        for j, p in enumerate(it[:i + 1]):
            card = tile({k: v for k, v in p.items() if k != "tag"}, 500, 670, 12); turn = (4, -3, 5, -4, 2, -5, 4, -2)[j % 8]
            if p.get("tag"):
                card = card.copy(); t = words(p["tag"], 44, chipword, "small", 440, chip); card.paste(t, (32, 670 - 36 - t.height), t)
            if j >= i - 3: put(out, card, 765, 560, back(f, j * 11, j * 11 + 6), turn)
        rise(out, words(sc["label"], 140, word), 1060, f, 6)
        if not MEDAL: MEDAL.extend((medal(INK), medal("#5A3DF0")))
        step = min(116, 960 / n)
        for j in range(i + 1): put(out, MEDAL[j % 2], W / 2 + (j - (n - 1) / 2) * step, 1290 - (1 - back(f, j * 11, j * 11 + 7)) * 500, min(1, step / 104))
    elif kind in ("person", "ending"):
        floor, base = (1290, INK) if kind == "ending" else (1230, num)
        on = LIME if base == INK else CREAM if base == "#5A3DF0" else INK
        if len(str(sc.get("number", 1))) == 1:
            put(out, words(sc.get("number", 1), 760, num, "big", 440), 270, 660, back(f, 0, 9))
            stand(out, sc["photo"], 690, floor + 6, 960, 700, f, 5, "right")
        else:  # a longer number goes on top, so nobody stands in front of it
            put(out, words(sc["number"], 330, num, "big", 960), W / 2, 370, back(f, 0, 9))
            stand(out, sc["photo"], W / 2, floor + 6, floor - 560, 900, f, 5, "right")
        d.rectangle((0, floor, W, H), fill=base)
        rise(out, words(sc["label"], 116, on), floor + 105, f, 10)
        if sc.get("note"): rise(out, words(sc["note"], 76 if kind == "ending" else 62, CREAM if base == INK else on), floor + 230, f, 46 if kind == "ending" else 26)
    elif kind == "change":
        k = ramp(f, 34, 62) if f < 62 else 1; a, b = sc["before"], sc["after"]; done = k >= 1
        rise(out, words(sc["label"], 100, word), 290, f, 2)
        put(out, words(between(a["value"], b["value"], k), 330, chip if done else num, "big", 980), W / 2, 580, punch(f, 62))
        rise(out, words((b if k > .5 else a).get("tag", ""), 70, word), 800, f, 0 if k > .5 else 6)
        if sc.get("photo"): stand(out, sc["photo"], W / 2, H, 830, 900, f, 4)
        if sc.get("result"): rise(out, words(sc["result"], 84, chipword, "small", 960, chip), 950, f, 64)
    elif kind == "grid":
        ph = photos_of(sc)[:20]; n = len(ph); hi = sc.get("highlight") or []; turn_at = n * 3 + 24; flip = hi and f >= turn_at
        cols = 4 if n > 6 else 3 if n > 4 else 2; rows = -(-n // cols); tw = (W - 80 - 20 * (cols - 1)) // cols; th = min(tw, (800 - 16 * (rows - 1)) // rows)
        for j, p in enumerate(ph):
            on = (p if isinstance(p, str) else p["photo"]) in hi; at = 3 + j * 3
            if f >= at: put(out, tile(p, tw, th, 0, 400 if on and flip else 22), 40 + tw / 2 + (j % cols + (cols - n % cols) / 2 * (n % cols > 0 and j >= n - n % cols)) * (tw + 20), 770 + th / 2 + j // cols * (th + 16), back(f, at, at + 7), 0, 1 if on or not flip else 1 - .84 * ramp(f, turn_at, turn_at + 10))
        total = sc.get("number", n)
        if flip: put(out, words(sc.get("highlight_number", len(hi)), 400, chip, "big", 960), W / 2, 420, punch(f, turn_at))
        else: put(out, words(upto(total, min(1, (f + 3) / 3 / n)), 400, num, "big", 960), W / 2, 420)
        rise(out, words(sc["highlight_label"] if flip else sc["label"], 80, word), 690, f, turn_at if flip else 6)
    else:  # plain: one quiet number
        put(out, words(sc["number"], 800, CREAM if sc["colour"] == "ink" else num, "big", 960), W / 2, 760, ramp(f, 0, 14))
        rise(out, words(sc["label"], 92, word), 1270, f, 10)
        if sc.get("note"): rise(out, words(sc["note"], 62, num), 1385, f, 32)
    return out


class Show:
    def __init__(self, plan):
        self.plan, y = plan, plan["year"]
        end = {"number": 1, "label": "very happy me", "note": f"See you in {y + 1}", "photo": plan["cover"], **(plan.get("ending") or {})}
        self.scenes = [{"type": "opening", "colour": "lime", "title": plan["title"]}, *plan["scenes"], {**end, "type": "ending", "colour": "lime"}]
        self.start = [0]
        for sc in self.scenes: self.start.append(self.start[-1] + beats(sc) * BEAT)
        self.total = self.start.pop()

    def frame(self, n):
        i = max(j for j, s in enumerate(self.start) if n >= s - (4 if j else 0))
        out = draw(self.scenes[i], n - self.start[i], self.plan); w = min(1, max(0, (n - self.start[i] + 4) / 11)) ** 2
        if i and w < 1:  # the new colour wipes over the old one
            mask = Image.new("L", (W // 2, H // 2), 0); d = ImageDraw.Draw(mask); r = w * 1250
            if i % 2: d.ellipse((270 - r / 2, 384 - r / 2, 270 + r / 2, 384 + r / 2), fill=255)
            else: d.rectangle((0, H / 2 * (1 - w), W, H), fill=255)
            old = draw(self.scenes[i - 1], n - self.start[i - 1], self.plan); old.paste(out, (0, 0), mask.resize((W, H))); out = old
        return out


# ---------- sound: written here, no samples ----------
def music(show, path):
    sr, beat = 44100, BEAT / FPS; y = np.zeros((int(sr * show.total / FPS), 2)); rng = np.random.default_rng(26)
    T = lambda s: np.arange(int(sr * s)) / sr
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def add(b, sig, g, pan=0.0):
        i = max(0, round(b * beat * sr)); n = min(len(sig), len(y) - i); a = (pan + 1) * math.pi / 4
        if n > 0: y[i:i + n] += sig[:n, None] * g * 1.41 * np.array([math.cos(a), math.sin(a)])
    def hiss(s, decay, low=60):
        n = rng.standard_normal(len(T(s))); return (n - np.convolve(n, np.ones(low) / low, "same")) * np.exp(-T(s) * decay)
    def bass(m, s):
        t = T(s); return np.tanh(2.2 * np.sin(2 * np.pi * hz(m) * t)) * np.minimum(1, t * 200) * np.minimum(1, (s - t) * 30)
    def saw(m, s):
        t = T(s); return sum(np.sin(2 * np.pi * hz(m) * k * t * (1 + .003 * q)) / k * np.exp(-t * k * .7) for k in range(1, 8) for q in (-1, 0, 1)) * np.minimum(1, t * 200) * np.minimum(1, (s - t) * 30)
    def bell(m, s=.8):
        t = T(s); return (np.sin(2 * np.pi * hz(m) * t) + .5 * np.sin(2 * np.pi * hz(m) * 2.76 * t) * np.exp(-t * 5)) * np.exp(-t * 4.5)
    t = T(.4); kick = np.tanh(1.9 * np.sin(2 * np.pi * (46 * t + 110 * (1 - np.exp(-t * 40)) / 40)) * np.exp(-t * 8.5))
    t = T(.12); thud = np.sin(2 * np.pi * 98 * t) * np.exp(-t * 36)
    t = T(.4); whoosh = np.convolve(rng.standard_normal(len(t)), np.ones(22) / 22, "same") * np.sin(np.pi * t / t[-1]) ** 2 * 3
    clap, hat, ohat, tick = hiss(.16, 28, 30) * .7, hiss(.045, 105, 10), hiss(.2, 18, 10), hiss(.03, 160, 30)
    start = [s // BEAT for s in show.start]; total = show.total // BEAT; stop = total - 2
    quiet = {b for s, sc in zip(start, show.scenes) if sc["type"] == "plain" for b in range(s, s + 5)}
    chords = [(45, (57, 60, 64)), (41, (57, 60, 65)), (48, (55, 60, 64)), (43, (55, 59, 62))]
    for b in range(stop):
        if b in quiet: continue
        root, tri = chords[b // 4 % 4]; add(b, kick, .62)
        for o in ((0, .75) if b % 2 == 0 else (.5,)):
            for k, m in enumerate(tri): add(b + o, saw(m, .16), .038, (k - 1) * .5)
        if b < 5: continue
        add(b + .5, bass(root - 12, .16), .30); add(b + .75, bass(root - 12, .16), .18); add(b + .5, ohat, .10, -.2)
        if b % 2: add(b, clap, .34)
        for q in range(4):
            add(b + q / 4, hat, .06, .3)
            if b >= 17: add(b + q / 4, bell(tri[(b + q) % 3] + 12, .18), .05, .4 if q % 2 else -.4)
    for m in (45, 57, 60, 64, 69, 76): add(stop, saw(m, 1.0), .05)
    add(stop, kick, .7); add(1.2, thud, .6)
    scale = [72, 74, 76, 79, 81, 84, 86, 88, 91, 93]
    for s, sc in zip(start, show.scenes):
        if s: add(s - .5, whoosh, .22, .3); add(s, thud, .5)
        at = lambda f: s + f / BEAT
        kind = sc["type"]
        if kind == "count":
            for i in range(24): add(at(i * 2), tick, .22, rng.uniform(-.5, .5))
            add(at(56), bell(84), .16)
        elif kind == "places":
            for i in range(len(sc["items"])): add(at(8 + i * BEAT), bell(scale[min(9, i + 1)]), .16)
        elif kind == "pile":
            for i in range(len(sc["items"])): add(at(i * 11 + 4), bell(scale[min(9, i)]), .2)
        elif kind == "change":
            for i in range(14): add(at(34 + i * 2), tick, .26)
            add(at(62), bell(88, 1.2), .22); add(at(62), bell(84, 1.2), .15)
        elif kind == "grid":
            n = len(photos_of(sc)[:20])
            for i in range(n): add(at(3 + i * 3), tick, .24, rng.uniform(-.5, .5))
            if sc.get("highlight"): add(at(n * 3 + 24), bell(84), .2)
        elif kind == "plain":
            add(s, thud, .8); add(s, bass(33, 1.4), .3)
            for q in range(4): add(s + 1.5 + q * .75, tick, .18)
    y = np.tanh(y * 1.15); y[-int(sr * .7):] *= np.linspace(1, 0, int(sr * .7))[:, None]
    y *= .62 / max(1e-6, abs(y).max())
    with wave.open(path, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y * 32767).astype("<i2").tobytes())


# ---------- commands ----------
def ffmpeg():
    p = shutil.which("ffmpeg")
    if p: return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def entries(plan):
    """Every photo entry in the plan, with the name of its scene."""
    yield "cover", plan.get("cover")
    for i, sc in enumerate(plan["scenes"]):
        for e in sc.get("items", []) + sc.get("photos", []) + ([sc["photo"]] if sc.get("photo") else []): yield f"scene {i + 1} ({sc.get('type')})", e
    if (plan.get("ending") or {}).get("photo"): yield "ending", plan["ending"]["photo"]


def read_plan():
    try:
        plan = json.load(open(os.path.join(HOME, "plan.json"), encoding="utf-8"))
    except FileNotFoundError:
        sys.exit("There is no plan.json next to recap.py yet.")
    except ValueError as e:
        sys.exit(f"plan.json is not valid JSON: {e}")
    bad, names = [], set(os.listdir(PHOTOS))
    if not isinstance(plan.get("year"), int): bad.append("year must be a number such as 2026")
    if not plan.get("scenes"): sys.exit("plan.json needs fixing:\n- scenes is empty")
    plan["title"] = plan.get("title") or f"{plan.get('name') or 'My'}{chr(39) + 's' if plan.get('name') else ''} year in numbers"
    need = {"count": ("number", "label"), "places": ("label", "items"), "pile": ("label", "items"), "person": ("number", "label", "photo"), "change": ("label", "before", "after"), "grid": ("label", "photos"), "plain": ("number", "label")}
    last = "lime"
    for i, sc in enumerate(plan["scenes"]):
        tag, kind = f"scene {i + 1} ({sc.get('type')})", sc.get("type")
        if kind not in need: bad.append(f"{tag}: type must be one of {', '.join(need)}"); continue
        bad += [f"{tag}: {k} is missing" for k in need[kind] if sc.get(k) in (None, "", [])]
        if sc.get("items") and len(sc["items"]) > (6 if kind == "places" else 10): bad.append(f"{tag}: at most {6 if kind == 'places' else 10} items")
        if kind == "grid" and not 2 <= len(photos_of(sc)) <= 20: bad.append(f"{tag}: needs 2 to 20 photos")
        if kind == "grid" and sc.get("highlight") and not sc.get("highlight_label"): bad.append(f"{tag}: highlight_label is missing")
        if kind == "grid" and set(sc.get("highlight", [])) - {p if isinstance(p, str) else p.get("photo") for p in photos_of(sc)}: bad.append(f"{tag}: highlight has a photo that is not in photos")
        if kind == "change" and any(not isinstance(sc.get(k), dict) or "value" not in sc[k] for k in ("before", "after")): bad.append(f"{tag}: before and after each need a value")
        sc["items"] = [{"photo": e} if isinstance(e, str) else e for e in sc.get("items", [])]
        if sc.get("colour") and sc["colour"] not in PAPER: bad.append(f"{tag}: colour must be one of {', '.join(PAPER)}")
        want = sc.get("colour") or TYPES[kind]  # never the same colour twice in a row
        sc["colour"] = want if want != last and want in PAPER else next(c for c in ("sky", "coral", "violet", "cream", "pink", "ink") if c != last)
        last = sc["colour"]
    if last == "lime": bad.append("the last scene cannot be lime, because the ending is lime")
    for tag, e in entries(plan):
        e = {"photo": e} if isinstance(e, str) else e or {}
        if e.get("photo") not in names: bad.append(f"{tag}: no photo called {e.get('photo')}")
        b = e.get("box", (0, 0, 1, 1))
        if len(b) != 4 or not (0 <= b[0] < b[2] <= 1 and 0 <= b[1] < b[3] <= 1): bad.append(f"{tag}: a box must be [left, top, right, bottom] between 0 and 1")
    limits = {"title": 34, "label": 24, "highlight_label": 24, "note": 32, "result": 24, "tag": 16}
    def check(o, where):
        for k, v in o.items() if isinstance(o, dict) else ((where, q) for q in o) if isinstance(o, list) else ():
            if isinstance(v, (dict, list)): check(v, k)
            elif k in limits or k in ("number", "value", "highlight_number"):
                if len(str(v)) > limits.get(k, 12): bad.append(f"{k} is too long (at most {limits.get(k, 12)} characters): {v}")
                odd = sorted({c for c in str(v) if ord(c) not in GLYPHS and not (c == '₹' and k not in limits)})
                if odd: bad.append(f"{k} has characters the font does not have ({' '.join(odd)}): {v}")
    GLYPHS = {*range(0x20, 0x7f), *range(0xa0, 0x180), 0x2013, 0x2014, 0x2018, 0x2019, 0x201c, 0x201d, 0x2026, 0x20ac, 0x2212}
    check(plan, "")
    if bad: sys.exit("plan.json needs fixing:\n- " + "\n- ".join(bad))
    return plan


def stamp_of(plan):
    """Changes with the plan or the program, so old pictures are never mixed with new ones."""
    return "%08x" % zlib.crc32(json.dumps(plan, sort_keys=True).encode() + open(os.path.abspath(__file__), "rb").read())


def sheet(tiles, path, cols, size, ruler=False):
    rows = -(-len(tiles) // cols); out = Image.new("RGB", (cols * (size[0] + 12), rows * (size[1] + 44)), "#777777"); d = ImageDraw.Draw(out)
    for i, (label, im) in enumerate(tiles):
        x, y = i % cols * (size[0] + 12) + 6, i // cols * (size[1] + 44) + 38
        im = im.copy(); im.thumbnail(size); out.paste(im.convert("RGB"), (x, y), im if im.mode == "RGBA" else None)
        if ruler:  # thin lines every tenth, to help read positions between 0 and 1
            for k in range(1, 10):
                u, v = x + im.width * k // 10, y + im.height * k // 10
                d.line((u, y, u, y + im.height), fill="#FFE600"); d.line((x, v, x + im.width, v), fill="#FFE600")
                for q in ((u + 2, y), (x + 2, v + 1)): d.text(q, f".{k}", font=font("small", 15), fill="#FFE600", stroke_width=2, stroke_fill="black")
        d.text((x, y - 32), label, font=font("small", 20), fill="white")
    out.save(path, quality=88); print("Look at", path)


def unpack():
    for z in glob.glob(os.path.join(HOME, "*.zip")):
        with zipfile.ZipFile(z) as f:
            for n in f.namelist():
                if n.endswith("/") or "__MACOSX" in n or os.path.basename(n).startswith("."): continue
                yield "_".join(n.replace("\\", "/").split("/")[-2:]), io.BytesIO(f.read(n))  # folder + file name
    mine = ("photos.jpg", "stills.jpg")
    for p in glob.glob(os.path.join(HOME, "*")) + glob.glob(os.path.join(HOME, "photos", "**", "*"), recursive=True):
        if os.path.isfile(p) and p.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".heic")) and not (os.path.dirname(p) == HOME and os.path.basename(p) in mine):
            yield "_".join(os.path.relpath(p, os.path.join(HOME, "photos") if os.path.dirname(p) != HOME else HOME).split(os.sep)[-2:]), p


def main():
    cmd, t0 = sys.argv[1] if len(sys.argv) > 1 else "check", time.time()
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    late = lambda: time.time() - t0 > limit
    for d in (WORK, FRAMES, PHOTOS): os.makedirs(d, exist_ok=True)
    if cmd == "check":
        kit(); find_person(Image.new("RGB", (64, 64)), {})
        print("Kit file: found | OpenCV:", cv2 is not None, "| person finder:", bool(KIT.get("net")), KIT.get("why", ""), "| ffmpeg:", ffmpeg() or "none")
    elif cmd == "photos":
        found, bad = [], []
        try:
            import pillow_heif; pillow_heif.register_heif_opener()
        except ImportError:
            pass
        for name, src in sorted(unpack(), key=lambda q: q[0]):
            try:
                im = ImageOps.exif_transpose(Image.open(src)); im.load()
            except Exception:
                bad.append(name); continue
            alpha = "A" in im.getbands() or "transparency" in im.info; im = im.convert("RGBA" if alpha else "RGB"); im.thumbnail((1600, 1600))
            stem = os.path.splitext(name)[0].replace(" ", "_"); name, k = stem + (".png" if alpha else ".jpg"), 2
            while name in [n for n, _ in found]: name = f"{stem}_{k}" + (".png" if alpha else ".jpg"); k += 1
            clean = Image.new(im.mode, im.size); clean.paste(im); clean.save(os.path.join(PHOTOS, name), quality=93)  # leaves location data behind
            im.thumbnail((620, 620)); found.append((name, im))
        if found: sheet(found, os.path.join(HOME, "photos.jpg"), 4, (460, 520), True)
        print(len(found), "photos:", ", ".join(n for n, _ in found) or "none. Put them next to recap.py, as pictures or in a zip file")
        if bad: print("COULD NOT OPEN (ask for JPG or PNG copies):", ", ".join(bad))
    elif cmd == "stills":
        plan = read_plan(); show, tiles = Show(plan), []; stamp = stamp_of(plan)
        for i, sc in enumerate(show.scenes):
            n = beats(sc) * BEAT
            for t in (n // 5, n // 2, n - 6):
                p = os.path.join(WORK, f"still_{stamp}_{i}_{t}.png")
                if not os.path.exists(p):
                    if late(): print(f"{len(tiles)} of {3 * len(show.scenes)} stills. NOT FINISHED: run the same command again."); return
                    im = draw(sc, t, plan); im.thumbnail((324, 576)); im.save(p + ".tmp", "PNG"); os.replace(p + ".tmp", p)
                tiles.append((f"{i} {sc['type']}", Image.open(p)))
        sheet(tiles, os.path.join(HOME, "stills.jpg"), 6, (324, 576))
        for where, e in [("cover", plan["cover"])] + [(f"scene {i} ({s['type']})", s["photo"]) for i, s in enumerate(show.scenes) if s.get("photo")]: print(where, "->", figure(e, 960, 700)[1])
        print(f"The video will be {show.total / FPS:.1f} seconds long.")
    elif cmd == "render":
        plan = read_plan(); show = Show(plan); stamp, mark = stamp_of(plan), os.path.join(FRAMES, "plan.txt")
        if not os.path.exists(mark) or open(mark, encoding="utf-8").read() != stamp:  # the plan changed, so start the frames again
            for p in glob.glob(FRAMES + "/*.jpg"): os.remove(p)
            open(mark, "w", encoding="utf-8").write(stamp)
        name = lambda n: os.path.join(FRAMES, f"{n:05d}.jpg")
        for n in range(show.total):
            if os.path.exists(name(n)): continue
            if late(): print(f"{n} of {show.total} frames. NOT FINISHED: run the same command again."); return
            show.frame(n).save(name(n) + ".tmp", "JPEG", quality=93, subsampling=0); os.replace(name(n) + ".tmp", name(n))
        if time.time() - t0 > limit * .5: print("All frames are drawn. NOT FINISHED: run the same command once more to join them."); return
        wav, out = os.path.join(WORK, "music.wav"), os.path.join(HOME, "recap.mp4"); music(show, wav); exe = ffmpeg()
        used = {e if isinstance(e, str) else e["photo"] for _, e in entries(plan)}
        print(len(used), "photos used:", ", ".join(sorted(used)), "| not used:", ", ".join(sorted(set(os.listdir(PHOTOS)) - used)) or "none")
        if exe:
            for codec in (["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M"], ["-c:v", "mpeg4", "-b:v", "8M"]):
                r = subprocess.run([exe, "-y", "-v", "error", "-framerate", str(FPS), "-i", FRAMES + "/%05d.jpg", "-i", wav, *codec, "-vf", "scale=out_range=tv,format=yuv420p", "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], capture_output=True, text=True)
                if r.returncode == 0: break
            else: sys.exit("ffmpeg failed: " + r.stderr[-400:])
            print(f"DONE: {out}, {show.total / FPS:.1f} s, {os.path.getsize(out) / 1e6:.1f} MB, with music")
        elif cv2 is not None:
            v = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
            for n in range(show.total): v.write(cv2.imread(name(n)))
            v.release(); shutil.copy(wav, os.path.join(HOME, "music.wav"))
            print(f"DONE WITHOUT SOUND: {out}. There is no ffmpeg here, so the music is a separate file, music.wav")
        else: sys.exit("This computer has neither ffmpeg nor OpenCV, so it cannot save a video.")
    else: sys.exit(__doc__)


if __name__ == "__main__":
    main()
