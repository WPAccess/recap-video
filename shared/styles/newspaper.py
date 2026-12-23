# ---------- newspaper: a front page for every chapter of the year ----------
STYLE, BEAT, INTRO, OUTRO, MOVE, TRANSITION, CUTS_PEOPLE = "newspaper", 12, 108, 144, 9, ("drop", "drop"), False
PAGES, PHOTOS_PER_PAGE, PHOTO_TEXT = (3, 8), (1, 3), {}
TOP = {"headline": (34, True), "caption": (48, False), "story": (260, False)}
FIELDS = {"date": (22, True), "headline": (34, True), "caption": (48, False), "story": (260, True), "seal": (12, False)}
END = {"headline": (24, False), "caption": (48, False), "seal": (12, False)}
INK, RED = "#1c1916", "#b3261e"


def extra_checks(plan, say, bad):
    pass


def finish(out, n):
    return out


def printed(spec, w, h):
    """The photo as a newspaper prints it: black dots."""
    spec = spec_of(spec); key = ("printed", json.dumps(spec, sort_keys=True), w, h)
    if key not in SPRITES:
        g = ImageOps.autocontrast(photo(spec, w, h).convert("L"), 1); a = np.asarray(ImageEnhance.Brightness(g).enhance(1.08), float) / 255
        y, x = np.mgrid[0:h, 0:w]; u, v = (x + y) * .5, (x - y) * .5; screen = (np.cos(u * 2 * np.pi / 6) + np.cos(v * 2 * np.pi / 6)) / 4 + .5
        ink = np.clip((screen - a) * 3 + .5, 0, 1); mix = a * .45 + (1 - ink) * .55
        SPRITES[key] = ImageOps.colorize(Image.fromarray((mix * 255).astype("uint8")), INK, "#e8dfcb")
    return SPRITES[key]


def column(d, s, x, y, w, bottom, size=40):
    lines = wrap(s, "book", size, w)
    while size > 22 and y + len(lines) * size * 1.3 > bottom: size -= 2; lines = wrap(s, "book", size, w)
    for i, line in enumerate(lines):
        if y + (i + 1) * size * 1.3 > bottom + 4: break
        d.text((x, y + i * size * 1.3), line, font=font("book", size), fill=INK)


def sheet_of(plan, date, headline, photos, caption, story, t, key):
    k = ("news", key)
    if k not in SPRITES:
        base = paper("#e8dfcb", 5, 6); d = ImageDraw.Draw(base)
        put(base, words(f"The {plan['name']} Times", "fraktur", 126, INK, 940), 540, 190)
        for y in (265, 275, 345, 355): d.rectangle((60, y, 1020, y + 4), fill=INK)
        d.text((70, 292), date, font=font("serif", 32), fill=INK); right = f"All about {plan['name']}"; d.text((1010 - font("serif", 32).getlength(right), 292), right, font=font("serif", 32), fill=INK)
        top = block(base, headline.upper(), "serif", 108, 540, 385, 950, INK, 3, 1.1) + 20
        SPRITES[k] = (base, int(top))
    base, top = SPRITES[k]; out = base.copy(); d = ImageDraw.Draw(out); ph = max(520, min(900, 1450 - top))
    widths = {1: [(60, 960)], 2: [(60, 550), (630, 390)], 3: [(60, 306), (386, 306), (714, 306)]}[len(photos)]
    for j, (e, (x, w)) in enumerate(zip(photos, widths)):
        k_ = ramp(t, 6 + j * 10, 16 + j * 10)
        d.rectangle((x - 3, top - 3, x + w + 2, top + ph + 2), outline=INK, width=4)
        if k_ > 0: out.paste(printed(e, w, ph).crop((0, 0, w, max(1, int(ph * k_)))), (x, top))
    y = top + ph + 14
    if caption:
        for line in wrap(caption, "serif", 30, 950)[:2]: d.text((64, y), line, font=font("serif", 30), fill=INK); y += 40
    if story:
        d.rectangle((60, y + 8, 1020, y + 11), fill=INK); words_ = story.split(); half = (len(words_) + 1) // 2
        column(d, " ".join(words_[:half]), 64, y + 28, 455, 1850); column(d, " ".join(words_[half:]), 562, y + 28, 455, 1850); d.line((540, y + 30, 540, 1840), fill=INK, width=2)
    return out


def seal(out, s, t, at, x=720, y=1180):
    if t < at or not s: return
    k = ramp(t, at, at + 5) ** 2; put(out, tag(s.upper(), "serif", 90, RED, "#e8dfcbd8", (30, 22), 760, 0, 11, RED), x, y, 2.4 - 1.4 * k, 12, min(1, k * 1.5))


def opening(plan, t, size):
    return sheet_of(plan, f"The {plan['year']} issue", plan["headline"], [plan["cover"]], plan.get("caption"), plan.get("story"), t + 30, "open")


def page(plan, p, i, t, size):
    out = sheet_of(plan, p["date"], p["headline"], p["photos"], p.get("caption"), p["story"], t, i)
    seal(out, p.get("seal"), t, size - 40)
    return out


def ending(plan, t, size):
    e = plan["ending"]
    out = sheet_of(plan, f"Last page of {plan['year']}", e.get("headline") or f"See you in {plan['year'] + 1}", [e.get("photo") or plan["cover"]], e.get("caption"), "", t, "end")
    seal(out, e.get("seal") or "The end", t, 70, 720, 1420)
    return out


def music(mix, plan, show):
    mix.band(0, FRAMES_TOTAL - 16, BEAT, [(62, 65, 69), (55, 59, 62), (60, 64, 67), (57, 61, 64)], [74, 0, 77, 0, 81, 79, 0, 77, 72, 0, 76, 79, 0, 76, 73, 0], "square", "k.s.", .8, "tri", False, .14)
    for _, i, start, size in show.parts:
        if start: mix.add(start - 3, whoosh(.25), .2); mix.add(start + 7, kick(), .6); mix.add(start + 7, noisy(.12, 30, 4), .18)
        for k in range(14): mix.add(start + 10 + k * 2, noisy(.02, 200), .10, rand(k) - .5)
