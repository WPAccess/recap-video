"""Paper-collage year recap by WPAccess. Works offline with Pillow and NumPy; OpenCV, SciPy and ffmpeg make it better.

  python recap.py check            what this computer has
  python recap.py photos           unpack photos and make photos.jpg, a numbered sheet
  python recap.py cutouts          cut out every subject in plan.json and make cutouts.jpg
  python recap.py stills           two stills of every scene in stills.jpg
  python recap.py render [SECONDS] draw frames for at most SECONDS (default 30). Run again until it prints DONE

Every command stops by itself after about 30 seconds. If it prints NOT FINISHED, run the same command again.
"""
import base64, glob, json, math, os, random, shutil, subprocess, sys, time, wave, zipfile
import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageOps
try:
    import cv2
    cv2.setNumThreads(2)
except ImportError:
    cv2 = None

W, H, FPS, BEAT = 1080, 1920, 10, 4  # ten new pictures a second, four of them to a beat (150 beats a minute)
HOME = os.path.dirname(os.path.abspath(__file__))
WORK, FRAMES, PHOTOS = (os.path.join(HOME, d) for d in ("work", "work/frames", "work/photos"))
COLOURS = dict(orange="#E4512B", blue="#2346C7", mustard="#EDB02C", red="#CF2F27", purple="#4C2C82", teal="#0F8A82", pink="#F2A3A0", green="#1F6045")
SECOND = dict(orange="blue", blue="mustard", mustard="red", red="teal", purple="orange", teal="mustard", pink="red", green="orange")
CREAM, INK = (247, 238, 218), (23, 19, 15)
MONTHS = "JAN FEB MAR APR MAY JUN JUL AUG SEP OCT NOV DEC".split()
rgb = lambda c: tuple(int(COLOURS.get(c, c)[i:i + 2], 16) for i in (1, 3, 5))


