"""Retro game recap by WPAccess. Works offline with Pillow and NumPy; OpenCV cuts people out and ffmpeg saves the video.

  python recap.py check            what this computer has
  python recap.py photos           unpack photos and make photos.jpg, a numbered sheet
  python recap.py stills           check plan.json and make stills.jpg, three stills of every level
  python recap.py render [SECONDS] draw frames for at most SECONDS (default 30). Run again until it prints DONE

Every command stops by itself after about 30 seconds. If it prints NOT FINISHED, run the same command again.
"""
import base64, glob, io, json, math, os, shutil, subprocess, sys, time, unicodedata, wave, zipfile, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
try:
    import cv2
    cv2.setNumThreads(2)
except ImportError:
    cv2 = None

W, H, FPS, BEAT, ZOOM = 270, 480, 30, 10, 4  # a small screen, made 4 times bigger at the end, so every pixel is a real square
HOME = os.path.dirname(os.path.abspath(__file__))
WORK, FRAMES, PHOTOS = (os.path.join(HOME, d) for d in ("work", "work/frames", "work/photos"))
DARK, WHITE, GOLD, PINK, GREEN, RED, BLUE = "#160B33", "#FFFFFF", "#FFD23F", "#FF6FA5", "#4CC15A", "#FF4D5E", "#6FC7FF"
KIT, SPRITES, MASKS = {}, {}, {}


# ---------- the kit file: it carries the person finder ----------
def kit():
    if not KIT:
        for d in (HOME, os.path.dirname(HOME), os.getcwd(), "/mnt/data", "/mnt/user-data/uploads"):
            for p in sorted(glob.glob(os.path.join(d, "recap-game*.json"))):
                try:
                    KIT["person_finder"] = base64.b64decode(json.load(open(p, encoding="utf-8"))["person_finder"]); return KIT
                except (ValueError, KeyError):
                    continue
        sys.exit("I cannot find recap-game.json. Put it next to recap.py or in the folder above it.")
    return KIT


# ---------- letters: 5 by 7 squares, one base-32 digit for each row ----------
FONT = dict(zip("ABCDEFGHIJKLNOPQRSTUVXYZ0123456789", """ehhvhhh uhhuhhu ehggghe uhhhhhu vgguggv vgguggg ehgnhhe hhhvhhh e44444e 72222ic hikokih ggggggv hhpljhh ehhhhhe uhhuggg
ehhhlid uhhukih fgge11u v444444 hhhhhhe hhhhha4 hha4ahh hha4444 v1248gv ehjlphe 4c4444e eh1248v v2421he 26aiv22 vgu11he 68guhhe v124888 ehhehhe ehhf12c""".split()))
FONT.update({" ": "0000000", ".": "00000cc", ",": "0000c48", "!": "4444404", "?": "eh12404", ":": "0cc0cc0", ";": "0cc0c48", "'": "c480000", '"': "aaa0000", "-": "000v000", "+": "044v440",
             "/": "01248g0", "(": "2488842", ")": "8422248", "%": "op248j3", "&": "cik8lid", "=": "00v0v00", "*": "04lel40", "#": "aavavaa", "$": "4fke5u4", "\u20ac": "69s8s96", "\u00a3": "698s88v"})
WIDE = {"M": (65, 99, 85, 73, 65, 65, 65), "W": (65, 65, 65, 73, 85, 99, 65)}
MARKS = {"\u0301": "24", "\u0300": "84", "\u0302": "4a", "\u0303": "dm", "\u0308": "0h", "\u030a": "ea", "\u030c": "a4", "\u0306": "a4", "\u0304": "0e", "\u0307": "04", "\u030b": "9i", "\u0327": "", "\u0328": ""}
SWAP = {"\u2019": "'", "\u2018": "'", "\u201c": '"', "\u201d": '"', "\u2013": "-", "\u2014": "-", "\u00d8": "O", "\u0141": "L", "\u0110": "D", "\u0131": "I", "\u00c6": "AE", "\u0152": "OE", "\u2026": "...", "\u00a0": " "}


def plain(text):
    return unicodedata.normalize("NFD", "".join(SWAP.get(c, c) for c in str(text).upper()))


def odd(text):
    return sorted({c for c in plain(text) if c not in FONT and c not in WIDE and c not in MARKS})


def span(text, k):
    return sum((9 if c in WIDE else 5 if c == " " else 8) for c in plain(text) if c not in MARKS) * k - k


def text(im, s, x, y, k=2, colour=WHITE, shadow=True, middle=True):
    """Letters k squares thick. x is the middle, or the left side. y is the top."""
    key = ("text", str(s), k, colour, shadow)
    if key not in SPRITES:
        grid = np.zeros((14, span(s, 1) + 3), bool); at = last = 0
        for c in plain(s):
            if c in MARKS: rows, wide, top, left = [int(r, 32) for r in MARKS[c]], 5, 0, last
            elif c in WIDE: rows, wide, top, left = WIDE[c], 7, 3, at
            elif c in FONT: rows, wide, top, left = [int(r, 32) for r in FONT[c]], 5, 3, at
            else: continue
            for j, r in enumerate(rows):
                for i in range(wide):
                    if r >> (wide - 1 - i) & 1: grid[top + j, left + i:left + i + 2] = True  # every stroke is two squares wide
            if c not in MARKS: last, at = at, at + (9 if c in WIDE else 5 if c == " " else 8)
        big = Image.fromarray((np.kron(grid, np.ones((k, k))) * 255).astype("uint8")); out = Image.new("RGBA", (big.width + k, big.height + k))
        if shadow: out.paste(DARK, (k, k), big)
        out.paste(colour, (0, 0), big); SPRITES[key] = out
    t = SPRITES[key]; im.paste(t, (round(x - span(s, k) / 2) if middle else round(x), round(y) - 3 * k), t)


def fit(s, ks=(3, 2, 1), wide=250):
    return next((k for k in ks if span(s, k) <= wide), 1)


def lines(s, k=2, wide=250):
    """Words shared over lines, so every line fits."""
    out = [""]
    for w in str(s).split():
        t = (out[-1] + " " + w).strip()
        if span(t, k) <= wide or not out[-1]: out[-1] = t
        else: out.append(w)
    return out


