# ---------- passport: a made-up travel book with tickets, ink stamps and photos ----------
STYLE, BEAT, INTRO, OUTRO, MOVE, TRANSITION, CUTS_PEOPLE = "passport", 15, 165, 150, 12, ("flip",), False
PAGES, PHOTOS_PER_PAGE, PHOTO_TEXT = (3, 6), (2, 2), {}
TOP = {"airline": (18, False)}
FIELDS = {"from": (12, True), "to": (12, True), "when": (12, True), "seat": (14, True), "stamp": (12, True), "stamp2": (14, False)}
END = {"note": (20, False), "stamp": (12, False)}
INK, RED, GREY = "#26221e", "#c22f3a", "#786e62"
COLOURS = ["#2f6fb0", "#2f7d4f", "#b2366f", "#c4541d", "#5b3fa6", "#8f2430"]


def extra_checks(plan, say, bad):
    facts = plan.get("facts")
    if not (isinstance(facts, list) and 2 <= len(facts) <= 4 and all(isinstance(q, list) and len(q) == 2 for q in facts)): bad.append('facts must be 2 to 4 pairs, such as [["Job", "Going out"], ["Fears", "Sitting still"]]'); plan["facts"] = []
    for a, b in plan["facts"]: say("facts", "name", a, 10); say("facts", "value", b, 16)


def finish(out, n):
    return out


def table():
    if "table" not in SPRITES: SPRITES["table"] = shade(paper("#2c5c66", 3, 5), .7)
    return SPRITES["table"].copy()


def leaf(n):
    key = ("leaf", n)
    if key not in SPRITES:
        im = paper("#ece2c8", 6, 5, 1020, 1500); d = ImageDraw.Draw(im); c = Image.new("RGB", (1, 1), COLOURS[n % 5]).getpixel((0, 0))
        pale = tuple(int(v * .2 + 225 * .8) for v in c)
        for i in range(16):
            pts = [(x, 60 + i * 96 + math.sin(x / 82) * (40 if n % 2 else -40)) for x in range(-20, 1060, 20)]; d.line(pts, fill=pale, width=5)
        for x in range(60): d.line((x, 0, x, 1500), fill=tuple(int(160 + x * 1.3) for _ in range(3))) if x < 8 else None
        a = Image.new("L", im.size, 0); ImageDraw.Draw(a).rounded_rectangle((0, 0, 1019, 1499), 30, fill=255); im = im.convert("RGBA"); im.putalpha(a); SPRITES[key] = im
    return SPRITES[key]


def onto(n):
    out = table(); put(out, leaf(n), 540, 930, 1, 0, 1, 30); return out


