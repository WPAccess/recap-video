"""Year-end recap video by WPAccess. Works offline with Pillow and NumPy; OpenCV cuts people out and ffmpeg saves the video.

  python recap.py check            what this computer has
  python recap.py photos           unpack photos and make photos.jpg, a numbered sheet
  python recap.py stills           check plan.json and make stills.jpg, three stills of every part
  python recap.py render [SECONDS] draw frames for at most SECONDS (default 30). Run again until it prints DONE

Every command stops by itself after about 30 seconds. If it prints NOT FINISHED, run the same command again.
"""
import base64, glob, io, json, math, os, random, shutil, subprocess, sys, time, wave, zipfile, zlib
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageEnhance, ImageFilter, ImageFont, ImageOps
try:
    import cv2
    cv2.setNumThreads(2)
except ImportError:
    cv2 = None

W, H, FPS, FRAMES_TOTAL = 1080, 1920, 30, 900
HOME = os.path.dirname(os.path.abspath(__file__))
WORK, FRAMES, PHOTOS = (os.path.join(HOME, d) for d in ("work", "work/frames", "work/photos"))
KIT, SPRITES, MASKS = {}, {}, {}


def kit():
    if not KIT:
        for d in (HOME, os.path.dirname(HOME), os.getcwd(), "/mnt/data", "/mnt/user-data/uploads"):
            for p in sorted(glob.glob(os.path.join(d, f"recap-{STYLE}*.json"))):
                try:
                    j = json.load(open(p, encoding="utf-8"))
                    KIT.update({n: base64.b64decode(v) for n, v in j["fonts"].items()}); KIT["person_finder"] = base64.b64decode(j["person_finder"]); return KIT
                except (ValueError, KeyError):
                    continue
        sys.exit(f"I cannot find recap-{STYLE}.json. Put it next to recap.py or in the folder above it.")
    return KIT


# ---------- movement ----------
def ramp(f, a, b):
    return min(1.0, max(0.0, (f - a) / max(1e-6, b - a)))


def ease(t):
    return 1 - (1 - t) ** 3


def back(t):
    t -= 1
    return 1 + 2.7 * t ** 3 + 1.7 * t ** 2


def rand(*key):
    return (zlib.crc32(repr(key).encode()) % 10007) / 10007


# ---------- words ----------
def font(name, size):
    key = ("font", name, int(size))
    if key not in SPRITES: SPRITES[key] = ImageFont.truetype(io.BytesIO(kit()[name]), int(size))
    return SPRITES[key]


def fit(s, name, size, maxw):
    while size > 16 and font(name, size).getlength(str(s)) > maxw: size = int(size * .93)
    return size


def words(s, name, size, fill="#000000", maxw=1000, stroke=0, stroke_fill="#000000"):
    """One line of text as a picture, shrunk until it fits."""
    s = str(s); size = fit(s, name, size, maxw - 2 * stroke)
    key = ("words", s, name, size, fill, stroke, stroke_fill)
    if key not in SPRITES:
        fo = font(name, size); l, t, r, b = fo.getbbox(s or " ", stroke_width=stroke)
        im = Image.new("RGBA", (max(1, int(r - l)) + 8, max(1, int(b - t)) + 8), (0, 0, 0, 0))
        ImageDraw.Draw(im).text((4 - l, 4 - t), s, font=fo, fill=fill, stroke_width=stroke, stroke_fill=stroke_fill); SPRITES[key] = im
    return SPRITES[key]


def wrap(s, name, size, maxw):
    out = [""]
    for w in str(s).split():
        t = (out[-1] + " " + w).strip()
        if font(name, size).getlength(t) <= maxw or not out[-1]: out[-1] = t
        else: out.append(w)
    return out


def block(out, s, name, size, x, y, maxw, fill, lines=2, gap=1.14, stroke=0, stroke_fill="#000000"):
    """Words over up to `lines` lines, middle at x, top at y. Returns the bottom."""
    while size > 20 and (len(wrap(s, name, size, maxw)) > lines or max(font(name, size).getlength(w) for w in str(s).split() or [" "]) > maxw): size = int(size * .93)
    for i, line in enumerate(wrap(s, name, size, maxw)):
        put(out, words(line, name, size, fill, maxw + 40, stroke, stroke_fill), x, y + i * size * gap + size / 2)
    return y + len(wrap(s, name, size, maxw)) * size * gap