def title(im, s, y=78):
    ls = lines(s)
    for i, l in enumerate(ls): text(im, l, W / 2, y + i * 20, fit(l, (2, 1)), GOLD if i and i == len(ls) - 1 else WHITE)


# ---------- little pictures written as letters ----------
PAL = {"k": DARK, "w": "#FFF1D6", "W": WHITE, "r": RED, "R": "#E0567A", "p": "#FF8FA8", "y": GOLD, "Y": "#FFF6C2", "o": "#C98A12", "b": "#4D7BFF", "B": "#2A3F9E", "g": GREEN, "G": "#2F8F45", "d": "#DCB98A", "s": "#9AA3B8", "S": "#5B6478", "n": "#8A4B2C"}
ART = {
    "medal": ".rr..bb.|..rrbb..|..rrbb..|..yyyy..|.yYYyyo.|.yYyyyo.|.yyyyoo.|..oooo..", "star": "...yy...|...yy...|yyyYYyyy|.yyYYyy.|..yyyy..|..yyyy..|.yyooyy.|.oo..oo.",
    "heart": ".rr..rr.|rWrrrrrr|rWrrrrrr|rrrrrrrr|.rrrrrr.|..rrrr..|...rr...", "coin": "..yyyy..|.yYYyyo.|yYyooyyo|yYyooyyo|yYyooyyo|yyyooyyo|.yyyyoo.|..oooo..",
    "book": "bbbbbbb.|bBBBBBbW|bByyyBbW|bBBBBBbW|bBBBBBbW|bBBBBBbW|bbbbbbbW|.WWWWWWW", "note": "...ggggg|...g...g|...g...g|...g...g|.ggg.ggg|gggggggg|.gg..gg.",
    "sofa": ".kkkkkkkkkkkk.|kRRRRRRRRRRRRk|kRRRRRRRRRRRRk|kRRRRRRRRRRRRk|kkRppppppppRkk|kRkppppppppkRk|kRkkkkkkkkkkRk|kRRRRRRRRRRRRk|kkkkkkkkkkkkkk|.kk........kk.",
    "alarm": ".kk......kk.|krrk.kk.krrk|krrkkkkkkrrk|.kkrrrrrrkk.|.krWWkWWWrk.|krWWWkWWWWrk|krWWWkkkWWrk|krWWWWWWWWrk|.krWWWWWWrk.|..krrrrrrk..|.kkkkkkkkkk.|kk........kk",
    "laptop": ".kkkkkkkkkkkk.|.kSSSSSSSSSSk.|.kSbbbbbbbbSk.|.kSbWWWWbbbSk.|.kSbbbbbbbbSk.|.kSbWWWWWWbSk.|.kSSSSSSSSSSk.|kkkkkkkkkkkkkk|kssssssssssssk|kkkkkkkkkkkkkk",
    "cactus": "....kkkk....|...kggGGk...|...kggGGk.kk|kk.kggGGkkgk|kgkkggGGkkgk|kgkkggGGkggk|kggkggGGggk.|.kgggggGkk..|..kkggGGk...|...kggGGk...|...kggGGk...|...kkkkkk...",
    "rain": "...kkkkk....|..kssssskk..|.ksssssssskk|kssssssssssk|kSSSSSSSSSSk|.kkkkkkkkkk.|..b..b..b...|.b..b..b..b.|..b..b..b...|.b..b..b..b.",
    "dumpling": "..........kkkk..........|.......kkkwwwwkkk.......|.....kkwwdwwdwwdwkk.....|....kwwdwwdwwdwwdwwk....|...kwwdwwwdwwdwwwdwwk...|..kwwwwwwwwwwwwwwwwwwk..|.kwwwwwwwwwwwwwwwwwwwwk.|.kwwwwwwwwwwwwwwwwwwwwk.|kwwwwwwwwwwwwwwwwwwwwwwk|kwwwwwwwwwwwwwwwwwwwwwwk|kwwwwwwwwwwwwwwwwwwwwwwk|kwpppwwwwwwwwwwwwwwpppwk|kdpppwwwwwwwwwwwwwwpppdk|.kddwwwwwwwwwwwwwwwwddk.|..kkddddddddddddddddkk..|....kkkkkkkkkkkkkkkk....",
    "face": "kkk........kkk|.kkkk....kkkk.|...kkk..kkk...|..krk....krk..|..kkk....kkk..|..............|....kkkkkk....|...kWkWWkWk...|...kkkkkkkk..."}
ICONS, BLOCKS = ("medal", "star", "heart", "coin", "book", "note"), ("sofa", "alarm", "laptop", "cactus", "rain")


def art(name, k):
    if ("art", name, k) not in SPRITES:
        rows = ART[name].split("|"); im = Image.new("RGBA", (max(map(len, rows)), len(rows)))
        for y, r in enumerate(rows):
            for x, c in enumerate(r):
                if c in PAL: im.putpixel((x, y), tuple(int(PAL[c][i:i + 2], 16) for i in (1, 3, 5)) + (255,))
        SPRITES["art", name, k] = im.resize((im.width * k, im.height * k), Image.NEAREST)
    return SPRITES["art", name, k]


def put(out, im, x, floor):
    """Paste a picture with its middle at x, standing on floor."""
    out.paste(im, (round(x - im.width / 2), round(floor) - im.height), im if im.mode == "RGBA" else None)


# ---------- photos ----------
def load(name):
    im = Image.open(os.path.join(PHOTOS, name)); im.load()
    return im


def few(im, colours, bright=1.08, strong=1.2):
    """Fewer colours, stronger ones."""
    im = ImageEnhance.Contrast(ImageEnhance.Color(im.convert("RGB")).enhance(strong)).enhance(1.12)
    return ImageEnhance.Brightness(im).enhance(bright).quantize(colours, dither=Image.Dither.NONE).convert("RGB")


