# ---------- comic book: a cover, pages of panels with captions and bubbles, and a last splash ----------
STYLE, BEAT, INTRO, OUTRO, MOVE, TRANSITION, CUTS_PEOPLE = "comic-book", 15, 90, 120, 7, ("slide",), True
PAGES, PHOTOS_PER_PAGE, PHOTO_TEXT = (3, 6), (1, 3), {"caption": 24, "say": 22, "pow": 8}
TOP, FIELDS, END = {"series": (24, False)}, {}, {"text": (12, False), "note": (30, False), "shout": (10, False)}
INK = "#111111"


def extra_checks(plan, say, bad):
    pass


def finish(out, n):
    return out


def rays(f, a, b):
    im = Image.new("RGB", (540, 960), b); d = ImageDraw.Draw(im)
    for i in range(20):
        s = i * 18 + f * .7; d.pieslice((-830, -600, 1370, 1600), s, s + 9, fill=a)
    im = im.resize((W, H), Image.BILINEAR)
    if "dots" not in SPRITES:
        m = Image.new("L", (W, H), 0); q = ImageDraw.Draw(m)
        for y in range(0, H, 18):
            for x in range(0, W, 18): q.ellipse((x + 4, y + 4, x + 13, y + 13), fill=38)
        SPRITES["dots"] = m
    im.paste((0, 0, 0), (0, 0), SPRITES["dots"])
    return im