def tag(s, name, size, fill, back_colour, pad=(26, 14), maxw=900, radius=0, border=0, border_colour="#111111"):
    """Words on a label."""
    key = ("tag", str(s), name, size, fill, back_colour, pad, maxw, radius, border, border_colour)
    if key not in SPRITES:
        t = words(s, name, size, fill, maxw - 2 * pad[0]); im = Image.new("RGBA", (t.width + 2 * pad[0], t.height + 2 * pad[1]), (0, 0, 0, 0))
        ImageDraw.Draw(im).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius, fill=back_colour, outline=border_colour if border else None, width=border)
        im.alpha_composite(t, pad); SPRITES[key] = im
    return SPRITES[key]


# ---------- pasting ----------
def put(out, im, x, y, scale=1.0, rot=0.0, alpha=1.0, shadow=0):
    """Paste a picture with its middle at x, y."""
    if alpha <= .004 or scale <= .02: return
    if scale != 1.0: im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.BILINEAR)
    if rot: im = im.convert("RGBA").rotate(rot, resample=Image.BICUBIC, expand=True)
    mask = im.getchannel("A") if im.mode == "RGBA" else None
    if alpha < 1: mask = (mask or Image.new("L", im.size, 255)).point(lambda v: int(v * alpha))
    at = (round(x - im.width / 2), round(y - im.height / 2))
    if shadow:
        small = (mask or Image.new("L", im.size, 255)).resize((max(1, im.width // 8), max(1, im.height // 8)))
        soft = Image.new("L", (small.width + 8, small.height + 8)); soft.paste(small, (4, 4))
        soft = soft.filter(ImageFilter.GaussianBlur(2)).resize((soft.width * 8, soft.height * 8)).point(lambda v: int(v * .42 * alpha))
        out.paste((25, 15, 8), (at[0] - 32 + shadow // 2, at[1] - 32 + shadow), soft)
    out.paste(im, at, mask)


# ---------- photos ----------
def load(name):
    key = ("load", name)
    if key not in SPRITES:
        im = Image.open(os.path.join(PHOTOS, name)); im.load(); SPRITES[key] = im
    return SPRITES[key]


def spec_of(spec):
    return {"photo": spec} if isinstance(spec, str) else spec


def flat(spec):
    """The whole photo, or the part the box chooses, with no see-through parts."""
    spec = spec_of(spec); im = load(spec["photo"]); l, t, r, b = spec.get("box", (0, 0, 1, 1))
    if im.mode == "RGBA": bg = Image.new("RGB", im.size, "#cfe3f2"); bg.paste(im, (0, 0), im); im = bg
    return im.crop((int(l * im.width), int(t * im.height), max(int(l * im.width) + 1, int(r * im.width)), max(int(t * im.height) + 1, int(b * im.height))))


def photo(spec, w, h):
    """The photo filling w by h."""
    spec = spec_of(spec); key = ("photo", spec["photo"], tuple(spec.get("box", ())), int(w), int(h))
    if key not in SPRITES: SPRITES[key] = ImageOps.fit(flat(spec).convert("RGB"), (int(w), int(h)), Image.LANCZOS, centering=(.5, .5 if "box" in spec else .1))
    return SPRITES[key]


def framed(spec, w, h, border=14, colour="#fdfbf5", foot=None):
    key = ("framed", json.dumps(spec_of(spec), sort_keys=True), w, h, border, colour, foot)
    if key not in SPRITES:
        im = Image.new("RGBA", (w + 2 * border, h + border + (border if foot is None else foot)), colour); im.paste(photo(spec, w, h), (border, border)); SPRITES[key] = im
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


def person(spec, h, maxw=1040, rim=0):
    """Someone cut out of a photo, h high, or a photo card if there is nobody to cut out."""
    spec = spec_of(spec); key = ("person", json.dumps(spec, sort_keys=True), h, maxw, rim)
    if key in SPRITES: return SPRITES[key]
    im, mask, how = load(spec["photo"]), None, "photo card, as the plan says"
    if spec.get("cut") != "card":
        if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 40: mask, how = im.getchannel("A"), "own transparency"
        else:
            mk = json.dumps(spec, sort_keys=True)
            if mk not in MASKS: MASKS[mk] = find_person(im, spec)
            mask = MASKS[mk]; how = "cut out" if mask else "NO PERSON FOUND, so it is a photo card"
    if mask is None:
        cw = int(min(maxw * .8, h * .62)); pic = framed({k: v for k, v in spec.items() if k != "cut"}, cw, int(cw * 1.25), 20)
    else:
        box = mask.point(lambda v: 255 * (v > 127)).getbbox() or (0, 0, im.width, im.height)
        pic = im.convert("RGB").crop(box); pic.putalpha(mask.crop(box))
        s = min(h / pic.height, maxw / pic.width); pic = pic.resize((max(1, int(pic.width * s)), max(1, int(pic.height * s))), Image.LANCZOS)
        if rim:
            big = Image.new("RGBA", (pic.width + 2 * rim, pic.height + 2 * rim), (0, 0, 0, 0)); big.paste(pic, (rim, rim), pic)
            a = big.getchannel("A").point(lambda v: 255 * (v > 90))
            grown = a.resize((big.width // 4 + 1, big.height // 4 + 1)).filter(ImageFilter.MaxFilter(2 * (rim // 4) + 1)).resize(big.size, Image.BILINEAR)
            edge = Image.new("RGBA", big.size, "#ffffff"); edge.putalpha(grown); edge.alpha_composite(big); pic = edge
    SPRITES[key] = pic; SPRITES[key + ("how",)] = how
    return pic


def made(spec, h=1200, maxw=1040, rim=0):
    person(spec, h, maxw, rim); return SPRITES[("person", json.dumps(spec_of(spec), sort_keys=True), h, maxw, rim, "how")]


# ---------- paper and light ----------
def noise(w, h, seed, amount):
    n = np.random.default_rng(seed).normal(0, amount, (h // 2, w // 2))
    return np.kron(n, np.ones((2, 2)))


def paper(colour, seed=1, amount=7, w=W, h=H):
    key = ("paper", colour, seed, amount, w, h)
    if key not in SPRITES:
        base = np.array(ImageOps.colorize(Image.new("L", (1, 1), 0), colour, "#ffffff").getpixel((0, 0)), float)
        soft = np.asarray(Image.fromarray(np.random.default_rng(seed + 1).integers(0, 255, (h // 120 + 2, w // 120 + 2)).astype("uint8")).resize((w, h), Image.BICUBIC), float) - 127
        a = base[None, None, :] + (noise(w, h, seed, amount) + soft * .06)[..., None]
        SPRITES[key] = Image.fromarray(np.clip(a, 0, 255).astype("uint8"), "RGB")
    return SPRITES[key].copy()


def gradient(top, bottom, w=W, h=H):
    key = ("gradient", top, bottom, w, h)
    if key not in SPRITES:
        a, b = (np.array(Image.new("RGB", (1, 1), c).getpixel((0, 0)), float) for c in (top, bottom)); t = np.linspace(0, 1, h)[:, None, None]
        SPRITES[key] = Image.fromarray((a * (1 - t) + b * t).repeat(w, 1).astype("uint8"), "RGB")
    return SPRITES[key].copy()


def shade(out, strength=.45):
    """Darker corners."""
    key = ("shade", strength)
    if key not in SPRITES:
        y, x = np.mgrid[0:H:8, 0:W:8]; d = np.sqrt(((x - W / 2) / (W * .75)) ** 2 + ((y - H / 2) / (H * .7)) ** 2)
        SPRITES[key] = Image.fromarray((np.clip(d - .45, 0, 1) * 255 * strength * 1.6).clip(0, 255).astype("uint8")).resize((W, H), Image.BILINEAR)
    out.paste((0, 0, 0), (0, 0), SPRITES[key])
    return out


# ---------- the film: opening, pages, ending, and how one turns into the next ----------
class Show:
    def __init__(self, plan):
        self.plan, pages = plan, plan["pages"]; n = len(pages)
        body = FRAMES_TOTAL - INTRO - OUTRO; cut = [INTRO + round(body * i / n / BEAT) * BEAT for i in range(n)] + [FRAMES_TOTAL - OUTRO]
        self.parts = [("opening", None, 0, INTRO)] + [("page", i, cut[i], cut[i + 1] - cut[i]) for i in range(n)] + [("ending", None, FRAMES_TOTAL - OUTRO, OUTRO)]
        self.start = [p[2] for p in self.parts]; self.total = FRAMES_TOTAL

    def part(self, k, t):
        kind, i, _, size = self.parts[k]
        if kind == "opening": return opening(self.plan, t, size)
        if kind == "ending": return ending(self.plan, t, size)
        return page(self.plan, self.plan["pages"][i], i, t, size)

    def frame(self, n):
        k = max(j for j, s in enumerate(self.start) if n >= s); t = n - self.start[k]; out = self.part(k, t)
        if k and t < MOVE:
            prev = self.part(k - 1, self.parts[k - 1][3] - 1 + t); out = turn(TRANSITION[k % len(TRANSITION)], prev, out, t / MOVE, k)
        return finish(out, n)


def turn(how, a, b, u, k):
    """From picture a to picture b; u goes from 0 to 1."""
    e = ease(u)
    if how == "slide":
        a.paste(b, (int((1 - e) * W), 0)); return a
    if how == "drop":
        put(a, b, W / 2, H / 2 - (1 - e) * H, 1 + (1 - e) * .1, (1 - e) * (9 if k % 2 else -9), 1, 30); return a
    if how == "flip":  # the old page lifts away to the left
        w = max(2, int(W * (1 - e))); page_ = a.resize((w, H), Image.BILINEAR); page_ = Image.blend(page_, Image.new("RGB", page_.size, "#000000"), .45 * e); b.paste(page_, (0, 0)); return b
    if how == "wipe":
        mask = Image.new("L", (W // 4, H // 4), 0); r = e * 620; ImageDraw.Draw(mask).ellipse((135 - r, 240 - r, 135 + r, 240 + r), fill=255); a.paste(b, (0, 0), mask.resize((W, H), Image.BILINEAR)); return a
    if how == "black":
        return Image.blend(a if u < .5 else b, Image.new("RGB", (W, H), "#000000"), 1 - abs(2 * u - 1))
    if how == "static":
        if u < .5: return snow(a, u * 1.6, k + int(u * 40))
        return snow(b, (1 - u) * 1.6, k + int(u * 40))
    return b if u > 0 else a


def snow(im, amount, seed):
    n = np.random.default_rng(seed).integers(0, 255, (H // 8, W // 8)).astype("uint8")
    return Image.blend(im, Image.fromarray(n).resize((W, H), Image.NEAREST).convert("RGB"), min(.9, amount))


# ---------- sound: written here, no samples ----------
SR = 44100


def hz(m):
    return 440 * 2 ** ((m - 69) / 12)


def tt(s):
    return np.arange(int(SR * s)) / SR


def tone(m, s, wave_="sine", decay=4.0, attack=.004):
    t = tt(s); p = hz(m) * t % 1
    v = {"sine": lambda: np.sin(2 * np.pi * p), "square": lambda: np.where(p < .5, .7, -.7), "saw": lambda: (2 * p - 1) * .7,
         "tri": lambda: 4 * np.abs(p - .5) - 1, "bell": lambda: np.sin(2 * np.pi * p) + .5 * np.sin(2 * np.pi * hz(m) * 2.76 * t) * np.exp(-t * 6),
         "brass": lambda: sum(np.sin(2 * np.pi * hz(m) * h * t) / h for h in range(1, 7)) * .7}[wave_]()
    return v * np.exp(-t * decay) * np.minimum(1, t / attack) * np.minimum(1, (s - t) * 40)


def noisy(s, decay, hold=1, seed=3):
    n = len(tt(s)); return np.repeat(np.random.default_rng(seed).uniform(-1, 1, n // hold + 1), hold)[:n] * np.exp(-tt(s) * decay)


def smooth(x, k):
    return np.convolve(x, np.ones(k) / k, "same")


def kick(s=.35):
    t = tt(s); return np.sin(2 * np.pi * np.cumsum(45 + 110 * np.exp(-t * 30)) / SR) * np.exp(-t * 9)


def snare():
    return noisy(.18, 22) * .7 + tone(55, .18, "sine", 25) * .5


def hat():
    x = noisy(.06, 90); return x - smooth(x, 6)


def whoosh(s=.35):
    t = tt(s); return smooth(noisy(s, 0), 14) * np.sin(np.pi * t / s) ** 2 * 2.4


class Mix:
    def __init__(self):
        self.y = np.zeros((int(SR * FRAMES_TOTAL / FPS), 2))

    def add(self, frame, sig, gain, pan=0.0):
        i = max(0, round(frame / FPS * SR)); n = min(len(sig), len(self.y) - i); a = (pan + 1) * math.pi / 4
        if n > 0: self.y[i:i + n] += sig[:n, None] * gain * 1.41 * np.array([math.cos(a), math.sin(a)])

    def band(self, start, stop, beat, chords, lead=None, wave_="tri", drums="k.s.", gain=1.0, bass="sine", pads=False, swing=0.0):
        """drums: one letter per beat (k kick, s snare, . hat). lead: notes, one per half beat, 0 is a rest."""
        n = 0; f = start
        while f < stop - 1:
            c = chords[(n // 4) % len(chords)]; d = drums[n % len(drums)]
            if d == "k": self.add(f, kick(), .5 * gain)
            if d == "s": self.add(f, snare(), .26 * gain)
            if d != " ": self.add(f, hat(), .10 * gain, .3); self.add(f + beat * (.5 + swing), hat(), .07 * gain, -.3)
            self.add(f, tone(c[0] - 24, beat / FPS * .9, bass, 3), .26 * gain)
            if pads and n % 4 == 0:
                for i, m in enumerate(c): self.add(f, tone(m, beat * 4 / FPS, "saw", .6, .2) , .035 * gain, (i - 1) * .5)
            else: self.add(f + beat * (.5 + swing), tone(c[1 + n % (len(c) - 1)], .25, wave_, 10), .10 * gain, .4)
            if lead:
                for j in range(2):
                    m = lead[(n * 2 + j) % len(lead)]
                    if m: self.add(f + j * beat * (.5 + swing), tone(m, .42, wave_, 5), .13 * gain, -.25)
            n += 1; f = start + n * beat

    def save(self, path, loud=.178, top=.74):
        """Every style comes out about as loud: set the average level, then round off the peaks."""
        y = self.y.copy(); y[-int(SR * .6):] *= np.linspace(1, 0, int(SR * .6))[:, None]
        gain = loud / max(1e-6, np.sqrt((y ** 2).mean()))
        for _ in range(3): gain *= loud / max(1e-6, np.sqrt(((top * np.tanh(y * gain / top)) ** 2).mean()))
        y = top * np.tanh(y * gain / top)
        with wave.open(path, "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((y * 32767).astype("<i2").tobytes())


def ffmpeg():
    p = shutil.which("ffmpeg")
    if p: return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


# ---------- the plan ----------
def odd(text):
    out = set()
    for c in str(text):
        if not (0x20 <= ord(c) <= 0x17F or c in "\u2013\u2014\u2018\u2019\u201c\u201d\u2026\u20ac"): out.add(c)
    return sorted(out)


def read_plan():
    try:
        plan = json.load(open(os.path.join(HOME, "plan.json"), encoding="utf-8"))
    except FileNotFoundError:
        sys.exit("There is no plan.json next to recap.py yet.")
    except ValueError as e:
        sys.exit(f"plan.json is not valid JSON: {e}")
    if not isinstance(plan, dict): sys.exit("plan.json needs fixing:\n- it must be written between { and }")
    bad, names = [], set(os.listdir(PHOTOS))

    def stop():
        if bad: sys.exit("plan.json needs fixing:\n- " + "\n- ".join(bad))

    def say(tag_, key, value, most):
        if not isinstance(value, (str, int, float)): bad.append(f"{tag_}: {key} must be words"); return
        if len(str(value)) > most: bad.append(f"{tag_}: {key} is too long (at most {most} letters): {value}")
        if odd(value): bad.append(f"{tag_}: {key} has characters the fonts do not have ({' '.join(odd(value))}): {value}")

    def shot(tag_, e):
        e = {"photo": e} if isinstance(e, str) else e if isinstance(e, dict) else {}
        if e.get("photo") not in names: bad.append(f"{tag_}: no photo called {e.get('photo')}")
        b = e.get("box", [0, 0, 1, 1])
        for key, most in PHOTO_TEXT.items():
            if e.get(key) not in (None, ""): say(tag_, key, e[key], most); e[key] = str(e[key])
        if not (isinstance(b, list) and len(b) == 4 and all(isinstance(v, (int, float)) for v in b) and 0 <= b[0] < b[2] <= 1 and 0 <= b[1] < b[3] <= 1): bad.append(f"{tag_}: a box must be [left, top, right, bottom] between 0 and 1")

    if not isinstance(plan.get("year"), int): bad.append("year must be a number such as 2026")
    if not plan.get("name"): bad.append("name is missing")
    else: say("name", "name", plan["name"], 14); plan["name"] = str(plan["name"])
    if not plan.get("cover"): bad.append("cover is missing")
    else: shot("cover", plan["cover"])
    lo, hi = PAGES; pages = plan.get("pages")
    if not isinstance(pages, list) or not all(isinstance(p, dict) for p in pages or []): bad.append("pages must be a list of { } blocks"); stop()
    if not lo <= len(pages or []) <= hi: bad.append(f"needs {lo} to {hi} pages, not {len(pages or [])}")
    end = plan.get("ending")
    if end is None: end = plan["ending"] = {}
    if not isinstance(end, dict): bad.append("ending must be written between { and }"); stop()
    for tag_, block_, fields in [("title", plan, TOP)] + [(f"page {i + 1}", p, FIELDS) for i, p in enumerate(pages)] + [("ending", end, END)]:
        for key, (most, need) in fields.items():
            v = block_.get(key)
            if v in (None, ""):
                if need: bad.append(f"{tag_}: {key} is missing")
            else: say(tag_, key, v, most); block_[key] = str(v)
    for i, p in enumerate(pages):
        least, most = PHOTOS_PER_PAGE; ph = p.get("photos") or ([p["photo"]] if p.get("photo") else [])
        if not isinstance(ph, list): bad.append(f"page {i + 1}: photos must be a list, between [ and ]"); continue
        p["photos"] = ph
        if not least <= len(ph) <= most: bad.append(f"page {i + 1}: needs " + (f"{most} photos" if least == most else f"{least} to {most} photos"))
        for e in ph: shot(f"page {i + 1}", e)
    if end.get("photo"): shot("ending", end["photo"])
    extra_checks(plan, say, bad)
    stop()
    return plan


def used_photos(plan):
    every = [plan["cover"]] + [e for p in plan["pages"] for e in p["photos"]] + ([plan["ending"]["photo"]] if plan["ending"].get("photo") else [])
    return {spec_of(e)["photo"] for e in every}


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
        for k, (kind, i, start, n) in enumerate(show.parts):
            for t in (max(MOVE, n // 5), n // 2, n - 4):
                p = os.path.join(WORK, f"still_{stamp}_{k}_{t}.png")
                if not os.path.exists(p):
                    if late(): print(f"{len(tiles)} of {3 * len(show.parts)} stills. NOT FINISHED: run the same command again."); return
                    im = show.frame(start + t); im.thumbnail((324, 576)); im.save(p + ".tmp", "PNG"); os.replace(p + ".tmp", p)
                tiles.append((f"{k} {kind}", Image.open(p)))
        sheet(tiles, os.path.join(HOME, "stills.jpg"), 6, (324, 576))
        if CUTS_PEOPLE:
            for where, e in [("cover", plan["cover"])] + ([("ending", plan["ending"]["photo"])] if plan["ending"].get("photo") else []): print(where, "->", made(e))
        print(f"The video will be {show.total / FPS:.1f} seconds long.")
    elif cmd == "render":
        plan = read_plan(); stamp, mark = stamp_of(plan), os.path.join(FRAMES, "plan.txt"); show = Show(plan)
        if not os.path.exists(mark) or open(mark, encoding="utf-8").read() != stamp:  # the plan changed, so start the frames again
            for p in glob.glob(FRAMES + "/*.jpg"): os.remove(p)
            open(mark, "w", encoding="utf-8").write(stamp)
        name = lambda n: os.path.join(FRAMES, f"{n:05d}.jpg")
        for n in range(show.total):
            if os.path.exists(name(n)): continue
            if late(): print(f"{n} of {show.total} frames. NOT FINISHED: run the same command again."); return
            show.frame(n).save(name(n) + ".tmp", "JPEG", quality=92); os.replace(name(n) + ".tmp", name(n))
        if time.time() - t0 > limit * .5: print("All frames are drawn. NOT FINISHED: run the same command once more to join them."); return
        wav, out = os.path.join(WORK, "music.wav"), os.path.join(HOME, "recap.mp4"); mix = Mix(); music(mix, plan, show); mix.save(wav); exe = ffmpeg()
        used = used_photos(plan)
        print(len(used), "photos used:", ", ".join(sorted(used)), "| not used:", ", ".join(sorted(set(os.listdir(PHOTOS)) - used)) or "none")
        if exe:
            for codec in (["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "8M", "-bufsize", "16M"], ["-c:v", "mpeg4", "-b:v", "8M"]):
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
