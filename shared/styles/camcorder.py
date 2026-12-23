# ---------- camcorder: an old home tape with shaky hands, zooms, date stamps and a rewind ----------
STYLE, BEAT, INTRO, OUTRO, MOVE, TRANSITION, CUTS_PEOPLE = "camcorder", 15, 60, 180, 6, ("static",), False
PAGES, PHOTOS_PER_PAGE, PHOTO_TEXT = (4, 10), (1, 1), {}
TOP, FIELDS, END = {"label": (24, False)}, {"date": (14, True), "message": (26, True)}, {"text": (18, False), "note": (26, False)}
BLUE = "#1414c8"


def extra_checks(plan, say, bad):
    pass


def finish(out, n):
    r, g, b = out.split(); out = Image.merge("RGB", (ImageChops.offset(r, 6, 0), g, ImageChops.offset(b, -4, 0)))
    if "lines" not in SPRITES:
        a = np.zeros((H, W), "uint8"); a[::6] = 55; a[1::6] = 55; SPRITES["lines"] = Image.fromarray(a)
    out.paste((0, 0, 0), (0, 0), SPRITES["lines"])
    band = Image.new("L", (W, 120), 36); out.paste((255, 255, 255), (0, (n * 23) % 2500 - 300), band)
    return shade(out, .3)


def osd(out, s, size, y, x=None, fill="#ffffff", maxw=940):
    im = words(s, "mono", size, fill, maxw, 3, "#101010")
    put(out, im, W / 2 if x is None else x + im.width / 2, y + im.height / 2)


def clip(spec, t, i):
    spec = spec_of(spec); key = ("tape", json.dumps(spec, sort_keys=True))
    if key not in SPRITES:
        im = ImageOps.fit(flat(spec).convert("RGB"), (1188, 2112), Image.LANCZOS, centering=(.5, .4))
        SPRITES[key] = ImageEnhance.Brightness(ImageEnhance.Color(ImageEnhance.Contrast(im).enhance(1.12)).enhance(1.3)).enhance(1.04)
    im = SPRITES[key]; u = t // 2 * 2; k = ramp(u, 12, 52); zi = 1.0 + (.45 if i % 3 == 1 else .06) * (k if i % 3 != 0 else 1 - k)
    w, h = im.width / zi / 1.04, im.height / zi / 1.04
    x = (im.width - w) / 2 + math.sin(u / 7 + i) * 14 + math.sin(u / 3.1) * 5 + (60 - 120 * k if i % 3 == 2 else 0)
    y = (im.height - h) / 2 + math.cos(u / 8.3) * 16 + math.sin(u / 2.7) * 5
    x, y = min(max(0, x), im.width - w), min(max(0, y), im.height - h)
    out = im.resize((W, H), Image.BILINEAR, box=(x, y, x + w, y + h))
    hunt = max(0, 1 - abs(u - 54) / 6) * 6
    return out.filter(ImageFilter.GaussianBlur(1 + hunt))


def hud(out, t, seconds, battery):
    if t % 30 < 18: ImageDraw.Draw(out).ellipse((70, 232, 118, 280), fill="#ff3a3a")
    osd(out, "REC", 76, 224, 135); osd(out, f"0:00:{seconds:02d}", 76, 224, 700)
    d = ImageDraw.Draw(out); d.rectangle((900, 320, 1000, 366), outline="#ffffff", width=6); d.rectangle((1000, 334, 1012, 352), fill="#ffffff")
    d.rectangle((910, 330, 910 + int(80 * battery), 356), fill="#ff4a4a" if battery < .3 else "#ffffff")


def opening(plan, t, size):
    out = Image.new("RGB", (W, H), BLUE); osd(out, "PLAY >", 110, 220, 70); osd(out, plan["name"].upper(), 170, 700); osd(out, str(plan["year"]), 150, 930); osd(out, plan.get("label") or "do not record over this", 56, 1140)
    return out


def page(plan, p, i, t, size):
    out = clip(p["photos"][0], t, i)
    if "dim" not in SPRITES: SPRITES["dim"] = Image.fromarray(np.interp(np.arange(H), [0, 460, 1190, 1420, H], [150, 0, 0, 160, 80])[:, None].repeat(W, 1).astype("uint8"))
    out.paste((0, 0, 0), (0, 0), SPRITES["dim"])
    n = len(plan["pages"]); hud(out, t, int((INTRO + (FRAMES_TOTAL - INTRO - OUTRO) * i / n + t) / FPS), 1 - (i + t / size) / n * .85)
    if t > 10:
        for j, line in enumerate(wrap(p["message"].upper(), "mono", 70, 940)[:2]): osd(out, line, 70, 1280 + j * 90)
    osd(out, p["date"].upper(), 90, 1490, 70)
    return out


def ending(plan, t, size):
    pages = plan["pages"]; e = plan["ending"]
    if t < 75:  # rewinding the whole tape
        j = max(0, len(pages) - 1 - int(t / 75 * len(pages))); out = clip(pages[j]["photos"][0], 74 - t, j)
        out = ImageChops.offset(out, int((rand("j", t) - .5) * 50), 0); out = snow(out, .28, t)
        d = ImageDraw.Draw(out)
        for k in range(4): y = (t * 61 + k * 520) % 2100 - 80; d.rectangle((0, y, W, y + 24 + k * 12), fill="#dddddd")
        osd(out, "<< REW", 110, 220, 70); return out
    out = Image.new("RGB", (W, H), BLUE); osd(out, "STOP", 110, 220, 70)
    osd(out, (e.get("text") or f"See you in {plan['year'] + 1}").upper(), 110, 800); osd(out, e.get("note") or "please buy a new tape", 56, 980)
    return out


def music(mix, plan, show):
    mix.band(0, FRAMES_TOTAL - OUTRO, BEAT * 2, [(60, 64, 67), (64, 67, 71), (57, 60, 64), (53, 57, 60)], [76, 0, 74, 0, 72, 0, 71, 72, 0, 0, 76, 79, 77, 0, 0, 0], "tri", "k.s.", .7, "sine", True)
    mix.add(0, smooth(noisy(30.0, 0, 1, 9), 3), .02)
    for kind, i, start, size in show.parts:
        if start: mix.add(start - 3, noisy(.22, 6, 2), .2)
        mix.add(start + 2, tone(96, .12, "square", 12), .07)
    a = FRAMES_TOTAL - OUTRO
    for k in range(36): mix.add(a + k * 2, tone(60 + k, .08, "square", 20), .10)
    mix.add(a + 75, kick(.2), .7)
    for j, m in enumerate((72, 67, 64, 60)): mix.add(a + 85 + j * 12, tone(m, 1.4, "tri", 2), .22)
