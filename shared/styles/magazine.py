# ---------- magazine: a glossy cover for every chapter, with you in front of the title ----------
STYLE, BEAT, INTRO, OUTRO, MOVE, TRANSITION, CUTS_PEOPLE = "magazine", 15, 105, 135, 11, ("flip", "slide", "drop"), True
PAGES, PHOTOS_PER_PAGE, PHOTO_TEXT = (3, 7), (1, 1), {}
TOP = {"line": (22, False), "sub": (32, False)}
FIELDS = {"when": (16, True), "issue": (20, True), "line": (22, True), "sub": (32, False)}
END = {"issue": (20, False), "when": (24, False), "line": (22, False), "sub": (32, False)}
LOOKS = [("#f4fbff", "#8cc6e8", "#0d2b45", "#e4392f"), ("#3b2619", "#1c100a", "#fff6e6", "#ffd23f"), ("#e6ff9a", "#7fd12b", "#13260a", "#1c33c9"), ("#ffd9a0", "#d98a3d", "#2c1508", "#fff6e6"),
         ("#dff5c8", "#4f9e64", "#0c2a17", "#ffffff"), ("#ffe3f1", "#ff7ab8", "#3a0522", "#2b1bd6"), ("#ffffff", "#c9ccd4", "#15161a", "#c81d25"), ("#ffe45c", "#ff9d1c", "#2a1500", "#d61f4b")]


def extra_checks(plan, say, bad):
    pass


def finish(out, n):
    return out


def barcode():
    if "bars" not in SPRITES:
        im = Image.new("RGB", (170, 92), "#ffffff"); d = ImageDraw.Draw(im)
        for i in range(30): d.rectangle((10 + i * 5, 8, 10 + i * 5 + (i * 7) % 4, 84), fill="#111111")
        SPRITES["bars"] = im
    return SPRITES["bars"]


def cover(plan, spec, look, when, issue, line, sub, t, late=18):
    top, bottom, ink, hot = look; spec = spec_of(spec)
    pic = person(spec, 1500, 1000) if spec.get("cut") != "card" else None
    stands = pic is not None and made(spec, 1500, 1000) != "NO PERSON FOUND, so it is a photo card"
    if stands:
        out = gradient(top, bottom)
    else:  # nobody to cut out: the photo fills the cover
        out = ImageOps.fit(flat(spec).convert("RGB"), (W, H), Image.LANCZOS); ink, veil = "#fff6e6", gradient("#160c04", "#160c04")
        a = np.interp(np.arange(H), [0, 180, 660, 1100, H], [190, 160, 0, 0, 200])[:, None].repeat(W, 1); out.paste(veil, (0, 0), Image.fromarray(a.astype("uint8")))
    put(out, words(plan["name"], "serif", 250, ink, 980), 540, 330)
    d = ImageDraw.Draw(out); d.text((60, 140), when, font=font("bold", 34), fill=ink); y_ = str(plan["year"]); d.text((1020 - font("bold", 34).getlength(y_), 140), y_, font=font("bold", 34), fill=ink)
    if stands:
        k = back(ramp(t, 1, 14)); s = (.86 + .14 * k) * (1 + t * .0005)
        put(out, pic, 570, H - pic.height * s / 2 + (1 - k) * 260 + 8, s, 0, 1, 26)
    dark_text = hot in ("#fff6e6", "#ffd23f", "#ffffff")
    if t >= 8:
        lab = tag(issue, "bold", 52, "#1b1108" if dark_text else "#ffffff", hot, (24, 18)); w = max(1, int(lab.width * ramp(t, 8, 18))); out.paste(lab.crop((0, 0, w, lab.height)), (56, 1270), lab.crop((0, 0, w, lab.height)))
    for j, (s, fontname, size, fill, bg) in enumerate(((line, "serif", 90, "#ffffff", ink if ink != "#fff6e6" else "#2a1a12"), (sub, "bold", 40, "#15110d", "#ffffff"))):
        if s and t >= late:
            lab = tag(s, fontname, size, fill, bg, (24, 16), 960); out.paste(lab, (56 - int((1 - ease(ramp(t, late + j * 3, late + 9 + j * 3))) * 1100), 1375 + j * 145), lab)
    out.paste(barcode(), (854, 1700))
    k = ramp(t, 26, 62)
    if 0 < k < 1:
        x = int(-600 + k * 1900); m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).polygon([(x, 0), (x + 190, 0), (x - 200, H), (x - 390, H)], fill=70); out.paste((255, 255, 255), (0, 0), m)
    return out


def opening(plan, t, size):
    return cover(plan, plan["cover"], LOOKS[0], "First issue", f"The {plan['year']} Issue", plan.get("line") or "One big year", plan.get("sub"), t + 4)


def page(plan, p, i, t, size):
    return cover(plan, p["photos"][0], LOOKS[(i + 1) % len(LOOKS)], p["when"], p["issue"], p["line"], p.get("sub"), t)


def ending(plan, t, size):
    e = plan["ending"]
    return cover(plan, e.get("photo") or plan["cover"], ("#fff2c2", "#e2b13c", "#231703", "#0f5a3c"), e.get("when") or "Voted for by yourself", e.get("issue") or "Person of the Year",
                 e.get("line") or f"See you in {plan['year'] + 1}", e.get("sub") or "Same face, new covers", t, 50)


def music(mix, plan, show):
    mix.band(0, FRAMES_TOTAL - 16, BEAT, [(57, 60, 64), (53, 57, 60), (60, 64, 67), (55, 59, 62)], [81, 0, 0, 79, 76, 0, 79, 0, 72, 0, 76, 0, 79, 76, 74, 0], "saw", "kkkk", .9, "square")
    for _, i, start, size in show.parts:
        if start: mix.add(start - 6, whoosh(), .2); mix.add(start, noisy(.5, 7), .12)
        mix.add(start + 26, tone(96, .4, "bell", 8), .08)
