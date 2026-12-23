# ---------- travel map: the camera follows a dotted trail from stop to stop on a drawn map ----------
STYLE, BEAT, INTRO, OUTRO, MOVE, TRANSITION, CUTS_PEOPLE = "travel-map", 15, 90, 135, 0, ("none",), True
PAGES, PHOTOS_PER_PAGE, PHOTO_TEXT = (3, 8), (1, 2), {}
TOP, FIELDS, END = {"title": (26, False), "subtitle": (30, False)}, {"name": (16, True), "when": (14, True), "note": (30, False)}, {"text": (22, False), "note": (20, False)}
INK, RED, CREAM, SEA = "#3b2a1e", "#c8352b", "#fff8e2", "#8cc3d6"
MW, MH = 2600, 4200
SPOTS = [(720, 3150), (1850, 3380), (1900, 2560), (850, 2400), (700, 1620), (1800, 1700), (1800, 880), (800, 800)]
HOME_SPOT = (600, 3900)


def extra_checks(plan, say, bad):
    pass


def finish(out, n):
    d = ImageDraw.Draw(out, "RGBA")
    d.rectangle((539, 0, 541, H), fill=(80, 50, 20, 30))
    for y in (640, 1280): d.rectangle((0, y, W, y + 3), fill=(80, 50, 20, 30))
    return out


def trail(i, u):
    p = HOME_SPOT if i == 0 else SPOTS[i - 1]; q = SPOTS[i]; dx, dy = q[0] - p[0], q[1] - p[1]; l = math.hypot(dx, dy) or 1; b = 230 if i % 2 else -230
    cx, cy = (p[0] + q[0]) / 2 - dy / l * b, (p[1] + q[1]) / 2 + dx / l * b; v = 1 - u
    return v * v * p[0] + 2 * u * v * cx + u * u * q[0], v * v * p[1] + 2 * u * v * cy + u * u * q[1]


def land():
    if "land" not in SPRITES:
        im = Image.new("RGB", (MW, MH), SEA); d = ImageDraw.Draw(im); r = random.Random(4)
        edge = [(200, 300), (900, 130), (1600, 220), (2420, 380), (2520, 1100), (2350, 1900), (2480, 2750), (2250, 3150), (2300, 3750), (1800, 3900), (1250, 3600), (800, 4080), (220, 3900), (160, 3000), (260, 2200), (110, 1300)]
        d.polygon(edge, fill="#eedfb0"); d.line(edge + edge[:1], fill=CREAM, width=60, joint="curve"); d.line(edge + edge[:1], fill=INK, width=9, joint="curve")
        for x, y, rx, ry, c in ((1100, 2480, 620, 300, "#c7d99a"), (1700, 1720, 520, 260, "#e8c98a"), (700, 3120, 390, 330, "#f7f7f2"), (1900, 880, 420, 330, "#f7f7f2")): d.ellipse((x - rx, y - ry, x + rx, y + ry), fill=c)
        river = [(2400, 2050), (1900, 1980), (1400, 2120), (900, 2000), (450, 2100), (215, 2080)]
        d.line(river, fill="#7fb9cf", width=50, joint="curve"); d.line(river, fill="#a9d5e4", width=28, joint="curve")
        for x, y in [(330, 2850), (900, 2850), (440, 2650), (880, 3420), (330, 1480), (900, 1350), (1100, 1600), (2250, 800), (1500, 640), (2280, 1140), (1450, 1000), (1250, 3050), (2200, 2900)]:
            s = r.uniform(.9, 1.6); d.polygon([(x - 110 * s, y), (x, y - 190 * s), (x + 110 * s, y)], fill=r.choice(["#8f9aa8", "#a58f7c"]), outline=INK, width=5)
            d.polygon([(x - 42 * s, y - 118 * s), (x, y - 190 * s), (x + 42 * s, y - 118 * s), (x + 4 * s, y - 104 * s), (x - 16 * s, y - 134 * s)], fill="#ffffff", outline=INK)
        for _ in range(75):
            x, y = r.randint(330, 2250), r.randint(500, 3650); d.line((x, y, x, y - 26), fill=INK, width=5); d.polygon([(x - 34, y - 20), (x, y - 100), (x + 34, y - 20)], fill="#5c9a62", outline=INK, width=4)
        x, y = HOME_SPOT; d.rectangle((x - 70, y - 70, x + 70, y + 30), fill="#f2b35e", outline=INK, width=7); d.polygon([(x - 95, y - 66), (x, y - 150), (x + 95, y - 66)], fill=RED, outline=INK, width=7); d.rectangle((x - 20, y - 30, x + 20, y + 30), fill=INK)
        for x, y in ((1200, 4060), (1900, 4100), (2420, 3450), (40, 2300), (2460, 1500)):
            for k in range(3): d.arc((x + k * 55, y - 20, x + 55 + k * 55, y + 20), 200, 340, fill="#ffffff", width=8)
        SPRITES["land"] = im
    return SPRITES["land"]


def view(out_of, cam, zoom):
    """The part of the map the camera sees, and a function that turns map places into screen places."""
    cx, cy = cam; w, h = W / zoom, H / zoom; l, t = cx - w / 2, cy - h / 2
    im = out_of.crop((int(l), int(t), int(l + w), int(t + h)))
    if int(l) < 0 or int(t) < 0 or l + w > MW or t + h > MH:
        bg = Image.new("RGB", im.size, SEA); bg.paste(out_of, (-int(l), -int(t))); im = bg
    return im.resize((W, H), Image.BILINEAR), lambda x, y: ((x - l) * zoom, (y - t) * zoom)


