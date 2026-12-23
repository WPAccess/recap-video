# ---------- movie trailer: serious title cards, slow pushes, fast cuts, then the title ----------
STYLE, BEAT, INTRO, OUTRO, MOVE, TRANSITION, CUTS_PEOPLE = "movie-trailer", 15, 75, 225, 10, ("black",), False
PAGES, PHOTOS_PER_PAGE, PHOTO_TEXT = (3, 6), (1, 2), {}
TOP, FIELDS, END = {"card": (18, False)}, {"card": (20, True), "caption": (18, False)}, {"tagline": (28, False), "note": (20, False)}


def extra_checks(plan, say, bad):
    pass


def finish(out, n):
    g = np.random.default_rng(n % 12).integers(96, 160, (480, 270)).astype("uint8")
    out = ImageChops.add(out, Image.fromarray(g).resize((W, H)).convert("RGB"), 1, -128)
    d = ImageDraw.Draw(out); d.rectangle((0, 0, W, 190), fill="#000000"); d.rectangle((0, H - 190, W, H), fill="#000000")
    return out


def gold(s, size, maxw=980, spread=0):
    s = " ".join(str(s)) if spread else str(s); key = ("gold", s, size, maxw)
    if key not in SPRITES:
        t = words(s, "serif", size, "#ffffff", maxw)
        grad = gradient("#fff3cf", "#a8731f", t.width, t.height).convert("RGBA"); grad.putalpha(t.getchannel("A")); SPRITES[key] = grad
    return SPRITES[key]


def card(plan, s, t, size):
    out = Image.new("RGB", (W, H), "#000000")
    lines = wrap(s.upper(), "serif", 96, 900)
    for i, line in enumerate(lines): put(out, gold(line, 96), 540, 960 + (i - (len(lines) - 1) / 2) * 130, 1 + t * .0014, 0, min(ramp(t, 0, 10), 1 - ramp(t, size - 8, size)))
    return out


def shot(spec, t, size, push, shake=0, look=True):
    spec = spec_of(spec); key = ("shot", json.dumps(spec, sort_keys=True), look)
    if key not in SPRITES:
        im = ImageOps.fit(flat(spec).convert("RGB"), (1242, 2208), Image.LANCZOS, centering=(.5, .4))
        if look:
            im = ImageEnhance.Brightness(ImageEnhance.Contrast(ImageEnhance.Color(im).enhance(.7)).enhance(1.18)).enhance(.88)
            shade_ = Image.new("RGB", (W, H), "#ffffff"); shade(shade_, .7); im = ImageChops.multiply(im, shade_.resize(im.size))
        SPRITES[key] = im
    im = SPRITES[key]; z = 1.02 + push * t / max(1, size); w, h = im.width / z, im.height / z
    x, y = (im.width - w) / 2 + (rand("x", t) - .5) * shake, (im.height - h) / 2 + (rand("y", t) - .5) * shake
    return im.resize((W, H), Image.BILINEAR, box=(x, y, x + w, y + h))


def opening(plan, t, size):
    return card(plan, plan.get("card") or "This year", t, size)


def page(plan, p, i, t, size):
    first = max(30, size // 3); ph = p["photos"]
    if t < first: return card(plan, p["card"], t, first)
    each = (size - first) // len(ph); j = min(len(ph) - 1, (t - first) // each); u = t - first - j * each
    out = shot(ph[j], u, each, .14 + .04 * (i % 2))
    a = min(ramp(u, 0, 8), 1 if j < len(ph) - 1 else 1 - ramp(u, each - 7, each))
    out = Image.blend(Image.new("RGB", out.size, "#000000"), out, a)
    if p.get("caption") and j == len(ph) - 1:
        put(out, words(p["caption"], "serif", 100, "#ffffff", 960, 6, "#000000"), 540, 1500, .9 + .1 * ramp(u, 4, 12), 0, ramp(u, 3, 9))
    return out


def ending(plan, t, size):
    every = [e for p in plan["pages"] for e in p["photos"]] + [plan["cover"]]
    lengths = [12, 12, 10, 10, 8, 8, 8, 6, 6, 6, 4, 4]; at = 0
    for j, n in enumerate(lengths):
        if t < at + n: out = shot(every[j % len(every)], t - at, 30, .5, 30); return Image.blend(out, Image.new("RGB", out.size, "#ffffff"), .35 if t - at < 2 else 0)
        at += n
    u = t - at; hit = max(0, 1 - u / 12); e = plan["ending"]
    bg = shot(e.get("photo") or plan["cover"], u, size - at, .12)
    out = Image.blend(Image.new("RGB", (W, H), "#000000"), bg, .36 * ramp(u, 0, 30))
    s = 1 + hit * .25 + u * .0004
    put(out, gold(plan["name"].upper(), 170, 960), 540, 900, s, 0, 1, 14); put(out, gold(plan["year"], 270), 540, 1150, s, 0, 1, 14)
    late = u >= 62
    put(out, gold((e.get("note") or f"See you in {plan['year'] + 1}") if late else (e.get("tagline") or "Based on a true story"), 62), 540, 1380, 1, 0, ramp(u, 66, 76) if late else ramp(u, 24, 34) * (1 - ramp(u, 54, 62)))
    return out


def music(mix, plan, show):
    for f in range(0, FRAMES_TOTAL - OUTRO, 60): mix.add(f, tone(33, 2.2, "brass", 1.2, .06), .30); mix.add(f, kick(.5), .5)
    for f in range(0, FRAMES_TOTAL - OUTRO, BEAT): mix.add(f, hat(), .06); mix.add(f, tone(45 + (f // 120) % 3, .3, "tri", 9), .22)
    for f in range(0, FRAMES_TOTAL - OUTRO, 8): mix.add(f, tone(69 + (f // 120) * 2 % 12, .2, "saw", 14), .05 + .08 * f / FRAMES_TOTAL, .4 if f % 16 else -.4)
    for kind, i, start, size in show.parts:
        if start: mix.add(start - 8, whoosh(.5), .2)
        if kind == "page": mix.add(start, kick(.6), .8); mix.add(start + max(30, size // 3), noisy(.8, 5, 6), .18)
    at = FRAMES_TOTAL - OUTRO
    for n in (12, 12, 10, 10, 8, 8, 8, 6, 6, 6, 4, 4): mix.add(at, kick(.2), .6); mix.add(at, snare(), .35); at += n
    mix.add(at, kick(1.2), 1.0); mix.add(at, noisy(1.6, 3, 5), .28)
    for m in (33, 45, 57, 60, 64): mix.add(at, tone(m, 4.0, "brass", .7, .05), .14)
