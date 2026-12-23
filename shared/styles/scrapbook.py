# ---------- film scrapbook: instant photos drop on the page, develop, get taped down and written on ----------
STYLE, BEAT, INTRO, OUTRO, MOVE, TRANSITION, CUTS_PEOPLE = "scrapbook", 18, 90, 144, 12, ("flip",), False
PAGES, PHOTOS_PER_PAGE, PHOTO_TEXT = (3, 8), (1, 3), {"note": 22}
TOP, FIELDS, END = {"title": (24, False)}, {"title": (18, True), "stamp": (16, False)}, {"text": (16, False), "note": (20, False)}
INK, RED, CREAM = "#2a2430", "#c8372d", "#fbf6ea"
PAPERS = ["#b9936a", "#2b2730", "#ece2c8", "#5f87a0", "#6f8f66", "#ece2c8", "#b9936a"]


def extra_checks(plan, say, bad):
    pass


def finish(out, n):
    return shade(out, .22)


def write(out, s, size, x, y, fill, t, at, maxw=940, rot=-3):
    """Words that appear from left to right, like handwriting."""
    if t < at: return
    im = words(s, "italic", size, fill, maxw); k = ramp(t, at, at + 4 + len(str(s)) * 1.1)
    if k < 1: m = im.copy(); ImageDraw.Draw(m).rectangle((int(m.width * k), 0, m.width, m.height), fill=(0, 0, 0, 0)); im = m
    put(out, im, x, y, 1, rot)


def snap(out, spec, x, y, w, h, rot, t, at, tape="#e9d9a0"):
    if t < at: return
    spec = spec_of(spec); k = ease(ramp(t, at, at + 9)); lift = 1 - k; dev = ramp(t, at + 4, at + 26); note = spec.get("note")
    im = framed(spec, w, h, 24, "#fdfbf5", 100 if note else 24).copy()
    if dev < 1:  # still developing
        pic = im.crop((24, 24, 24 + w, 24 + h)).convert("RGB"); pic = ImageEnhance.Color(pic).enhance(.2 + .8 * dev)
        im.paste(Image.blend(Image.new("RGB", pic.size, "#d9cfb8"), pic, .1 + .9 * dev), (24, 24))
    if note and t >= at + 12:
        n = words(note, "italic", 50, INK, w); shown = ramp(t, at + 12, at + 12 + len(note) * 1.1)
        cut = n.crop((0, 0, max(1, int(n.width * shown)), n.height)); im.alpha_composite(cut, ((im.width - n.width) // 2, h + 24 + (100 - n.height) // 2))
    put(out, im, x, y - lift * 260, 1 + lift * .7, rot + lift * (16 if rot > 0 else -16), min(1, (t - at + 1) / 3), int(14 + lift * 80))
    if t >= at + 9:
        tp = Image.new("RGBA", (170, 48), tape); tp.putalpha(210); put(out, tp, x, y - (h + 24) / 2 - (38 if note else 0), ramp(t, at + 9, at + 13), (rand(spec["photo"]) - .5) * 14)


def stamp(out, s, x, y, t, at, colour=RED, rot=-8):
    if t < at: return
    k = ramp(t, at, at + 5); put(out, tag(s.upper(), "mono", 46, colour, "#fbf6eae0", (24, 16), 640, 10, 6, colour), x, y, 2 - k, rot, k * .92)


def opening(plan, t, size):
    out = paper(PAPERS[0], 1)
    card = Image.new("RGBA", (840, 400), CREAM); put(out, card, 540, 450, 1, 2, 1, 14)
    put(out, words(plan["year"], "italic", 260, RED, 760), 540, 405, 1, 3)
    write(out, plan.get("title") or f"{plan['name']}'s scrapbook", 82, 540, 585, INK, t, -10, 780, 2)
    snap(out, plan["cover"], 540, 1180, 640, 700, -3, t + 6, 4)
    return out


def page(plan, p, i, t, size):
    bg = PAPERS[(i + 1) % len(PAPERS)]; out = paper(bg, 2 + i); dark = bg in ("#2b2730", "#5f87a0", "#6f8f66", "#b9936a")
    write(out, p["title"], 130, 540, 280, CREAM if dark else (RED if i % 2 else INK), t, 4)
    ph, n = p["photos"], len(p["photos"])
    boxes = {1: [(540, 960, 760, 860, -3)], 2: [(400, 690, 540, 500, -5), (690, 1360, 560, 500, 4)],
             3: [(330, 650, 440, 460, -5), (760, 770, 420, 430, 5), (470, 1370, 600, 480, -2)]}[n]
    for j, (e, (x, y, w, h, rot)) in enumerate(zip(ph, boxes)): snap(out, e, x, y, w, h, rot, t, 8 + j * BEAT, ("#e9d9a0", "#d98f6a", "#9fc3c9")[j])
    if p.get("stamp"): stamp(out, p["stamp"], 760 if i % 2 else 320, 1775, t, 8 + n * BEAT + 8, "#2f5d8a" if i % 2 else RED, -8 if i % 2 else 6)
    return out


def ending(plan, t, size):
    out = paper(PAPERS[0], 9); every = [e for p in plan["pages"] for e in p["photos"]][:14]
    for j, e in enumerate(every):
        snap(out, {k: v for k, v in spec_of(e).items() if k != "note"}, (230, 560, 870)[j % 3] + (rand(j, 1) - .5) * 110, 260 + j * 105, 330, 330, (rand(j, 2) - .5) * 34, t, int(j * 2.4))
    if t >= 40:
        put(out, Image.new("RGBA", (900, 500), CREAM), 540, 940, back(ramp(t, 40, 50)), -3, 1, 18)
        write(out, plan["ending"].get("text") or "What a year.", 150, 540, 850, RED, t, 48, 820)
        write(out, plan["ending"].get("note") or f"See you in {plan['year'] + 1}", 96, 540, 1040, INK, t, 70, 820)
    return out


def music(mix, plan, show):
    mix.band(0, FRAMES_TOTAL - 20, BEAT, [(60, 64, 67), (57, 60, 64), (53, 57, 60), (55, 59, 62)], [76, 0, 79, 76, 72, 0, 74, 0, 72, 76, 77, 0, 74, 72, 71, 0], "tri", "k.s.")
    for _, i, start, size in show.parts:
        if i is not None:
            for j in range(len(plan["pages"][i]["photos"])): mix.add(start + 8 + j * BEAT, noisy(.09, 40, 3), .22); mix.add(start + 8 + j * BEAT, kick(.2), .2)
        if start: mix.add(start - 4, whoosh(), .16)