def dots(d, at, zoom, upto_i, u):
    for s in range(upto_i + 1):
        for k in range(22):
            v = (k + .5) / 22
            if s < upto_i or v <= u:
                x, y = at(*trail(s, v)); r = 13 * zoom + 2; d.ellipse((x - r, y - r, x + r, y + r), fill=RED, outline=CREAM, width=max(2, int(5 * zoom)))


def walker(out, plan, x, y, t, moving):
    me = person(plan["cover"], 330, 300, 8); hop = abs(math.sin(t / 3)) * 30 if moving else 0
    put(out, me, x, y - me.height / 2 - hop, 1, math.sin(t / 1.6) * 6 if moving else 0, 1, 12)


def sign(out, y, big, small, k=1.0):
    if k <= 0: return
    im = Image.new("RGBA", (960, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(im); d.rounded_rectangle((0, 0, 959, 339), 26, fill=CREAM, outline=INK, width=10)
    block(im, big, "serif", 86, 480, 46, 880, RED, 2, 1.1)
    put(im, words(small, "italic", 52, INK, 880), 480, 280)
    put(out, im, 540, y, k, 0, 1, 18)


def opening(plan, t, size):
    out, at = view(land(), (MW / 2, MH / 2), .46)
    u = ease(ramp(t, size - 30, size))
    if u > 0:
        cam = (MW / 2 + (HOME_SPOT[0] - MW / 2) * u, MH / 2 + (HOME_SPOT[1] - 330 - MH / 2) * u); out, at = view(land(), cam, .46 + .54 * u)
    x, y = at(*HOME_SPOT); walker(out, plan, x, y, t, False)
    sign(out, 600, plan.get("title") or f"{plan['name']}'s map of {plan['year']}", plan.get("subtitle") or "Not to scale. At all.", 1 - ramp(t, size - 34, size - 22))
    return out


def card(out, spec, x, y, w, h, rot, t, at):
    if t < at: return
    k = back(ramp(t, at, at + 11)); put(out, framed(spec, w, h, 16, "#ffffff"), x, y, k, rot + (1 - k) * 25, 1, 16)


def stop_cards(out, p, x, y, t, i):
    ph = p["photos"]
    if len(ph) > 1:
        card(out, ph[1], x + 215, y - 790, 390, 440, 6, t, 40); card(out, ph[0], x - 200, y - 700, 440, 500, -4, t, 30)
    else: card(out, ph[0], x, y - 720, 600, 620, -3 if i % 2 else 3, t, 30)
    if t >= 32:
        k = back(ramp(t, 32, 40))
        put(out, tag(p["name"], "serif", 76, CREAM, RED, (36, 22), 900, 14, 7, INK), x, y + 100, k, 0, 1, 12)
        put(out, tag(p["when"] + (": " + p["note"] if p.get("note") else ""), "italic", 46, INK, CREAM, (26, 16), 960, 12, 6, INK), x, y + 215, k, 0, 1, 10)


def page(plan, p, i, t, size):
    u = ease(ramp(t, 0, 28)); me = trail(i, u)
    zoom = 1.0 - math.sin(math.pi * u) * .26 + max(0, t - 28) * .0005
    out, at = view(land(), (me[0], me[1] - 330), zoom); d = ImageDraw.Draw(out); dots(d, at, zoom, i, u)
    x, y = at(*me); walker(out, plan, x, y, t, u < 1)
    stop_cards(out, p, *at(*SPOTS[i]), t, i)
    return out


def ending(plan, t, size):
    n = len(plan["pages"]); u = ease(ramp(t, 0, 48)); last = SPOTS[n - 1]
    cam = (last[0] + (MW / 2 - last[0]) * u, last[1] - 330 + (MH / 2 - last[1] + 330) * u); zoom = 1 - .54 * u
    out, at = view(land(), cam, zoom); d = ImageDraw.Draw(out); dots(d, at, zoom, n - 1, 1)
    for j in range(n):
        x, y = at(*SPOTS[j]); put(out, framed(plan["pages"][j]["photos"][0], 170, 190, 9, "#ffffff"), x, y - 120 * u, u, (rand(j) - .5) * 16, 1, 8)
    x, y = at(*last); walker(out, plan, x, y, t, False)
    sign(out, 1650, plan["ending"].get("text") or f"{n} stops, 1 legend", plan["ending"].get("note") or f"See you in {plan['year'] + 1}", back(ramp(t, 58, 72)))
    return out


def music(mix, plan, show):
    mix.band(0, FRAMES_TOTAL - 16, BEAT, [(55, 59, 62), (60, 64, 67), (57, 60, 64), (62, 66, 69)], [79, 0, 83, 86, 0, 83, 79, 0, 81, 0, 84, 81, 79, 78, 0, 0], "bell", "k.s.", .8)
    for kind, i, start, size in show.parts:
        if kind == "page":
            for k in range(7): mix.add(start + k * 4, noisy(.04, 100, 2), .14, -.3 + k * .1)
            mix.add(start + 30, tone(72 + i * 2, .7, "bell", 4), .2)