# ---------- paper ----------
def blur(a, r):
    return np.asarray(Image.fromarray(np.clip(a * 255, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(r)), float) / 255


def halftone(im, colour=False, cell=7.5):
    """Newspaper dots: even out the light, compare with a dot screen, keep 42% plain grey so faces stay clear."""
    g = np.asarray(ImageOps.autocontrast(im.convert("L"), cutoff=1), float) / 255
    local = blur(g, 60)
    g = np.clip(0.56 + (g - local) * 1.25 + (local - 0.5) * 0.42, 0, 1)
    yy, xx = np.mgrid[:g.shape[0], :g.shape[1]]
    k = math.pi / cell / 2 ** 0.5
    dots = np.clip((g - 0.5 - 0.5 * np.cos((xx + yy) * k) * np.cos((xx - yy) * k)) * 4 + 0.5, 0, 1)
    ink = dots * 0.58 + g * 0.42
    if not colour:
        return Image.fromarray(np.stack([20 + ink * 230, 19 + ink * 226, 22 + ink * 212], -1).astype("uint8"))
    c = np.asarray(ImageOps.autocontrast(im.convert("RGB"), cutoff=1), float) / 255
    m = c.mean(-1, keepdims=True)
    c = np.clip(m + (c - m) * 1.5, 0, 1) ** 0.75
    return Image.fromarray((np.clip(c * (0.45 + 0.65 * ink[..., None]), 0, 1) * 255).astype("uint8"))


def grain(im, seed=1, amount=7):
    rng = np.random.default_rng(seed)
    n = np.asarray(Image.fromarray(rng.integers(0, 255, (im.height // 2 + 1, im.width // 2 + 1), "uint8")).filter(ImageFilter.GaussianBlur(1)).resize(im.size), float)
    n = (n - n.mean()) / (n.std() + 1e-6) * amount
    a = np.asarray(im.convert("RGB"), float) + n[..., None]
    out = Image.fromarray(np.clip(a, 0, 255).astype("uint8"))
    if im.mode == "RGBA":
        out.putalpha(im.getchannel("A"))
    return out


def shadowed(face, outer):
    """Put a soft shadow under a piece of paper."""
    sh = ImageChops.offset(outer, 7, 12).filter(ImageFilter.GaussianBlur(8)).point(lambda v: int(v * 0.42))
    out = Image.composite(face.convert("RGB"), Image.new("RGB", face.size, (18, 10, 8)), outer)
    out.putalpha(ImageChops.lighter(outer, sh))
    return out


def spread(mask, times, shrink=False):
    """Make a mask 4 pixels wider (or narrower) a few times."""
    if cv2 is not None: return Image.fromarray((cv2.erode if shrink else cv2.dilate)(np.asarray(mask), np.ones((9, 9), "uint8"), iterations=times))
    for _ in range(times): mask = mask.filter((ImageFilter.MinFilter if shrink else ImageFilter.MaxFilter)(9))
    return mask


def grow(mask, r):
    mask = spread(mask, r // 4)
    return mask.filter(ImageFilter.GaussianBlur(2.5)).point(lambda v: max(0, min(255, (v - 100) * 5)))


def jag(n, amp, seed):
    rng = np.random.default_rng(seed)
    return sum(np.interp(np.arange(n), np.linspace(0, n - 1, k), rng.normal(0, 1, k)) * a for k, a in ((9, 1), (40, .45), (max(8, n // 6), .25))) * amp


def torn(im, seed, amp=6, edge=12, sides="tblr"):
    """A strip or sheet with torn edges and a white paper rim."""
    w, h = im.size
    yy, xx = np.mgrid[:h, :w]
    m = np.full((h, w), 1e4)
    if "t" in sides: m = np.minimum(m, yy - 22 - jag(w, amp, seed)[None, :])
    if "b" in sides: m = np.minimum(m, h - 22 - yy - jag(w, amp, seed + 1)[None, :])
    if "l" in sides: m = np.minimum(m, xx - 22 - jag(h, amp, seed + 2)[:, None])
    if "r" in sides: m = np.minimum(m, w - 22 - xx - jag(h, amp, seed + 3)[:, None])
    inner = np.clip(m - edge - 3, 0, 1)[..., None]
    face = Image.fromarray((np.asarray(im.convert("RGB")) * inner + np.array(CREAM) * (1 - inner)).astype("uint8"))
    return shadowed(face, Image.fromarray((np.clip(m, 0, 1) * 255).astype("uint8")))


def shape(kind, r, colour, seed=0):
    s = 2 * r + 60
    big = Image.new("L", (s * 2, s * 2), 0)
    d, c = ImageDraw.Draw(big), s
    if kind == "circle":
        d.ellipse((c - 2 * r, c - 2 * r, c + 2 * r, c + 2 * r), fill=255)
    elif kind == "burst":
        d.polygon([(c + math.cos(i * math.pi / 18) * 2 * r * (1 if i % 2 else .74), c + math.sin(i * math.pi / 18) * 2 * r * (1 if i % 2 else .74)) for i in range(36)], fill=255)
    else:  # cloud
        for x, y, q in ((-.55, .12, .36), (-.15, -.14, .46), (.35, -.02, .42), (.68, .18, .28)):
            d.ellipse((c + 2 * r * (x - q), c + 2 * r * (y - q), c + 2 * r * (x + q), c + 2 * r * (y + q)), fill=255)
        d.rectangle((c - 2 * r, c + int(.42 * r), c + 2 * r, c + 2 * r), fill=0)
    outer = big.resize((s, s), Image.LANCZOS)
    inner = spread(outer, 2, True)
    face = Image.composite(Image.new("RGB", (s, s), colour), Image.new("RGB", (s, s), CREAM), inner)
    return grain(shadowed(face, outer), seed)


def card(w, h, colour, rim=9):
    im = Image.new("RGB", (w, h), CREAM)
    im.paste(Image.new("RGB", (w - 2 * rim, h - 2 * rim), colour), (rim, rim))
    face, m = Image.new("RGB", (w + 60, h + 60), CREAM), Image.new("L", (w + 60, h + 60), 0)
    face.paste(im, (30, 30)); m.paste(255, (30, 30, 30 + w, 30 + h))
    return grain(shadowed(face, m), w)


# ---------- lettering ----------
def find_fonts():
    dirs = ["/usr/share/fonts", "/usr/local/share/fonts", "/System/Library/Fonts/Supplemental", "C:/Windows/Fonts", os.path.expanduser("~/.fonts")]
    try:
        import matplotlib
        dirs.append(os.path.join(os.path.dirname(matplotlib.__file__), "mpl-data/fonts/ttf"))
    except ImportError:
        pass
    if os.environ.get("RECAP_FONTS"): dirs = [os.environ["RECAP_FONTS"]]
    have = {os.path.basename(p).lower(): p for d in dirs for p in glob.glob(d + "/**/*.[to]tf", recursive=True)}
    want = ("impact.ttf anton-regular.ttf dejavusans-bold.ttf dejavuserif-bold.ttf liberationserif-bold.ttf dejavusansmono-bold.ttf liberationsans-bold.ttf "
            "dejavusanscondensed-bold.ttf rockwell.ttf georgia bold.ttf arial black.ttf liberationmono-bold.ttf freeserifbold.ttf").replace("georgia bold", "georgia_bold").replace("arial black", "arial_black").split()
    got = [have[w.replace("_", " ")] for w in want if w.replace("_", " ") in have]
    mono = [have[n] for n in ("courier new bold.ttf", "dejavusansmono-bold.ttf", "liberationmono-bold.ttf") if n in have]
    return got[:6] or None, (mono or got or [None])[0]


FACES, TYPE = find_fonts()
font = lambda path, size: ImageFont.truetype(path, size) if path else ImageFont.load_default(size)


def scrap(ch, size, seed, avoid=None):
    """One letter on its own scrap of paper."""
    rnd = random.Random(seed)
    bg, fg = rnd.choice([q for q in [(CREAM, INK), (INK, CREAM), (rgb("mustard"), INK), ((255, 255, 255), rgb("red")), (rgb("teal"), CREAM), (rgb("pink"), INK), (rgb("blue"), CREAM)] if q[0] != avoid])
    f = font(FACES[seed % len(FACES)] if FACES else None, int(size * .98))
    l, t, r, b = f.getbbox(ch)
    w, h = max(int(size * .7), r - l + int(size * .2)), int(size * 1.22)
    im = Image.new("RGB", (w + 50, h + 50), bg)
    ImageDraw.Draw(im).text((25 + (w - r + l) / 2 - l, 25 + (h - b + t) / 2 - t), ch, font=f, fill=fg)
    m = Image.new("L", im.size, 0)
    j = lambda: rnd.uniform(-.035, .035) * size
    ImageDraw.Draw(m).polygon([(25 + j(), 25 + j()), (25 + w + j(), 25 + j()), (25 + w + j(), 25 + h + j()), (25 + j(), 25 + h + j())], fill=255)
    return grain(shadowed(im, m), seed), w, rnd.uniform(-6, 6)


def letters(text, y, at, size=150, avoid=None):
    text = text.upper()
    parts = [None if c == " " else scrap(c, size, 31 * i + 7 * ord(c) + len(text), avoid) for i, c in enumerate(text)]
    gap = size * .06
    total = sum((size * .5 if p is None else p[1]) + gap for p in parts) - gap
    if total > 980:
        return letters(text, y, at, int(size * 975 / total), avoid)
    x, out = (W - total) / 2, []
    for i, p in enumerate(parts):
        w = size * .5 if p is None else p[1]
        if p: out.append(Item(p[0], x + w / 2, y + random.Random(i + y).uniform(-.07, .07) * size, at + i * .12, "pop", p[2], z=9))
        x += w + gap
    return out


def note(text, y, at):
    size = 48
    while font(TYPE, size).getlength(text) > 860 and size > 24: size -= 2
    f = font(TYPE, size)
    w = int(f.getlength(text)) + 70
    im = Image.new("RGB", (w + 44, 124), CREAM)
    l, t, r, b = f.getbbox(text)
    ImageDraw.Draw(im).text(((im.width - r + l) / 2 - l, (124 - b + t) / 2 - t), text, font=f, fill=INK)
    return Item(torn(im, w, 2, 0), W / 2, y, at, "l", -1.5, z=9)


# ---------- cutting out ----------
def load(name):
    p = os.path.join(PHOTOS, name)
    im = ImageOps.exif_transpose(Image.open(p))
    im = im.convert("RGBA" if "A" in im.getbands() or "transparency" in im.info else "RGB")
    im.thumbnail((1600, 1600))
    return im


def components(m):
    if cv2 is None: return m
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype("uint8"), 8)
    if n < 2: return m
    keep = [i for i in range(1, n) if st[i, 4] > st[1:, 4].max() * .06]
    m = np.isin(lab, keep).astype("uint8")
    n, lab, st, _ = cv2.connectedComponentsWithStats(1 - m, 4)  # fill small holes
    for i in range(1, n):
        if st[i, 4] < m.size * .004: m[lab == i] = 1
    return m > 0


def person_finder():
    """Google's small selfie segmentation model (Apache 2.0), carried inside recap-free.json and run by OpenCV."""
    if "net" not in FINDER:
        FINDER["net"] = None
        for d in (HOME, os.path.dirname(HOME), os.getcwd(), "/mnt/data", "/mnt/user-data/uploads"):
            for p in sorted(glob.glob(os.path.join(d, "recap-free*.json"))):
                try:
                    FINDER["net"] = cv2.dnn.readNetFromTFLite(np.frombuffer(base64.b64decode(json.load(open(p, encoding="utf-8"))["person_finder"]), "uint8"))
                    return FINDER["net"]
                except Exception as e:
                    FINDER["why"] = str(e)[:120]
    return FINDER["net"]


FINDER = {}


def find_person(a, spec):
    """Look at the whole photo, then look again close up. The box only chooses between people, so a rough box does no harm."""
    net = person_finder()
    if net is None: return None
    h, w = a.shape[:2]
    def look(b):
        net.setInput(cv2.dnn.blobFromImage(b, 1 / 255, (256, 256)))
        return cv2.resize(net.forward().reshape(256, 256), b.shape[1::-1])
    far = (look(a) > .5).astype("uint8")
    n, lab, st, _ = cv2.connectedComponentsWithStats(far, 8)
    if n < 2: return None
    x0, y0, x1, y1 = (int(v * q) for v, q in zip(spec.get("box", (0, 0, 1, 1)), (w, h, w, h)))
    inside = np.bincount(lab[y0:y1, x0:x1].ravel(), minlength=n); inside[0] = 0
    if not inside.any(): inside = st[:, 4].copy(); inside[0] = 0
    best = int(inside.argmax())
    if st[best, 4] < h * w * .02: return None
    l, t, bw, bh = st[best, :4]; px, py = int(bw * .15) + 8, int(bh * .15) + 8
    l, t, r, b = max(0, l - px), max(0, t - py), min(w, l + bw + px), min(h, t + bh + py)
    near = np.zeros((h, w), bool); near[t:b, l:r] = look(a[t:b, l:r].copy()) > .5
    k = max(9, int(min(bw, bh) * .12)) | 1
    m = near & (cv2.dilate((lab == best).astype("uint8"), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))) > 0)
    for q in spec.get("outside", []): m[int(q[1] * h):int(q[3] * h), int(q[0] * w):int(q[2] * w)] = False
    for q in spec.get("inside", []): m[int(q[1] * h):int(q[3] * h), int(q[0] * w):int(q[2] * w)] = True
    return m


MASKS = {}


def cut_mask(im, spec):
    """Each cut-out is worked out once and kept."""
    key = json.dumps({k: v for k, v in spec.items() if k != "in_colour"}, sort_keys=True)
    if key not in MASKS: MASKS[key] = find_mask(im, spec)
    return MASKS[key]


def find_mask(im, spec):
    """A mask from, in order: the photo's own transparency, the person finder, OpenCV GrabCut with the plan's outline or box."""
    if im.mode == "RGBA" and im.getchannel("A").getextrema()[0] < 40:
        return im.getchannel("A"), "own transparency"
    box = [float(v) for v in spec.get("box", (0.05, 0.05, .95, 1))]
    small = im.convert("RGB"); small.thumbnail((640, 640) if spec.get("kind", "person") == "person" else (420, 420))
    a = np.asarray(small); h, w = a.shape[:2]
    m = how = None
    if cv2 is not None and spec.get("kind", "person") == "person" and spec.get("cut") != "outline":
        m = find_person(a, spec); how = "person finder"
        if m is None and not spec.get("outline"): return None, "NO PERSON FOUND, so it is a torn print"
    if m is None:
        if cv2 is None: return None, "needs OpenCV"
        g = np.full((h, w), cv2.GC_BGD, "uint8")
        x0, y0, x1, y1 = (int(round(v * n)) for v, n in zip(box, (w, h, w, h)))
        g[y0:y1, x0:x1] = cv2.GC_PR_FGD
        if spec.get("kind") == "place" and not spec.get("outline"):  # a landscape: sky on top, land below
            g[:] = cv2.GC_PR_FGD; g[:int(h * .45)] = cv2.GC_PR_BGD; g[:int(h * .1)] = cv2.GC_BGD; g[int(h * .8):] = cv2.GC_FGD
        if spec.get("outline"):  # rough outline drawn by the AI: sure inside, sure outside, and a band where the colours decide
            poly = np.zeros((h, w), "uint8")
            cv2.fillPoly(poly, [np.array([[x * w, y * h] for x, y in spec["outline"]], "int32")], 1)
            r = max(5, int(math.sqrt(poly.sum()) * .055)); k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)
            wide = cv2.dilate(poly, k); core = cv2.erode(poly, k, borderType=cv2.BORDER_CONSTANT, borderValue=1)
            g[:] = np.where(core, cv2.GC_FGD, np.where(poly, cv2.GC_PR_FGD, np.where(wide, cv2.GC_PR_BGD, cv2.GC_BGD)))
        for shp, val in [(s, cv2.GC_FGD) for s in spec.get("inside", [])] + [(s, cv2.GC_BGD) for s in spec.get("outside", [])]:
            l, t, r, b = (v * n for v, n in zip(shp, (w, h, w, h)))
            cv2.ellipse(g, (int((l + r) / 2), int((t + b) / 2)), (max(1, int((r - l) / 2)), max(1, int((b - t) / 2))), 0, 0, 360, val, -1)
        try:
            cv2.setRNGSeed(1)
            cv2.grabCut(cv2.cvtColor(a, cv2.COLOR_RGB2BGR), g, None, np.zeros((1, 65)), np.zeros((1, 65)), 4, cv2.GC_INIT_WITH_MASK)
        except cv2.error:
            return None, "GrabCut failed"
        m, how = (g == 1) | (g == 3), "outline + GrabCut" if spec.get("outline") else "GrabCut"
        k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
        m = cv2.morphologyEx(cv2.morphologyEx(m.astype("uint8"), cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    m = components(m)
    if spec.get("kind") == "place" and not spec.get("outline"):
        m = np.maximum.accumulate(m.astype("uint8"), 0) > 0  # everything under the skyline is land
        if not .3 < np.mean(m) < .92: return None, "no clear skyline"
    if np.mean(m) < .02: return None, "nothing found"
    m = Image.fromarray((np.asarray(m) * 255).astype("uint8")).resize(im.size, Image.BICUBIC)
    return m.filter(ImageFilter.GaussianBlur(4)).point(lambda v: max(0, min(255, (v - 110) * 8))), how


def sticker(im, mask, height, colour=False, width=1000):
    box = mask.point(lambda v: 255 * (v > 127)).getbbox()
    im, mask = im.convert("RGB").crop(box), mask.crop(box)
    s = min(height / im.height, width / im.width)
    size = (max(1, round(im.width * s)), max(1, round(im.height * s)))
    im, mask = im.resize(size, Image.LANCZOS), mask.resize(size, Image.LANCZOS)
    pad = 36
    big = (size[0] + 2 * pad, size[1] + 2 * pad)
    art, inner = Image.new("RGB", big, CREAM), Image.new("L", big, 0)
    art.paste(halftone(im, colour), (pad, pad)); inner.paste(mask, (pad, pad))
    face = Image.composite(art, Image.new("RGB", big, CREAM), inner)
    return shadowed(face, grow(inner, 8))


def printed(im, height, colour=False, width=900):
    """For photos that do not cut out well: the photo inside the box, as a torn halftone print."""
    im = im.convert("RGB")
    s = min(height / im.height, width / im.width)
    return torn(halftone(im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS), colour), im.width, 5, 14)


def piece(spec, height, width=1000):
    """The plan's photo as a piece of paper. Saved, so later runs are quick."""
    if isinstance(spec, str): spec = {"photo": spec}
    colour = spec.get("in_colour", spec.get("kind", "person") != "person")
    key = "%08x" % (hash_text(json.dumps([spec, height, width], sort_keys=True)))
    path = os.path.join(WORK, f"piece_{key}.png")
    if key in PIECES: return PIECES[key]
    if os.path.exists(path):
        PIECES[key] = Image.open(path).convert("RGBA"); return PIECES[key]
    im = load(spec["photo"])
    if spec.get("kind") == "round":  # a plate, bowl or medal: a clean circle, no cutting needed
        l, t, r, b = spec.get("box", (0, 0, 1, 1))
        im = im.convert("RGB").crop((int(l * im.width), int(t * im.height), int(r * im.width), int(b * im.height)))
        im = ImageOps.fit(im, (min(im.size),) * 2)
        mask = Image.new("L", im.size, 0); ImageDraw.Draw(mask).ellipse((3, 3, im.width - 4, im.height - 4), fill=255)
    else:
        mask = None if spec.get("cut") == "print" else cut_mask(im, spec)[0]
    if mask is None:
        l, t, r, b = spec.get("box", (0, 0, 1, 1))
        im = im.convert("RGB").crop((int(l * im.width), int(t * im.height), int(r * im.width), int(b * im.height)))
    if mask is not None and "in_colour" not in spec and np.median(np.asarray(im.convert("L"))[np.asarray(mask) > 127]) < 40: colour = True  # too dark for black dots
    out = printed(im, height, colour, min(width, 900)) if mask is None else sticker(im, mask, height, colour, width)
    out.save(path + ".tmp", "PNG", compress_level=1); os.replace(path + ".tmp", path)  # never leaves half a picture if it is stopped
    PIECES[key] = out
    return out


PIECES = {}


def hash_text(s):
    n = 2166136261
    for c in s.encode(): n = ((n ^ c) * 16777619) & 0xFFFFFFFF
    return n


def strip(photo, w=1200, h=620, seed=1, centre=.5):
    im = ImageOps.fit(load(photo).convert("RGB"), (w, h), centering=(.5, centre))
    return torn(halftone(im), seed, 7, 13, "tb")


# ---------- movement ----------
class Item:
    """One piece of paper: where it rests, which beat it lands on and where it comes from."""
    def __init__(s, im, x, y, at=0, come="b", rot=0, z=1, bob=0, spin=0):
        s.im, s.x, s.y, s.at, s.come, s.rot, s.z, s.bob, s.spin, s.seen = im, x, y, at, come, rot, z, bob, spin, {}

    def draw(s, sheet, t):
        k = t - round(s.at * BEAT)
        if k < 0: return
        dx = dy = 0; scale = 1
        if s.come == "pop": scale = [.35, .8, 1.13, .96][k] if k < 4 else 1
        else:
            d = [.75, .32, .08, -.025][k] if k < 4 else 0
            dx, dy = {"l": (-d * 1300, 0), "r": (d * 1300, 0), "t": (0, -d * 1900), "b": (0, d * 1900)}[s.come]
        if s.bob: dy += -s.bob * [0, .4, .9, 1, 1, .65, .25, 0][t % 8]
        wob = ((t // 3 + int(s.x)) % 2) * 1.4 - .7
        key = (scale, wob, (t // 2 * s.spin) % 360)
        if key not in s.seen:
            im = s.im
            if scale != 1: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
            s.seen[key] = im.rotate(-(s.rot + wob + key[2]), Image.BICUBIC, expand=True)
        im = s.seen[key]
        x, y = int(s.x + dx - im.width / 2), int(s.y + dy - im.height / 2)
        sheet.paste(im, (x, y), im)


def paper(colour, seed):
    return grain(Image.new("RGB", (W, H), rgb(colour)), seed)


def build(sc, i, plan):
    """The pieces of one scene. Every layout keeps the month on top, the caption under it and faces clear of both."""
    c = sc["colour"]; two = rgb(sc.get("second", SECOND[c])); L = sc.get("layout", "hero")
    extra = sc.get("extra", [])
    head = letters(sc["month"], 330, .3, avoid=rgb(c)) + [note(sc["caption"], 462, 1.5)]
    bg = sc.get("background")
    def stand(spec, height, width=1000, x=540, line=1650, at=0, z=3):  # feet or waist tucked behind the ground
        im = piece(spec, height, width); return Item(im, x, line - im.height / 2 + 36, at, "b", z=z)
    def ground(photo=None, at=.5):
        im = strip(photo, 1240, 420, i + 9, .85) if photo else torn(grain(Image.new("RGB", (1240, 420), two), i), i + 9, 7, 13, "t")
        return Item(im, 540, 1805, at, "b", -.8, z=6)
    P = []
    if L == "mountain":
        P.append(Item(shape("circle", 210, two, i), 800, 700, .5, "b", z=0))
        spec = {"in_colour": False, **(bg if isinstance(bg, dict) else {"photo": bg or sc["main"]["photo"]}), "kind": "place"}
        if bg and cut_mask(load(spec["photo"]), spec)[0] is not None:
            land = piece(spec, 2400, 1230); P.append(Item(land, 540, 610 + land.height / 2, 0, "b", z=1))
        else: P.append(Item(strip(spec["photo"], 1240, 900, i, .6), 540, 1130, 0, "b", -1))
        P += [Item(shape("cloud", 170, CREAM, i), 190, 700, 2, "l", z=2), stand(sc["main"], 930), ground((bg["photo"] if isinstance(bg, dict) else bg) or None)]
    elif L == "barbell":
        P += [Item(shape("circle", 430, two, i), 540, 1130, 0, "pop"), stand(sc["main"], 900, z=2), ground(),
              Item(card(980, 40, INK), 540, 760, 1.5, "l", z=3, bob=60)]
        for k, e in enumerate((extra * 2)[:2]):
            x = (170, 910)[k]
            P += [Item(piece(e, 400, 400), x, 760, 2 + k * .5, "lr"[k], z=4, bob=60), Item(card(52, 250, rgb("mustard")), (395, 685)[k], 760, 2.5 + k * .5, "t", z=4, bob=60)]
    elif L == "orbit":
        spots = [(200, 720), (880, 720), (165, 1130), (915, 1130), (210, 1500), (870, 1500)]
        P += [Item(shape("burst", 500, two, i), 540, 1130, 0, "pop"), Item(piece(sc["main"], 960, 820), 540, 1190, 0, "b", z=3)]
        P += [Item(piece(e, 340, 340), *spots[k], 1 + k * .5, "lr"[k % 2], [-9, 8][k % 2], z=4 if k > 1 else 2) for k, e in enumerate(extra[:6])]
    elif L == "poster":
        P += [Item(card(860, 1120, CREAM), 540, 1130, 0, "b", 3), Item(card(740, 780, two), 540, 1170, .5, "pop", 3, z=2), Item(piece(sc["main"], 960, 840), 540, 1130, .5, "b", z=3)]
        P += [Item(piece(e, 420, 420), (190, 890)[k], 1500, 2.5 + k * .5, "lr"[k], [-8, 8][k], z=4) for k, e in enumerate(extra[:2])]
    elif L == "plate":  # food or an object is the star
        P += [Item(shape("circle", 480, two, i), 540, 1120, 0, "pop"), Item(piece(sc["main"], 860, 900), 540, 1120, 0, "b", z=2, spin=3 if sc["main"].get("kind") == "round" else 0)]
        P += [Item(piece(e, 560, 440), [250, 830, 540][k], [1420, 1420, 1500][k], 1.5 + k * .5, "lrb"[k], [-6, 6, 0][k], z=3) for k, e in enumerate(extra[:3])]
    else:  # hero
        P += [Item(shape(sc.get("shape", "burst"), 520, two, i), 540, 1090, 0, "pop"), stand(sc["main"], 1090), ground(bg if isinstance(bg, str) else bg and bg["photo"])]
        P += [Item(piece(e, 400, 400), [880, 200][k], [740, 1440][k], 2 + k * .5, "rl"[k], [7, -7][k], z=7) for k, e in enumerate(extra[:2])]
    return P + head


def calendar(i, year):
    im = card(620, 700, CREAM, 0); d = ImageDraw.Draw(im)
    d.rectangle((30, 30, 650, 180), fill=rgb(["red", "blue", "teal", "mustard"][i % 4]))
    for text, size, y in ((str(year), 84, 105), (MONTHS[i], 250, 455)):
        f = font(FACES[0] if FACES else None, size)
        while f.getlength(text) > 540: size -= 6; f = font(FACES[0] if FACES else None, size)
        l, t, r, b = f.getbbox(text)
        d.text((340 - (l + r) / 2, y - (t + b) / 2), text, font=f, fill=CREAM if y < 200 else INK)
    return im


class Show:
    """The whole video as a list of scenes; frame(n) draws any one picture of it."""
    def __init__(s, plan):
        s.plan, s.made = plan, {}
        s.scenes = [("intro", 10)] + [(k, 8) for k in range(len(plan["scenes"]))] + [("outro", 13)]
        s.start, n = [], 0
        for _, b in s.scenes: s.start.append(n); n += b * BEAT
        s.total = n

    def scene(s, i):
        if i in s.made: return s.made[i]
        what, p = s.scenes[i][0], s.plan
        if what == "intro":
            c = p.get("cover_colour", "mustard")
            items = [Item(shape("burst", 520, rgb(SECOND[c])), 540, 1020, 4.5, "pop"), Item(piece(p["cover"], 1000), 540, 1080, 4.5, "b", z=3)]
            for k, d in enumerate(str(p["year"])):
                tile = card(225, 310, rgb(["blue", "red", "purple", "teal"][k] if c == "mustard" else ["mustard", "red", "teal", "blue"][k]))
                f = font(FACES[k % len(FACES)] if FACES else None, 230); l, t, r, b = f.getbbox(d)
                ImageDraw.Draw(tile).text((142 - (l + r) / 2, 185 - (t + b) / 2), d, font=f, fill=CREAM)
                items.append(Item(tile, 171 + k * 246, 1470 + (k % 2) * 26, 5.5 + k * .5, "tb"[k % 2], [-5, 4, -3, 6][k], z=5))
        elif what == "outro":
            c = p.get("ending_colour", "green")
            items = [Item(shape("burst", 560, rgb(SECOND[c])), 540, 1000, 0, "pop")]
            mains, seen = [], set()
            for m in [p["cover"]] + [q["main"] for q in p["scenes"]]:
                m = {"photo": m} if isinstance(m, str) else m
                if m["photo"] not in seen: seen.add(m["photo"]); mains.append(m)
            spots = [(540, 960, 620), (230, 1090, 560), (850, 1090, 560), (400, 1280, 560), (700, 1300, 560), (170, 1430, 480), (920, 1440, 480), (540, 1500, 480)]
            items += [Item(piece(m, h, 560), x, y, .5 + k * .5, "bl"[k % 2] if x < 540 else "br"[k % 2], [-4, 4, 0][k % 3], z=2 + k) for k, (m, (x, y, h)) in enumerate(zip(mains, spots))]
            items.append(Item(torn(grain(Image.new("RGB", (1240, 420), rgb(SECOND[c])), 5), 5, 7, 13, "t"), 540, 1840, .5, "b", -.8, z=12))
            words = p.get("ending", "SEE YOU NEXT YEAR").upper().split()
            mid = (len(words) + 1) // 2
            items += letters(" ".join(words[:mid]), 330, 4, 130, rgb(c)) + (letters(" ".join(words[mid:]), 510, 5, 130, rgb(c)) if words[mid:] else [])
        else:
            c, items = p["scenes"][what]["colour"], build(p["scenes"][what], i, p)
        edge = torn(paper(c, i), 50 + i, 7, 14, "l")
        if len(s.made) > 1: s.made.pop(min(s.made))
        s.made[i] = (paper(c, i), sorted(items, key=lambda q: q.z), edge)
        return s.made[i]

    def draw(s, i, t):
        base, items, _ = s.scene(i)
        im = base.copy()
        if s.scenes[i][0] == "intro" and t < 5 * BEAT:
            k = min(11, max(0, int((t - 2) / 1.4)))
            for back in range(0, 3):
                q = k - back
                if q < 0: continue
                if back == 0: cal = calendar(q, s.plan["year"]).rotate(3, Image.BICUBIC, expand=True); im.paste(cal, (540 - cal.width // 2, 930 - cal.height // 2), cal)
                else:
                    r = random.Random(q); cal = calendar(q, s.plan["year"]).rotate(r.uniform(-30, 30) * back, Image.BICUBIC, expand=True)
                    im.paste(cal, (int(540 + r.uniform(-450, 450) * back - cal.width / 2), int(930 - 480 * back - cal.height / 2)), cal)
        for q in items: q.draw(im, t)
        return im

    def frame(s, n):
        i = max(k for k, a in enumerate(s.start) if a <= n)
        t = n - s.start[i]
        now = s.draw(i, t)
        if i == 0 or t > 2: return now
        before = s.draw(i - 1, s.start[i] - s.start[i - 1] - 1)
        dx = [760, 300, 70][t]  # the new sheet is pulled over the old one
        edge = s.scene(i)[2].getchannel("A")
        before.paste(Image.composite(now, Image.new("RGB", (W, H), CREAM), s.scene(i)[2].convert("RGB").convert("L").point(lambda v: 255)), (dx, 0), edge)
        return before


# ---------- sound: written here, no samples ----------
def music(show, path):
    sr, beat = 44100, BEAT / FPS
    beats = show.total / BEAT
    y = np.zeros(int(sr * (beats * beat + .05))); rng = np.random.default_rng(11)
    T = lambda d: np.arange(int(sr * d)) / sr
    def add(b, sig, g):
        i = max(0, int(b * beat * sr)); n = min(len(sig), len(y) - i)
        if n > 0: y[i:i + n] += sig[:n] * g
    def hiss(d, decay):
        n = rng.standard_normal(len(T(d))); return (n - np.convolve(n, np.ones(60) / 60, "same")) * np.exp(-T(d) * decay)
    def pluck(f, d=.35, decay=9):
        t = T(d); return sum(np.sin(2 * np.pi * f * k * t) / k ** 1.6 for k in (1, 2, 3, 4)) * np.exp(-t * decay) * np.minimum(1, t * 400)
    t = T(.26); kick = np.sin(2 * np.pi * (46 * t + 75 * (1 - np.exp(-t * 32)) / 32)) * np.exp(-t * 14)
    t = T(.34); rip = hiss(.34, 1) * (.4 + .6 * rng.random(len(t) // 180 + 1).repeat(180)[:len(t)]) * np.sin(np.pi * t / t[-1]) ** .7
    snip = np.concatenate([hiss(.03, 90), np.zeros(700), hiss(.05, 70)])
    hz = lambda m: 440 * 2 ** ((m - 69) / 12)
    bars = [(45, (57, 60, 64, 69, 72, 76, 69, 64)), (41, (57, 60, 65, 69, 72, 65, 72, 69)), (48, (60, 64, 67, 72, 76, 67, 72, 67)), (43, (55, 62, 67, 69, 74, 62, 69, 67))]
    end = show.start[-1] / BEAT + 9
    for b in range(int(beats)):
        root, notes = bars[(b // 4) % 4]
        if b >= end: break
        add(b, kick, .85 if b > 4 else .4)
        if b > 4 and b % 2: add(b, hiss(.16, 30), .3)
        for h in (0, .5): add(b + h, hiss(.04, 110), .08); add(b + h, pluck(hz(notes[int(b % 4 * 2 + h * 2)] + 12)), .09)
        add(b + .5, pluck(hz(root), .22, 11), .32)
    for m in (45, 57, 60, 64, 69): add(end, pluck(hz(m), 1.6, 2.2), .14)
    for a in show.start[1:]:
        add(a / BEAT - .1, rip, .45)
        for h in (.5, 1.5, 2, 2.5): add(a / BEAT + h, snip, .16)
    y = np.tanh(y * 1.6) * .6
    y[-int(sr * 1.2):] *= np.linspace(1, 0, int(sr * 1.2))
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y * 32767).astype("<i2").tobytes())


# ---------- commands ----------
def ffmpeg():
    p = shutil.which("ffmpeg")
    if p: return p
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return None


def read_plan():
    plan = json.load(open(os.path.join(HOME, "plan.json")))
    names, bad = set(os.listdir(PHOTOS)), []
    if not plan.get("scenes"): bad.append("scenes is empty")
    specs = [("cover", plan.get("cover"))]
    for i, sc in enumerate(plan.get("scenes", [])):
        tag = f"scene {i + 1} ({sc.get('month', '?')})"
        for k in ("month", "caption", "colour", "main"):
            if not sc.get(k): bad.append(f"{tag}: {k} is missing")
        if sc.get("colour") not in COLOURS: bad.append(f"{tag}: colour must be one of {', '.join(COLOURS)}")
        if i and sc.get("colour") == plan["scenes"][i - 1].get("colour"): bad.append(f"{tag}: same colour as the scene before")
        if sc.get("layout", "hero") not in ("hero", "mountain", "barbell", "orbit", "poster", "plate"): bad.append(f"{tag}: unknown layout")
        if sc.get("layout") == "barbell" and not sc.get("extra"): bad.append(f"{tag}: barbell needs one or two extra photos")
        if isinstance(sc.get("main"), str): sc["main"] = {"photo": sc["main"]}
        specs += [(tag, sc.get("main"))] + [(tag, e) for e in sc.get("extra", [])] + ([(tag, sc["background"])] if sc.get("background") else [])
        if sc.get("layout") == "plate" and isinstance(sc.get("main"), dict) and not sc["main"].get("outline") and sc["main"].get("cut") != "print":
            sc["main"]["kind"] = "round"
    for tag, e in specs:
        e = {"photo": e} if isinstance(e, str) else e or {}
        if e.get("photo") not in names: bad.append(f"{tag}: no photo called {e.get('photo')}")
        for b in [e.get("box", (0, 0, 1, 1))] + list(e.get("inside", [])) + list(e.get("outside", [])):
            if len(b) != 4 or not (0 <= b[0] < b[2] <= 1 and 0 <= b[1] < b[3] <= 1): bad.append(f"{tag}: a box must be [left, top, right, bottom] between 0 and 1")
        o = e.get("outline")
        if o and (len(o) < 8 or any(len(q) != 2 or not (0 <= q[0] <= 1 and 0 <= q[1] <= 1) for q in o)): bad.append(f"{tag}: outline needs at least 8 [x, y] points between 0 and 1")
    if bad: sys.exit("plan.json needs fixing:\n- " + "\n- ".join(bad))
    return plan


def sheet(tiles, path, cols, size, ruler=False):
    rows = -(-len(tiles) // cols)
    out = Image.new("RGB", (cols * (size[0] + 12), rows * (size[1] + 44)), "#777777"); d = ImageDraw.Draw(out)
    for i, (label, im) in enumerate(tiles):
        x, y = i % cols * (size[0] + 12) + 6, i // cols * (size[1] + 44) + 38
        im = im.copy(); im.thumbnail(size)
        out.paste(im.convert("RGB"), (x, y), im if im.mode == "RGBA" else None)
        if ruler:  # thin lines every tenth, to help read positions between 0 and 1
            for k in range(1, 10):
                u, v = x + im.width * k // 10, y + im.height * k // 10
                d.line((u, y, u, y + im.height), fill="#FFE600"); d.line((x, v, x + im.width, v), fill="#FFE600")
                d.text((u + 2, y), f".{k}", font=font(TYPE, 15), fill="#FFE600", stroke_width=2, stroke_fill="black"); d.text((x + 2, v + 1), f".{k}", font=font(TYPE, 15), fill="#FFE600", stroke_width=2, stroke_fill="black")
        d.text((x, y - 32), label, font=font(TYPE, 20), fill="white")
    out.save(path, quality=88); print("Look at", path)


def main():
    cmd, t0 = sys.argv[1] if len(sys.argv) > 1 else "check", time.time()
    limit = float(sys.argv[2]) if len(sys.argv) > 2 else 30
    late = lambda: time.time() - t0 > limit
    for d in (WORK, FRAMES, PHOTOS): os.makedirs(d, exist_ok=True)
    if cmd == "check":
        print("OpenCV:", cv2 is not None, "| person finder:", cv2 is not None and person_finder() is not None, FINDER.get("why", ""), "| ffmpeg:", ffmpeg() or "none", "| letter fonts:", len(FACES or []), "| typewriter font:", TYPE)
    elif cmd == "photos":
        found, bad = [], []
        for z in glob.glob(os.path.join(HOME, "*.zip")):
            with zipfile.ZipFile(z) as f:
                for n in f.namelist():
                    if n.endswith("/") or "__MACOSX" in n or os.path.basename(n).startswith("."): continue
                    flat = "_".join(q for q in n.replace("\\", "/").split("/")[-2:])  # month folder + file name
                    open(os.path.join(WORK, "up_" + flat), "wb").write(f.read(n))
        up = glob.glob(os.path.join(WORK, "up_*")) + [p for p in glob.glob(os.path.join(HOME, "*")) if p.lower().endswith((".jpg", ".jpeg", ".png", ".webp", ".heic")) and os.path.basename(p) not in ("photos.jpg", "cutouts.jpg", "stills.jpg")]
        try:
            import pillow_heif; pillow_heif.register_heif_opener()
        except ImportError:
            pass
        for p in sorted(up):
            name = os.path.basename(p).replace("up_", "", 1)
            try:
                im = ImageOps.exif_transpose(Image.open(p)); im.load()
            except Exception:
                bad.append(name); continue
            alpha = "A" in im.getbands() or "transparency" in im.info
            name = os.path.splitext(name)[0].replace(" ", "_") + (".png" if alpha else ".jpg")
            im = im.convert("RGBA" if alpha else "RGB"); im.thumbnail((1600, 1600))
            clean = Image.new(im.mode, im.size); clean.paste(im); clean.save(os.path.join(PHOTOS, name), quality=93)  # leaves location data behind
            found.append((name, im))
        if found: sheet(found, os.path.join(HOME, "photos.jpg"), 3, (620, 760), True)
        print(len(found), "photos:", ", ".join(n for n, _ in found))
        if bad: print("COULD NOT OPEN (ask for JPG or PNG copies):", ", ".join(bad))
    elif cmd == "cutouts":
        plan, tiles, seen = read_plan(), [], set()
        for e in [plan["cover"]] + [q for sc in plan["scenes"] for q in [sc["main"]] + sc.get("extra", [])]:
            e = {"photo": e} if isinstance(e, str) else e
            key = json.dumps(e, sort_keys=True)
            if key in seen: continue
            seen.add(key)
            if late(): print("NOT FINISHED: run the same command again."); return
            how = "circle" if e.get("kind") == "round" else "torn print" if e.get("cut") == "print" else cut_mask(load(e["photo"]), e)[1]
            back = Image.new("RGBA", (440, 440), rgb("teal") + (255,)); im = piece(e, 400, 400); back.paste(im, ((440 - im.width) // 2, (440 - im.height) // 2), im)
            tiles.append((e["photo"][:34], back)); print(e["photo"], "->", how)
        sheet(tiles, os.path.join(HOME, "cutouts.jpg"), 4, (440, 440))
    elif cmd == "stills":
        plan = read_plan(); show, tiles = Show(plan), []
        stamp = "%08x" % hash_text(json.dumps(plan, sort_keys=True))
        for i in range(len(show.scenes)):
            for w, t in (("early", 5), ("end", show.scenes[i][1] * BEAT - 1)):
                p = os.path.join(WORK, f"still_{stamp}_{i}_{w}.png")
                if not os.path.exists(p):
                    if late(): print(f"{len(tiles)} of {2 * len(show.scenes)} stills. NOT FINISHED: run the same command again."); return
                    im = show.draw(i, t); im.thumbnail((324, 576)); im.save(p + ".tmp", "PNG"); os.replace(p + ".tmp", p)
                tiles.append((f"{show.scenes[i][0]} {w}", Image.open(p)))
        sheet(tiles, os.path.join(HOME, "stills.jpg"), 6, (324, 576))
    elif cmd == "render":
        plan = read_plan(); show = Show(plan)
        stamp, mark = str(hash_text(json.dumps(plan, sort_keys=True))), os.path.join(FRAMES, "plan.txt")
        if not os.path.exists(mark) or open(mark).read() != stamp:  # the plan changed, so start the frames again
            for p in glob.glob(FRAMES + "/*.jpg"): os.remove(p)
            open(mark, "w").write(stamp)
        name = lambda n: os.path.join(FRAMES, f"{n:05d}.jpg")
        for n in range(show.total):
            if os.path.exists(name(n)): continue
            if time.time() - t0 > limit:
                print(f"{n} of {show.total} frames. NOT FINISHED: run the same command again."); return
            show.frame(n).save(name(n) + ".tmp", "JPEG", quality=93); os.replace(name(n) + ".tmp", name(n))
        if time.time() - t0 > limit * .6:
            print("All frames are drawn. NOT FINISHED: run the same command once more to join them."); return
        wav, out = os.path.join(WORK, "music.wav"), os.path.join(HOME, "recap.mp4")
        music(show, wav); exe = ffmpeg()
        used = sorted({(e if isinstance(e, str) else e["photo"]) for e in [plan["cover"]] + [q for sc in plan["scenes"] for q in [sc["main"], sc.get("background")] + sc.get("extra", [])] if e})
        print(len(used), "photos used:", ", ".join(used), "| not used:", ", ".join(sorted(set(os.listdir(PHOTOS)) - set(used))) or "none")
        if exe:
            for extra in (["-c:v", "libx264", "-preset", "veryfast", "-crf", "21", "-maxrate", "6M", "-bufsize", "12M"], ["-c:v", "mpeg4", "-b:v", "6M"]):
                r = subprocess.run([exe, "-y", "-v", "error", "-framerate", str(FPS), "-i", FRAMES + "/%05d.jpg", "-i", wav, *extra, "-vf", "scale=out_range=tv,format=yuv420p", "-color_range", "tv", "-r", "30", "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], capture_output=True, text=True)
                if r.returncode == 0: break
            else: sys.exit("ffmpeg failed: " + r.stderr[-400:])
            print(f"DONE: {out}, {show.total / FPS:.1f} s, {os.path.getsize(out) / 1e6:.1f} MB, with music")
        elif cv2 is not None:
            v = cv2.VideoWriter(out, cv2.VideoWriter_fourcc(*"mp4v"), FPS, (W, H))
            for n in range(show.total):
                v.write(cv2.imread(name(n)))
            v.release(); shutil.copy(wav, os.path.join(HOME, "music.wav"))
            print(f"DONE WITHOUT SOUND: {out}. There is no ffmpeg here, so the music is a separate file, music.wav")
        else: sys.exit("This computer has neither ffmpeg nor OpenCV, so it cannot save a video.")
    else: sys.exit(__doc__)


if __name__ == "__main__":
    main()