def snap(spec, w, h, k=1, colours=40):
    """A photo as pixel art. "box" chooses the part of the photo to show."""
    spec = {"photo": spec} if isinstance(spec, str) else spec
    key = ("snap", spec["photo"], tuple(spec.get("box", ())), w, h, k)
    if key not in SPRITES:
        im = load(spec["photo"]); l, t, r, b = spec.get("box", (0, 0, 1, 1))
        if im.mode == "RGBA": bg = Image.new("RGB", im.size, "#CFE8FF"); bg.paste(im, (0, 0), im); im = bg
        im = im.crop((int(l * im.width), int(t * im.height), max(int(l * im.width) + 1, int(r * im.width)), max(int(t * im.height) + 1, int(b * im.height))))
        im = few(ImageOps.fit(im, (w // k, h // k), Image.BOX, centering=(.5, .5 if "box" in spec else .38)), colours, 1.05, 1.35)
        SPRITES[key] = im.resize((w, h), Image.NEAREST)
    return SPRITES[key]


def framed(spec, w, h, rim=3, k=1):
    out = Image.new("RGB", (w, h), DARK); out.paste(WHITE, (1, 1, w - 1, h - 1)); out.paste(snap(spec, w - 2 * rim, h - 2 * rim, k), (rim, rim))
    return out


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


def person(spec):
    """Someone cut out of a photo, or a photo card if there is nobody to cut out: the picture, whether the photo cuts the body off below, and how it was made."""
    spec = {"photo": spec} if isinstance(spec, str) else spec
    key = ("person", json.dumps(spec, sort_keys=True))
    if key in SPRITES: return SPRITES[key]
    im, mask, how = load(spec["photo"]), None, "photo card, as the plan says"
    if spec.get("cut") != "card":
        if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 40: mask, how = im.getchannel("A"), "own transparency"
        else:
            mk = json.dumps(spec, sort_keys=True)
            if mk not in MASKS: MASKS[mk] = find_person(im, spec)
            mask = MASKS[mk]; how = "cut out" if mask else "NO PERSON FOUND, so it is a photo card"
    if mask is None:
        w = 300; pic = Image.new("RGBA", (w, 380), WHITE); pic.paste(snap({k: v for k, v in spec.items() if k != "cut"}, w - 40, 340), (20, 20)); short = True
    else:
        box = mask.point(lambda v: 255 * (v > 127)).getbbox(); pic = im.convert("RGB").crop(box); pic.putalpha(mask.crop(box))
        low = np.asarray(mask.crop((box[0], im.height - max(2, im.height // 100), box[2], im.height))) > 127
        short = bool(low.any(0).mean() > .25)
    SPRITES[key] = (pic, short, how + (", with drawn legs when running" if short else ""))
    return SPRITES[key]


def hero(spec, tall, legs=None, white=False):
    """The player, tall squares high on the small screen. legs: None shows only the photo, 0 to 2 add a drawn step if the photo has no legs."""
    key = ("hero", json.dumps(spec, sort_keys=True), tall, legs, white)
    if key in SPRITES: return SPRITES[key]
    pic, short, _ = person(spec); t = tall // 2; walk = legs is not None and short; body = t - t // 5 if walk else t
    s = min(body / pic.height, (120 if not walk else body * 1.05) / pic.width); size = max(1, round(pic.width * s)), max(1, round(pic.height * s))
    small = pic.resize(size, Image.BOX); im = few(small, 22); im.putalpha(small.getchannel("A").point(lambda v: 255 * (v > 120)))
    foot = t // 5 if walk else 0; out = Image.new("RGBA", (max(im.width, 2 * foot + 6) + 2, im.height + foot + 3)); mid = out.width // 2
    if foot:
        d = ImageDraw.Draw(out); y = im.height; h = foot
        for q, lift in ((-1, (0, h // 3, 0)[legs]), (1, (h // 3, 0, 0)[legs])):
            x = mid + q * max(3, t // 11); w = max(1, t // 26); step = (q * 2, -q * 2, 0)[legs]
            d.rectangle((x - w + step // 2, y - 1, x + w + step // 2, y + h - lift - 1), fill="#2B3A67"); d.rectangle((x - w + step, y + h - lift - 1, x + w + step + 2, y + h - lift + 1), fill="#F5F5F5")
    out.alpha_composite(im, (mid - im.width // 2, 1))
    a = np.array(out); m = a[..., 3] > 0; edge = np.zeros_like(m)
    for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)): edge |= np.roll(m, (dy, dx), (0, 1))
    a[edge & ~m] = (22, 11, 51, 255)
    out = Image.fromarray(a); SPRITES[key] = out.resize((out.width * 2, out.height * 2), Image.NEAREST)
    return SPRITES[key]


def monster(spec):
    """The boss: the drawn dumpling, or any photo in a circle. Both get an angry face."""
    key = ("boss", json.dumps(spec, sort_keys=True))
    if key not in SPRITES:
        if spec == "dumpling": im = art("dumpling", 6).copy(); im.alpha_composite(art("face", 6), (30, 36))
        else:
            im = Image.new("RGBA", (132, 132)); m = Image.new("L", (33, 33), 0); ImageDraw.Draw(m).ellipse((0, 0, 32, 32), fill=255); im.paste(DARK, (0, 0), m.resize((132, 132), Image.NEAREST))
            m = Image.new("L", (31, 31), 0); ImageDraw.Draw(m).ellipse((0, 0, 30, 30), fill=255); im.paste(snap(spec, 124, 124, 2), (4, 4), m.resize((124, 124), Image.NEAREST)); im.alpha_composite(art("face", 6), (24, 34))
        SPRITES[key] = im
    return SPRITES[key]


# ---------- backgrounds ----------
SKY = {"day": ("#6FC7FF", "#7D8FD6", "#3AA86F", "#8A4B2C", "#5E2F1B", GREEN), "night": ("#2B1A78", "#4B35B8", "#2F9E6B", "#4A2A5E", "#2E1840", "#3E8F6B"),
       "snow": ("#BFE6FF", "#8FA9D6", "#E8F4FF", "#7C93B8", "#56698C", WHITE), "desert": ("#FFC27A", "#E58A55", "#D9A441", "#B8672F", "#8A4520", "#F0CF7A"), "city": ("#FF9E8A", "#8A5AA8", "#5A3D85", "#4A4A5C", "#33333F", "#8C8CA0")}
GROUND = 345


def tri(v, p):
    return abs(v % p - p / 2) / (p / 2)


def land(place, off):
    sky, far, near, soil, seam, top = SKY[place]; out = Image.new("RGB", (W, H), sky); d = ImageDraw.Draw(out)
    for i in range(4):
        x = round((i * 95 - off * .2) % 380 - 60) // 3 * 3; y = 118 + i % 3 * 30; c = sky if place == "night" else WHITE
        if place == "night": d.rectangle((x + 60, y - 60, x + 62, y - 58), fill=WHITE); d.rectangle((x + 20, y - 20, x + 21, y - 19), fill=WHITE)
        else: d.rectangle((x, y, x + 51, y + 11), fill=c); d.rectangle((x + 12, y - 9, x + 39, y), fill=c)
    for base, amp, p, c, q in ((66, 108, 26, far, off * .06), (14, 64, 17, near, off * .13)):
        for i in range(47):
            v = i + int(q)
            if place == "city": n = v // 5; h = base + (n * 37 % 11) / 11 * amp
            else: h = base + amp * (.7 * tri(v, p) + .3 * tri(v, p * .37))
            h = int(h) // 6 * 6; d.rectangle((i * 6, GROUND - h, i * 6 + 5, GROUND), fill=c)
            if place in ("day", "snow", "night") and c == far and h > base + amp * .62: d.rectangle((i * 6, GROUND - h, i * 6 + 5, GROUND - h + int((h - base - amp * .5) * .6) // 3 * 3), fill=WHITE)
            if place == "city" and v % 5 in (1, 3):
                for y in range(GROUND - h + 9, GROUND - 6, 15): d.rectangle((i * 6 + 1, y, i * 6 + 4, y + 5), fill=GOLD if (v * 7 + y // 15) % 3 else seam)
    d.rectangle((0, GROUND, W, H), fill=soil); o = int(off)
    for y in range(GROUND + 12, H, 24): d.rectangle((0, y, W, y + 2), fill=seam)
    for j, y in enumerate(range(GROUND + 12, H, 24)):
        for x in range(-(o + j % 2 * 18) % 36 - 36, W, 36): d.rectangle((x, y, x + 2, y + 23), fill=seam)
    d.rectangle((0, GROUND, W, GROUND + 11), fill=top)
    for x in range(-o % 18 - 18, W, 18): d.rectangle((x, GROUND + 6, x + 5, GROUND + 11), fill=seam if place != "snow" else "#CFE3F5")
    return out


def stripes(a, b, step=24, slant=False):
    key = ("stripes", a, b, step, slant)
    if key not in SPRITES:
        y, x = np.mgrid[:H, :W]; m = ((x + y * slant) // step % 2 == 0) if not slant else ((x // 3 + y // 3) * 3 // step % 2 == 0)
        out = Image.new("RGB", (W, H), a); out.paste(b, (0, 0), Image.fromarray((m * 255).astype("uint8"))); SPRITES[key] = out
    return SPRITES[key].copy()


# ---------- levels: when things happen, used by the pictures and by the sound ----------
JUMPS, PICK = (50, 100, 150), (32, 76, 86, 126, 136, 176, 186)
HITS, FALL, BRAG = (60, 105, 150), 195, 215


def catches(sc): return [40 + i * 18 for i in range(len(sc["photos"]))]
def prizes(sc): return [26 + i * (10 if sc["number"] > 6 else 14) for i in range(sc["number"])]
def stops(sc): return [i * 60 for i in range(len(sc["items"]))]
def rows(sc): return [34 + i * 18 for i in range(len(sc["stats"]))]
def bye(sc): return (rows(sc) or [30])[-1] + 24


def length(sc):
    n = {"opening": 80, "run": 200, "boss": 280}.get(sc["type"]) or {"catch": lambda: catches(sc)[-1] + 45, "trophies": lambda: prizes(sc)[-1] + 60, "map": lambda: stops(sc)[-1] + 75, "ending": lambda: bye(sc) + 85}[sc["type"]]()
    return -(-n // 40) * 40  # whole bars of music


def points(sc, f):
    kind = sc["type"]
    if kind == "run": return 100 * sum(f >= t for t in PICK)
    if kind == "catch": return 500 * sum(f >= t for t in catches(sc))
    if kind == "boss": return 1000 * sum(f >= t for t in HITS)
    if kind == "trophies": return 800 * sum(f >= t for t in prizes(sc))
    if kind == "map": return 600 * sum(f >= t + 14 for t in stops(sc))
    return 0


def hud(out, sc, f):
    d = ImageDraw.Draw(out, "RGBA"); d.rectangle((0, 47, W, 73), fill=(22, 11, 51, 150))
    text(out, sc["who"], 12, 51, fit(sc["who"], (1,)), WHITE, True, False); text(out, f"{sc['score'] + points(sc, f):06d}", 12, 62, 1, GOLD, True, False)
    text(out, f"LEVEL {sc['level']}", 196, 51, 1, WHITE, True, False)
    for i in range(3): out.paste(art("heart", 1), (197 + i * 12, 62), art("heart", 1))


def draw(sc, f):
    kind, me = sc["type"], sc["hero"]; step = f // 4 % 2; hop = -3 if step else 0
    if kind == "opening":
        out = land("night", f * 4); text(out, sc["text"], W / 2, 92, fit(sc["text"], (4, 3, 2)), GOLD); text(out, sc["who"], W / 2, 130, fit(sc["who"], (4, 3, 2)), WHITE)
        text(out, sc["year"], W / 2, 170, 3, PINK); put(out, hero(me, 136, step), W / 2, GROUND + 4 + hop)
        if f % 24 < 16 or f > 64: text(out, "PRESS START", W / 2, 371, 2, WHITE if f <= 64 else GOLD)
    elif kind == "run":
        off = f * 4; out = land(sc["place"], off); d = ImageDraw.Draw(out)
        for i, s in enumerate(sc["signs"]):
            x = 176 + i * 104 - f * 2 * max(1, (len(sc["signs"]) * 104 + 20) / 400)
            if -60 < x < W + 60:
                d.rectangle((x - 3, 220, x + 3, GROUND), fill="#5E2F1B"); put(out, framed(s, 92, 84), x, 238)
                if s.get("tag"): w = span(s["tag"], 1) + 12; d.rectangle((x - w / 2, 143, x + w / 2, 157), fill=DARK); text(out, s["tag"], x, 147, 1, GOLD, False)
        for t in JUMPS: put(out, art(sc["obstacle"], 4), 76 + (t + 12 - f) * 4, GROUND + 4)
        for t in PICK:
            if f < t: put(out, art(sc["collect"], 3), 76 + (t - f) * 4, 292 - (3 if f % 16 < 8 else 0))
            elif f < t + 16: text(out, "+100", 112, 244 - (f - t) * 2, 1, GOLD)
        t = next((t for t in JUMPS if t <= f < t + 24), None); u = (f - t) / 24 if t is not None else 0
        if t is None:
            for i in range(2): x = 48 - (f * 2 + i * 12) % 26; d.rectangle((x, GROUND - 8, x + 5, GROUND - 3), fill="#E8D9B0")
        put(out, hero(me, 108, step if t is None else 0), 76, GROUND + 4 + (hop if t is None else -4 * u * (1 - u) * 92)); title(out, sc["text"]); hud(out, sc, f)
    elif kind == "catch":
        out = stripes("#5A1F4E", "#6D2A5F"); d = ImageDraw.Draw(out); ts = catches(sc); got = sum(f >= t for t in ts); gulp = any(t <= f < t + 5 for t in ts)
        put(out, hero(me, 176), 112 - 3 * gulp, 348 + 6 * gulp); d.rectangle((0, 339, W, H), fill="#B9743C"); d.rectangle((0, 339, W, 345), fill="#E2A35A")
        for t, p in list(zip(ts, sc["photos"]))[::-1]:
            u = (f - t + 34) / 34
            if 0 <= u < 1: s = int(76 * (1 - max(0, u - .72) * 2.4)) // 4 * 4; put(out, framed(p, s, s, 3), 300 - u * 185, 292 - math.sin(u * math.pi) * 62 - u * 38 - (76 - s) / 2)
        text(out, f"{sc['word']} X{got}", W / 2, 362, 3 if span(f"{sc['word']} X99", 3) < 250 else 2, GOLD if gulp else WHITE); title(out, sc["text"]); hud(out, sc, f)
    elif kind == "boss" and f < FALL:
        out = Image.new("RGB", (W, H), "#1B1030"); d = ImageDraw.Draw(out); d.rectangle((0, 305, W, H), fill="#3A2466")
        for y in range(311, H, 18): d.rectangle((0, y, W, y + 2), fill="#4B3185")
        n = sum(f >= t for t in HITS); now = next(((t, m) for t, m in zip(HITS, sc["moves"]) if t <= f < t + 45), None); hurt = bool(now) and f < now[0] + 8
        im = monster(sc["boss"]).copy()
        for i in range(n): q = Image.new("L", (12, 12), 0); ImageDraw.Draw(q).ellipse((0, 0, 11, 11), fill=255); im.paste((0, 0, 0, 0), (im.width - (26, 34, 18)[i], (10, 48, 84)[i] * im.height // 132), q.resize((48, 48), Image.NEAREST))
        if hurt: im.paste(WHITE, (0, 0), im.getchannel("A").point(lambda v: int(v * .6)))
        put(out, im, 176 + max(0, 30 - f) * 7 + hurt * (-4 if f % 4 < 2 else 4), 268 + round(math.sin(f / 7) * 4) // 2 * 2)
        go = max(0, 1 - abs(f - now[0] - 2) / 9) if now else 0; put(out, hero(me, 108, 2), 58 + go * 46, 330 - go * 34)
        s = "BOSS: " + sc["name"]; text(out, s, W / 2, 82, fit(s, (2, 1)), WHITE); d.rectangle((14, 104, 256, 120), fill=WHITE); d.rectangle((17, 107, 253, 117), fill=DARK)
        d.rectangle((17, 107, 17 + 236 * (1, .66, .33, .04)[n], 117), fill=RED if n > 1 else GREEN); d.rectangle((10, 342, 260, 392), fill=WHITE); d.rectangle((13, 345, 257, 389), fill=DARK)
        if now: text(out, f"{sc['who']} USED", W / 2, 351, 1); text(out, now[1], W / 2, 367, fit(now[1], (2, 1), 232), GOLD)
        else: text(out, sc["line"], W / 2, 361, fit(sc["line"], (2, 1), 232))
        hud(out, sc, f)
    elif kind == "boss":
        out = Image.new("RGB", (W, H), DARK); y = 268 + (f - FALL) ** 2 * .7
        if y < 620: put(out, monster(sc["boss"]), W / 2 + (3 if f % 4 < 2 else -3), y)
        text(out, "YOU WIN", W / 2, 100, 4, GOLD)
        if f >= BRAG:
            ls = lines(sc["win"])
            for i, l in enumerate(ls): text(out, l, W / 2, 215 + i * 22, 2)
        hud(out, sc, f)
    elif kind == "trophies":
        out = stripes("#1C5D99", "#2369AB", 12, True); ts = prizes(sc); n = sum(f >= t for t in ts); total = sc["number"]
        put(out, hero(me, 208), W / 2, H + 2); text(out, sc["label"], W / 2, 82, fit(sc["label"], (2, 1)), GOLD); text(out, n, W / 2, 106, 5)
        cols = total if total <= 5 else -(-total // 2); wide = min(50, 246 // cols)
        for i in range(n):
            r = i // cols; inrow = min(cols, total - r * cols); k = min(4, wide // 9); put(out, art(sc["icon"], k + (f < ts[i] + 4)), W / 2 + (i % cols - (inrow - 1) / 2) * wide, 186 + r * 42 + k * 2)
        hud(out, sc, f)
    elif kind == "map":
        out = stripes("#1F7A63", "#23876E", 18, True); d = ImageDraw.Draw(out); it, ts = sc["items"], stops(sc); n = len(it); i = min(n - 1, f // 60); u = min(1, (f - ts[i]) / 14)
        xs = [35 + 200 * j / max(1, n - 1) for j in range(n)]; ys = [340 + (0, 12)[j % 2] for j in range(n)]; p = max(0, i - 1); x, y = xs[p] + (xs[i] - xs[p]) * u, ys[p] + (ys[i] - ys[p]) * u
        for j in range(n - 1):
            for q in range(1, 6): a = xs[j] + (xs[j + 1] - xs[j]) * q / 6; b = ys[j] + (ys[j + 1] - ys[j]) * q / 6; d.rectangle((a - 2, b - 2, a + 1, b + 1), fill=GOLD if j < i else "#0F4A3C")
        for j in range(n): d.rectangle((xs[j] - 9, ys[j] - 5, xs[j] + 9, ys[j] + 5), fill=DARK); d.rectangle((xs[j] - 7, ys[j] - 3, xs[j] + 7, ys[j] + 3), fill=GOLD if j < i or (j == i and u == 1) else RED)
        show = it[i] if u == 1 or i == 0 else it[p]; pop = 6 if u == 1 and f < ts[i] + 18 and i else 0; d.rectangle((25, 107 - pop, 245, 257 - pop), fill=DARK); out.paste(framed(show, 214, 146, 4), (28, 109 - pop))
        if show.get("tag"): w = span(show["tag"], 2) + 18; d.rectangle((W / 2 - w / 2, 243 - pop, W / 2 + w / 2, 265 - pop), fill=RED); text(out, show["tag"], W / 2, 247 - pop, 2, WHITE, False)
        put(out, hero(me, 66, step if u < 1 else 2), x, y + 2 + (hop if u < 1 else 0)); text(out, sc["text"], W / 2, 82, fit(sc["text"], (2, 1))); text(out, f"{i + (u == 1 or i == 0)}/{n}", W / 2, 372, 2, GOLD); hud(out, sc, f)
    else:  # ending
        out = Image.new("RGB", (W, H), "#2B1A78"); d = ImageDraw.Draw(out)
        for i in range(30): x, y = i * 43 % W // 3 * 3, (i * 78 + f * 2) % 500 // 3 * 3 - 10; d.rectangle((x, y, x + 5, y + 5), fill=(GOLD, PINK, GREEN, BLUE)[i % 4])
        put(out, hero(me, 186), W / 2, H + 2)
        for i, l in enumerate(lines(sc["text"], 4)): text(out, l, W / 2, 58 + i * 36, fit(l, (4, 3, 2)), GOLD)
        y = 62 + 36 * len(lines(sc["text"], 4))
        for i, (a, b) in enumerate(sc["stats"]):
            if f >= rows(sc)[i]: k = fit(f"{a}  {b}", (2, 1), 236); text(out, a, 18, y + 8 + i * 22, k, WHITE, True, False); text(out, b, 252 - span(b, k), y + 8 + i * 22, k, GOLD, True, False)
        if f >= bye(sc): text(out, sc["note"], W / 2, y + 16 + 22 * len(sc["stats"]), fit(sc["note"], (2, 1)), PINK)
    return out


class Show:
    def __init__(self, plan):
        self.plan, y, who = plan, plan["year"], plan["name"]; end = plan.get("ending") or {}
        self.scenes = [{"type": "opening", "text": plan.get("title") or "SUPER", "year": y}, *plan["scenes"],
                       {"type": "ending", "text": end.get("text") or "YEAR CLEAR!", "stats": end.get("stats") or [], "note": end.get("note") or f"SEE YOU IN {y + 1}", **({"photo": end["photo"]} if end.get("photo") else {})}]
        self.start, score = [], 0; at = 0
        for i, sc in enumerate(self.scenes):
            sc.update(who=who, level=i, score=score, hero=sc.get("photo") or plan["cover"]); self.start.append(at); at += length(sc); score += points(sc, 9999)
        self.total = at

    def frame(self, n):
        i = max(j for j, s in enumerate(self.start) if n >= s); f = n - self.start[i]; out = draw(self.scenes[i], f); left = length(self.scenes[i]) - 1 - f
        k = (f + 1) / 7 if i and f < 6 else (left + 1) / 7 if i < len(self.scenes) - 1 and left < 6 else 1
        if k < 1:  # an old console curtain between levels
            keep = Image.new("L", (W // 6, H // 6), 0); ImageDraw.Draw(keep).ellipse((22.5 - 47 * k, 40 - 47 * k, 22.5 + 47 * k, 40 + 47 * k), fill=255); full = Image.new("RGB", (W, H), DARK); full.paste(out, (0, 0), keep.resize((W, H), Image.NEAREST)); out = full
        return out


# ---------- sound: written here, no samples ----------
def music(show, path):
    sr = 44100; y = np.zeros((int(sr * show.total / FPS), 2)); rng = np.random.default_rng(8); T = lambda s: np.arange(int(sr * s)) / sr; hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    def add(f, sig, g, pan=0.0):
        i = max(0, round(f / FPS * sr)); n = min(len(sig), len(y) - i); a = (pan + 1) * math.pi / 4
        if n > 0: y[i:i + n] += sig[:n, None] * g * 1.41 * np.array([math.cos(a), math.sin(a)])
    def beep(m, s, duty=.5, decay=4.0):
        t = T(s); return np.where(hz(m) * t % 1 < duty, 1.0, -1.0) * np.exp(-t * decay) * np.minimum(1, (s - t) * 80)
    def slide(a, b, s):
        t = T(s); return np.where(np.cumsum(np.linspace(hz(a), hz(b), len(t))) / sr % 1 < .5, 1.0, -1.0) * np.minimum(1, (s - t) * 60)
    def noise(s, decay, hold=1): n = len(T(s)); return np.repeat(rng.uniform(-1, 1, n // hold + 1), hold)[:n] * np.exp(-T(s) * decay)
    chords = [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)]; tune = [76, 0, 79, 76, 84, 0, 83, 79, 76, 79, 81, 0, 79, 77, 74, 0]
    b = 0
    for at, sc in zip(show.start, show.scenes):
        kind, size = sc["type"], length(sc)
        for f in range(0, size, BEAT):
            b += 1; low = -5 if kind == "boss" else 0
            if (kind == "boss" and f >= FALL - 4) or (kind == "ending" and f >= size - 40): continue
            c = chords[f // 40 % 4]
            for q in range(4): add(at + f + q * BEAT / 4, beep(c[q % 3] + low, .07, .25, 14), .05, .3)
            add(at + f, beep(c[0] - 24 + low, .14, .5, 5), .14); add(at + f + BEAT / 2, beep(c[0] - 12 + low, .1, .5, 8), .10)
            m = tune[(f // BEAT + (3 if low else 0) + (8 if kind in ("catch", "map") else 0)) % 16]
            if m: add(at + f, beep(m + low, .15, .5, 6), .085, -.2)
            add(at + f, noise(.05, 60, 2) if f // BEAT % 2 == 0 else noise(.1, 30), .10)
        coin = lambda f, up=0: (add(at + f, beep(83 + up, .06), .10), add(at + f + 2, beep(88 + up, .22), .10))
        if kind == "opening": add(64, slide(76, 88, .16), .13)
        if at: add(at - 4, slide(55, 67, .14), .06)
        if kind == "run":
            for t in JUMPS: add(at + t, slide(60, 79, .22), .10)
            for t in PICK: coin(t)
        elif kind == "catch":
            for i, t in enumerate(catches(sc)): add(at + t, beep(72 + i, .1), .13); add(at + t + 2, slide(60, 48, .06), .09)
        elif kind == "boss":
            for t in HITS: add(at + t, noise(.25, 14, 5), .22); add(at + t, slide(60, 36, .22), .13)
            add(at + FALL, slide(50, 26, .8), .14)
            for i, m in enumerate((72, 76, 79, 84)): add(at + BRAG + i * 4, beep(m, .2), .12)
        elif kind == "trophies":
            for i, t in enumerate(prizes(sc)): add(at + t, beep((72, 74, 76, 77, 79, 81, 83, 84, 86, 88, 89, 91)[i], .16), .13)
        elif kind == "map":
            for i, t in enumerate(stops(sc)): coin(t + 14 if i else 4, i)
        elif kind == "ending":
            for i, m in enumerate((72, 76, 79, 84, 79, 84, 88)): add(at + 4 + i * 4, beep(m, .2), .12)
            for t in rows(sc): add(at + t, beep(76, .06), .10)
            coin(bye(sc))
            for m in (60, 64, 67, 72): add(at + size - 40, beep(m, 1.0, .5, 2.5), .06)
    y = np.tanh(y * 1.1); y[-int(sr * .3):] *= np.linspace(1, 0, int(sr * .3))[:, None]; y *= .8 / max(1e-6, abs(y).max())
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
    """Every photo entry in the plan, with the name of its level."""
    yield "cover", plan.get("cover")
    for i, sc in enumerate(plan["scenes"]):
        own = [sc["boss"]] if sc.get("type") == "boss" and sc.get("boss") not in (None, "dumpling") else []
        for e in (sc.get("signs") or []) + (sc.get("photos") or []) + (sc.get("items") or []) + own + ([sc["photo"]] if sc.get("photo") else []): yield f"scene {i + 1} ({sc.get('type')})", e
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
    if not plan.get("name"): bad.append("name is missing")
    if not isinstance(plan.get("scenes"), list) or not plan["scenes"]: sys.exit("plan.json needs fixing:\n- scenes is empty")
    lists = [(f"scene {i + 1}", sc, k) for i, sc in enumerate(plan["scenes"]) if isinstance(sc, dict) for k in ("signs", "photos", "items", "moves")]
    bad += [f"scene {i + 1}: must be written between {{ and }}, with a type" for i, sc in enumerate(plan["scenes"]) if not isinstance(sc, dict)]
    bad += [f"{tag}: {k} must be a list, between [ and ]" for tag, sc, k in lists if sc.get(k) is not None and not isinstance(sc[k], list)]
    if plan.get("ending") is not None and not isinstance(plan["ending"], dict): bad.append("ending: must be written between { and }")
    if bad: sys.exit("plan.json needs fixing:\n- " + "\n- ".join(bad))
    need = {"run": ("text",), "catch": ("text", "photos"), "boss": ("name", "boss", "line", "moves", "win"), "trophies": ("label", "number"), "map": ("text", "items")}
    many = {"run": ("signs", 0, 5), "catch": ("photos", 3, 12), "map": ("items", 2, 6), "boss": ("moves", 3, 3)}
    def say(tag, key, value, most):
        if len(str(value)) > most: bad.append(f"{tag}: {key} is too long (at most {most} letters): {value}")
        if odd(value): bad.append(f"{tag}: {key} has characters the game letters do not have ({' '.join(odd(value))}): {value}")
    for i, sc in enumerate(plan["scenes"]):
        tag, kind = f"scene {i + 1} ({sc.get('type')})", sc.get("type")
        if kind not in need: bad.append(f"{tag}: type must be one of {', '.join(need)}"); continue
        bad += [f"{tag}: {k} is missing" for k in need[kind] if sc.get(k) in (None, "", [])]
        if kind in many:
            key, few_, most = many[kind]; sc[key] = sc.get(key) or []
            if not few_ <= len(sc[key]) <= most: bad.append(f"{tag}: needs " + (f"{most} {key}" if few_ == most else f"{few_} to {most} {key}"))
        for key in ("signs", "items"):
            if sc.get(key): sc[key] = [{"photo": e} if isinstance(e, str) else e for e in sc[key]]; [say(tag, "tag", e["tag"], 11 if key == "signs" else 14) for e in sc[key] if e.get("tag")]
        for key, most in (("text", 28), ("label", 24), ("name", 14), ("line", 26), ("win", 40), ("word", 8)):
            if sc.get(key): say(tag, key, sc[key], most)
        if kind == "boss": [say(tag, "move", m, 14) for m in sc["moves"]]
        if kind == "trophies" and not (isinstance(sc.get("number"), int) and 1 <= sc["number"] <= 12): bad.append(f"{tag}: number must be a whole number from 1 to 12")
        for key, ok, first in (("obstacle", BLOCKS, "sofa"), ("collect", ICONS, "star"), ("icon", ICONS, "medal"), ("place", tuple(SKY), "day")):
            sc[key] = sc.get(key) or first
            if sc[key] not in ok: bad.append(f"{tag}: {key} must be one of {', '.join(ok)}")
        sc["word"] = sc.get("word") or "YUM"
    end = plan.get("ending") or {}
    say("name", "name", plan.get("name") or "", 14); say("title", "title", plan.get("title") or "", 14); say("ending", "text", end.get("text") or "", 16); say("ending", "note", end.get("note") or "", 24)
    if len(end.get("stats") or []) > 4: bad.append("ending: at most 4 stats")
    for s in end.get("stats") or []:
        if not (isinstance(s, list) and len(s) == 2): bad.append('ending: each of the stats must look like ["BOOKS", 6]')
        else: say("ending", "stat", f"{s[0]} {s[1]}", 18)
    for tag, e in entries(plan):
        e = {"photo": e} if isinstance(e, str) else e if isinstance(e, dict) else {}
        if e.get("photo") not in names: bad.append(f"{tag}: no photo called {e.get('photo')}")
        b = e.get("box", (0, 0, 1, 1))
        if not isinstance(b, list) and "box" in e or len(b) != 4 or not all(isinstance(v, (int, float)) for v in b) or not (0 <= b[0] < b[2] <= 1 and 0 <= b[1] < b[3] <= 1): bad.append(f"{tag}: a box must be [left, top, right, bottom] between 0 and 1")
    if bad: sys.exit("plan.json needs fixing:\n- " + "\n- ".join(bad))
    return plan


def stamp_of(plan):
    """Changes with the plan or the program, so old pictures are never mixed with new ones."""
    return "%08x" % zlib.crc32(json.dumps(plan, sort_keys=True).encode() + open(os.path.abspath(__file__), "rb").read())


def sheet_font(size):
    try: return ImageFont.load_default(size)
    except TypeError: return ImageFont.load_default()  # an old Pillow has one size only


def sheet(tiles, path, cols, size, ruler=False):
    rows = -(-len(tiles) // cols); out = Image.new("RGB", (cols * (size[0] + 12), rows * (size[1] + 44)), "#777777"); d = ImageDraw.Draw(out)
    for i, (label, im) in enumerate(tiles):
        x, y = i % cols * (size[0] + 12) + 6, i // cols * (size[1] + 44) + 38
        im = im.copy(); im.thumbnail(size); out.paste(im.convert("RGB"), (x, y), im if im.mode == "RGBA" else None)
        if ruler:  # thin lines every tenth, to help read positions between 0 and 1
            for k in range(1, 10):
                u, v = x + im.width * k // 10, y + im.height * k // 10
                d.line((u, y, u, y + im.height), fill="#FFE600"); d.line((x, v, x + im.width, v), fill="#FFE600")
                for q in ((u + 2, y), (x + 2, v + 1)): d.text(q, f".{k}", font=sheet_font(15), fill="#FFE600", stroke_width=2, stroke_fill="black")
        d.text((x, y - 32), label, font=sheet_font(20), fill="white")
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
            n = length(sc)
            for t in (n // 5, n // 2, n - 12):
                p = os.path.join(WORK, f"still_{stamp}_{i}_{t}.png")
                if not os.path.exists(p):
                    if late(): print(f"{len(tiles)} of {3 * len(show.scenes)} stills. NOT FINISHED: run the same command again."); return
                    draw(sc, t).save(p + ".tmp", "PNG"); os.replace(p + ".tmp", p)
                tiles.append((f"{i} {sc['type']}", Image.open(p)))
        sheet(tiles, os.path.join(HOME, "stills.jpg"), 6, (W, H))
        for where, e in [("cover", plan["cover"])] + [(f"scene {i} ({s['type']})", s["photo"]) for i, s in enumerate(show.scenes) if s.get("photo")]: print(where, "->", person(e)[2])
        print(f"The video will be {show.total / FPS:.1f} seconds long.")
    elif cmd == "render":
        plan = read_plan(); stamp, mark = stamp_of(plan), os.path.join(FRAMES, "plan.txt"); show = Show(plan)
        if not os.path.exists(mark) or open(mark, encoding="utf-8").read() != stamp:  # the plan changed, so start the frames again
            for p in glob.glob(FRAMES + "/*.png"): os.remove(p)
            open(mark, "w", encoding="utf-8").write(stamp)
        name = lambda n: os.path.join(FRAMES, f"{n:05d}.png")
        for n in range(show.total):
            if os.path.exists(name(n)): continue
            if late(): print(f"{n} of {show.total} frames. NOT FINISHED: run the same command again."); return
            show.frame(n).save(name(n) + ".tmp", "PNG", compress_level=1); os.replace(name(n) + ".tmp", name(n))
        if time.time() - t0 > limit * .5: print("All frames are drawn. NOT FINISHED: run the same command once more to join them."); return
        wav, out = os.path.join(WORK, "music.wav"), os.path.join(HOME, "recap.mp4"); music(show, wav); exe = ffmpeg()
        used = {e if isinstance(e, str) else e["photo"] for _, e in entries(plan)}
        print(len(used), "photos used:", ", ".join(sorted(used)), "| not used:", ", ".join(sorted(set(os.listdir(PHOTOS)) - used)) or "none")
        if exe:
            for codec in (["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-maxrate", "8M", "-bufsize", "16M"], ["-c:v", "mpeg4", "-b:v", "8M"]):
                r = subprocess.run([exe, "-y", "-v", "error", "-framerate", str(FPS), "-i", FRAMES + "/%05d.png", "-i", wav, *codec, "-vf", f"scale={W * ZOOM}:{H * ZOOM}:flags=neighbor:out_range=tv,format=yuv420p", "-color_range", "tv", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out], capture_output=True, text=True)
                if r.returncode == 0: break
            else: sys.exit("ffmpeg failed: " + r.stderr[-400:])
            print(f"DONE: {out}, {show.total / FPS:.1f} s, {os.path.getsize(out) / 1e6:.1f} MB, with music")
        elif cv2 is not None:
            v = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W * ZOOM, H * ZOOM))
            for n in range(show.total): v.write(cv2.resize(cv2.imread(name(n)), (W * ZOOM, H * ZOOM), interpolation=cv2.INTER_NEAREST))
            v.release(); shutil.copy(wav, os.path.join(HOME, "music.wav"))
            print(f"DONE WITHOUT SOUND: {out}. There is no ffmpeg here, so the music is a separate file, music.wav")
        else: sys.exit("This computer has neither ffmpeg nor OpenCV, so it cannot save a video.")
    else: sys.exit(__doc__)


if __name__ == "__main__":
    main()