def stamp(out, x, y, rot, colour, big, small, t, at, s=1.0):
    if t < at - 4 or not big: return
    k = ramp(t, at - 4, at) ** 2; key = ("stamp", big, small, colour)
    if key not in SPRITES:
        a = words(big, "big", 96, colour, 560); b = words(small, "bold", 36, colour, 560) if small else None
        w = max(a.width, b.width if b else 0) + 70; h = a.height + (b.height + 14 if b else 0) + 52
        im = Image.new("RGBA", (w, h), (255, 255, 255, 120)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, w - 1, h - 1), 22, outline=colour, width=5); d.rounded_rectangle((13, 13, w - 14, h - 14), 14, outline=colour, width=11)
        im.alpha_composite(a, ((w - a.width) // 2, 26))
        if b: im.alpha_composite(b, ((w - b.width) // 2, 40 + a.height))
        worn = np.asarray(im.getchannel("A"), float) * np.clip(.82 + noise(w, h, 5, .16)[:h, :w] if not (w % 2 or h % 2) else 1, 0, 1); im.putalpha(Image.fromarray(worn.astype("uint8"))); SPRITES[key] = im
    put(out, SPRITES[key], x, y, s * (2.3 - 1.3 * k), rot, .25 + .7 * k)


def pic(out, spec, x, y, w, h, rot, t, at):
    k = ease(ramp(t, at, at + 12))
    if k > 0: put(out, framed(spec, w, h, 16, "#ffffff"), x, y - (1 - k) * 1300, 1, rot + (1 - k) * 12, 1, 14)


def ticket(plan, p, c):
    im = Image.new("RGBA", (960, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 959, 399), 22, fill="#fffdf6"); d.rounded_rectangle((0, 0, 959, 80), 22, fill=c); d.rectangle((0, 50, 959, 80), fill=c)
    def cell(label, value, x, y, size, maxw):
        d.text((x, y), label, font=font("mono", 26), fill=GREY); im.alpha_composite(words(value, "mono", size, INK, maxw), (x - 4, y + 34))
    head = words((plan.get("airline") or f"{plan['name']} Air").upper(), "big", 46, "#ffffff", 660); im.alpha_composite(head, (28, 40 - head.height // 2))
    cell("From", p["from"], 30, 104, 48, 400); cell("To", p["to"], 30, 224, 100, 440); cell("Date", p["when"], 490, 104, 40, 210); cell("Seat", p["seat"], 744, 104, 34, 200)
    for y in range(90, 400, 26): d.rectangle((716, y, 722, y + 13), fill="#b9ad9a")
    x = 744
    for i in range(26):
        w = 2 + (i * 5) % 4
        if x + w < 940: d.rectangle((x, 220, x + w, 370), fill=INK)
        x += w + 4
    return im


def opening(plan, t, size):
    if t < 60:
        out = table(); book = Image.new("RGBA", (1020, 1500), (0, 0, 0, 0)); d = ImageDraw.Draw(book); gold_ = "#f0cf86"
        d.rounded_rectangle((0, 0, 1019, 1499), 40, fill="#7b1d29"); d.rounded_rectangle((34, 34, 985, 1465), 24, outline=gold_, width=5)
        put(book, words(plan["name"].upper(), "big", 150, gold_, 860), 510, 290); put(book, words("TRAVEL BOOK", "big", 110, gold_, 860), 510, 1110); put(book, words(plan["year"], "big", 110, gold_, 860), 510, 1280)
        d.line([(300, 800), (430, 580), (500, 700), (560, 620), (720, 800), (300, 800)], fill=gold_, width=9, joint="curve"); d.ellipse((590, 490, 660, 560), outline=gold_, width=9)
        put(out, book, 540, 930, 1 + t * .0004, 0, 1, 30); return out
    u = t - 60; out = onto(2)
    put(out, words("THE TRAVELLER", "big", 70, "#8f2430"), 340, 320)
    pic(out, plan["cover"], 330, 700, 400, 520, -3, u, 4)
    for j, (a, b) in enumerate(plan["facts"]):
        if u >= 10 + j * 9:
            d = ImageDraw.Draw(out); y = 470 + j * 142; d.text((560, y), str(a), font=font("mono", 34), fill=GREY); put(out, words(b, "mono", 56, INK, 420), 560 + words(b, "mono", 56, INK, 420).width / 2, y + 80)
    stamp(out, 380, 1270, -9, "#2f7d4f", "CAN TRAVEL", "", u, 56); stamp(out, 710, 1500, 7, RED, "APPROVED", "", u, 76)
    return out


def page(plan, p, i, t, size):
    out = onto(i); a, b = p["photos"]; c = COLOURS[i % 5]
    pic(out, b, 765, 540, 420, 500, 5, t, 4); pic(out, a, 320, 620, 470, 620, -4, t, 9)
    k = ease(ramp(t, 16, 28)); tear = ramp(t, size * .45, size * .45 + 16) ** 2
    key = ("ticket", i)
    if key not in SPRITES: SPRITES[key] = ticket(plan, p, c)
    im = SPRITES[key]
    if k > 0:
        x = 540 + (1 - k) * 1150
        if tear <= 0: put(out, im, x, 1180, 1, -1.5, 1, 14)
        else:
            put(out, im.crop((0, 0, 719, 400)), x - 120, 1183, 1, -1.5, 1, 14); put(out, im.crop((719, 0, 960, 400)), x + 360 + tear * 260, 1177 + tear * 800, 1, -1.5 - tear * 38, 1, 14)
    stamp(out, 750, 930, 8 if i % 2 else -7, c, p["stamp"].upper(), str(plan["year"]), t, int(size * .3), .95)
    stamp(out, 330, 1600, -5 if i % 2 else 4, RED, (p.get("stamp2") or "").upper(), "", t, int(size * .65), .85)
    return out


def ending(plan, t, size):
    out = onto(3); every = [p["photos"][0] for p in plan["pages"]][:5] + [plan["cover"]]
    for j, e in enumerate(every): pic(out, e, 300 + (j % 2) * 480, 400 + j // 2 * 370, 370, 330, [-5, 4, 3, -4, -3, 5][j % 6], t, 6 + j * 6)
    if t >= 56: put(out, words(plan["ending"].get("note") or f"See you in {plan['year'] + 1}", "italic", 100, INK, 920), 540, 1390, 1, 0, ramp(t, 56, 66))
    stamp(out, 540, 1570, -5, RED, (plan["ending"].get("stamp") or "GO AGAIN").upper(), "", t, 96, 1.0)
    return out


def music(mix, plan, show):
    mix.band(0, FRAMES_TOTAL - 16, BEAT, [(62, 65, 69), (58, 62, 65), (65, 69, 72), (60, 64, 67)], [74, 0, 77, 81, 0, 77, 74, 0, 70, 0, 74, 77, 79, 76, 72, 0], "bell", "k s ", .75, "tri")
    for kind, i, start, size in show.parts:
        if start: mix.add(start - 5, whoosh(), .18)
        if kind == "page":
            mix.add(start + 16, noisy(.2, 14, 2), .12)
            for at in (int(size * .3), int(size * .65)): mix.add(start + at, kick(.25), .65); mix.add(start + at, noisy(.07, 60, 3), .2)
            mix.add(start + int(size * .45), noisy(.25, 10, 1), .22)
    for at in (116, 136): mix.add(at, kick(.25), .65)
    mix.add(FRAMES_TOTAL - OUTRO + 96, kick(.4), .9)