def burst(out, s, x, y, k, colour, scale=1.0, rot=-8):
    if k <= 0 or not s: return
    key = ("burst", s, colour)
    if key not in SPRITES:
        im = Image.new("RGBA", (600, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im); pts = []
        for i in range(28):
            a = i / 28 * 2 * math.pi; q = .72 if i % 2 else 1 + (.12 if i % 4 else 0); pts.append((300 + math.cos(a) * 240 * q, 200 + math.sin(a) * 150 * q))
        d.polygon([(px + 10, py + 12) for px, py in pts], fill=INK); d.polygon(pts, fill=colour, outline=INK, width=9)
        put(im, words(s, "big", 130, "#ffffff", 350, 9, INK), 300, 200); SPRITES[key] = im
    put(out, SPRITES[key], x, y, k * scale, rot)


def bubble(s, maxw):
    key = ("bubble", s, maxw)
    if key not in SPRITES:
        t = words(s, "bold", 44, INK, maxw - 80); w, h = t.width + 80, t.height + 56
        im = Image.new("RGBA", (w, h + 56), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.polygon([(w * .4, h - 14), (w * .42, h + 52), (w * .4 + 62, h - 14)], fill="#ffffff", outline=INK, width=8)
        d.rounded_rectangle((0, 0, w - 1, h - 1), h // 2, fill="#ffffff", outline=INK, width=8)
        d.rectangle((w * .4 + 9, h - 12, w * .4 + 45, h - 7), fill="#ffffff"); im.alpha_composite(t, (40, 28)); SPRITES[key] = im
    return SPRITES[key]


BOXES = {1: [(40, 200, 1000, 1500)], 2: [(40, 200, 1000, 740), (40, 965, 1000, 735)], 3: [(40, 200, 1000, 720), (40, 945, 488, 755), (552, 945, 488, 755)]}
SHOUTS = ["#7fe0ff", "#ffd23f", "#ff5a5f"]


def page(plan, p, i, t, size):
    out = Image.new("RGB", (W, H), "#fdf6e3"); d = ImageDraw.Draw(out); ph = p["photos"]; gap = max(20, (size - 30) // len(ph))
    boxes = BOXES[len(ph)]
    for j, (e, (x, y, w, h)) in enumerate(zip(ph, boxes)):
        at = 4 + j * gap
        if t < at: d.rectangle((x, y, x + w, y + h), outline="#e3dcc8", width=9); continue
        k = ease(ramp(t, at, at + 5)); e = spec_of(e)
        pan = Image.new("RGB", (w, h), INK); z = 1 + max(0, t - at) * .0009
        pw, ph_ = w - 24, h - 24; base = photo(e, int(pw * 1.08), int(ph_ * 1.08)); bw, bh = base.width / z / 1.0, base.height / z
        pan.paste(base.resize((pw, ph_), Image.BILINEAR, box=((base.width - bw) / 2, (base.height - bh) / 2, (base.width + bw) / 2, (base.height + bh) / 2)), (12, 12))
        d.rectangle((x + 10, y + 12, x + w + 10, y + h + 12), fill=INK)
        put(out, pan, x + w / 2, y + h / 2, 1.3 - .3 * k, (1 - k) * 5)
        pop = back(ramp(t, at + 7, at + 14))
        if e.get("caption") and k >= 1:
            lab = tag(e["caption"], "bold", 44, INK, "#ffe45c", (20, 14), w - 20, 0, 8, INK); out.paste(lab, (x - 6, y - 14), lab)
        if e.get("pow"): burst(out, e["pow"].upper(), x + w * .68, y + h - 110, ramp(t, at + 7, at + 14) and pop, SHOUTS[(i + j) % 3], .8 if w < 600 else 1)
        if e.get("say") and pop > 0: put(out, bubble(e["say"], w - 30), x + w / 2, y + (175 if e.get("caption") else 105), min(1.1, pop))
    return out


def opening(plan, t, size):
    out = rays(t, "#ffd23f", "#ff9f1c"); me = person(plan["cover"], 1150, 1000, 12)
    put(out, me, 540, H - me.height / 2 + 30, .96 + t * .0009, 0, 1, 20)
    put(out, words((plan.get("series") or "The fairly amazing").upper(), "big", 100, INK, 960), 540, 290)
    put(out, words(plan["name"].upper(), "big", 270, "#e4263a", 990, 14, INK), 540, 490, back(ramp(t, 0, 10)))
    burst(out, f"{plan['year']}!", 250, 1430, back(ramp(t, 14, 22)) if t >= 14 else 0, "#22a7f0", .95)
    return out


def ending(plan, t, size):
    e = plan["ending"]; out = rays(t, "#22a7f0", "#6fd0ff"); me = person(e.get("photo") or plan["cover"], 1080, 960, 12)
    put(out, me, 540, H - me.height / 2 + 30, .94 + t * .0007, 0, 1, 20)
    put(out, words((e.get("text") or "THE END?").upper(), "big", 240, "#ffd23f", 990, 14, INK), 540, 340, back(ramp(t, 0, 9)))
    if t >= 22: put(out, tag(e.get("note") or "To be continued...", "bold", 56, INK, "#ffe45c", (34, 20), 960, 0, 9, INK), 540, 560, back(ramp(t, 22, 30)))
    burst(out, (e.get("shout") or f"IN {plan['year'] + 1}!").upper(), 540, 1530, back(ramp(t, 52, 60)) if t >= 52 else 0, "#e4263a", 1.5, -5)
    return out


def music(mix, plan, show):
    mix.band(0, FRAMES_TOTAL - 16, BEAT, [(52, 55, 59), (48, 52, 55), (55, 59, 62), (50, 54, 57)], [76, 76, 0, 79, 0, 81, 79, 0, 74, 74, 0, 76, 0, 79, 83, 0], "square", "kskk", .8, "saw")
    for kind, i, start, size in show.parts:
        if start: mix.add(start - 4, whoosh(), .22)
        if kind == "page":
            n = len(plan["pages"][i]["photos"]); gap = max(20, (size - 30) // n)
            for j in range(n): mix.add(start + 4 + j * gap, kick(.4), .9); mix.add(start + 4 + j * gap, noisy(.2, 16, 4), .22); mix.add(start + 11 + j * gap, tone(84 + j * 3, .25, "square", 10), .08)
