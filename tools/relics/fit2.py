"""Claude's fit, v2: each part placed and sized on a Pokémon from the marked geometry of its sprite (tools/relics/geometry.json),
the measures taken off its pixels, and how the part is worn (tools/relics/wear.py). tools/relics/fitroom.html carries the
same arithmetic in JavaScript (claudeFit2); keep the two together.

A fit is, per view: the wearer point the part hangs on (`at`), the part's own point that goes there (`hook`, in its
32x32 cell), the size in percent, the spin in degrees, whether it is flipped to face the wearer's way, whether it is
drawn behind the wearer, or hidden; and a sentence saying why.
"""
import math

FRONT_FACES = ("left", "front")     # a front sprite looks left or at you unless marked otherwise
BACK_FACES = ("away", "right")      # a back sprite looks away or right


def measures(rows, g):
    """The numbers the fit needs for one view, from the marks `g` and the sprite's pixel rows (64 lists of 64 indices)."""
    def drawn(x, y):
        return 0 <= x < 64 and 0 <= y < 64 and rows[y][x] != 0

    def run(pt):
        """Width of the drawn run through the point (the nearest drawn pixel within 3 px when it sits on none)."""
        if not pt:
            return None
        x, y = int(pt[0]), int(pt[1])
        if not drawn(x, y):
            best = None
            for dy in range(-3, 4):
                for dx in range(-3, 4):
                    if drawn(x + dx, y + dy) and (best is None or dx * dx + dy * dy < best[0]):
                        best = (dx * dx + dy * dy, x + dx, y + dy)
            if not best:
                return None
            x, y = best[1], best[2]
        x0 = x1 = x
        while x0 > 0 and drawn(x0 - 1, y):
            x0 -= 1
        while x1 < 63 and drawn(x1 + 1, y):
            x1 += 1
        return x1 - x0 + 1
    xs = [x for x in range(64) if any(r[x] for r in rows)]
    ys = [y for y, r in enumerate(rows) if any(r)]
    if not xs or not g or not g.get("head"):
        return None
    x0, y0, x1, y1 = [int(v) for v in g["head"]]
    # the cranium's width off the pixels: the widest drawn run through the box's middle column within the box's rows and
    # columns (the box is read by eye; the run is exact, and ears outside the box do not count)
    cx = (x0 + x1) // 2
    runs = []
    for y in range(y0, y1 + 1):
        if not drawn(cx, y):
            continue
        a = b = cx
        while a > x0 and drawn(a - 1, y):
            a -= 1
        while b < x1 and drawn(b + 1, y):
            b += 1
        runs.append(b - a + 1)
    head_w = max(runs) if runs else x1 - x0 + 1
    m = dict(headW=max(4, head_w), headH=max(3, y1 - y0 + 1), crown=[(x0 + x1) // 2, y0], face=[(x0 + x1) // 2, (y0 + y1) // 2],
             brow=[(x0 + x1) // 2, (y0 + 2 * y1) // 3], jaw=[(x0 + x1) // 2, y1 + max(2, (y1 - y0) * 3 // 10)],
             bodyW=max(r for r in (sum(1 for v in row if v) for row in rows)), bodyH=ys[-1] - ys[0] + 1,
             box=[xs[0], ys[0], xs[-1], ys[-1]], hib=bool(g.get("headIsBody")), tilt=int(g.get("tilt") or 0),
             faces=g.get("face") or "left", grip=g.get("grip") or "none", features=g.get("features") or [])
    for k in ("eyes", "mouth", "chest", "back", "waist", "tail"):
        m[k] = [int(v) for v in g[k]] if g.get(k) else None
    hands = [[int(v) for v in h] for h in (g.get("hands") or [])]
    m["hands"] = hands
    m["hand"], m["hand2"] = (hands[0] if hands else None), (hands[1] if len(hands) > 1 else None)
    m["handD"] = math.hypot(hands[0][0] - hands[1][0], hands[0][1] - hands[1][1]) if len(hands) > 1 else None
    if not m["eyes"]:
        m["eyes"] = [(x0 + x1) // 2, y1]  # an eyeless face: where eyes would be
    if not m["chest"]:
        m["chest"] = [(xs[0] + xs[-1]) // 2, (ys[0] + ys[-1]) // 2]
    if not m["back"]:
        m["back"] = [m["chest"][0], max(ys[0], m["chest"][1] - m["bodyH"] // 5)]
    # a torso width is the drawn run through the point, never less than a share of the body's widest row (a point can
    # land on a narrow row, between the legs of a quadruped)
    m["chestW"] = max(run(m["chest"]) or 0, m["bodyW"] * 55 // 100)
    m["backW"] = max(run(m["back"]) or 0, m["bodyW"] * 55 // 100)
    m["waistW"] = max(run(m["waist"]) or 0, m["bodyW"] * 45 // 100) if m["waist"] else m["chestW"]
    m["belly"] = [(m["chest"][0] + (m["waist"] or m["chest"])[0]) // 2, (m["chest"][1] + (m["waist"] or [0, min(63, m["chest"][1] + m["bodyH"] // 4)])[1]) // 2]
    m["neck"] = [m["chest"][0], max(0, m["chest"][1] - max(3, m["bodyH"] // 6))]
    m["lowback"] = [m["back"][0], min(63, m["back"][1] + m["bodyH"] // 3)]
    away = -1 if m["faces"] == "right" else 1   # the side the wearer faces away from: +x when it looks left
    m["ear"] = [m["crown"][0] + away * (m["headW"] * 3 // 10), y0 + m["headH"] // 5]
    m["side"] = [m["face"][0] - away * (m["headW"] * 9 // 10), m["face"][1]]  # the side it faces, for a floating tool
    if m["faces"] in ("front", "away"):
        m["side"] = [m["face"][0] + m["headW"] * 9 // 10, m["face"][1]]
    return m


def cell_box(hexs):
    """The drawn box of a 32x32 cell given as 1,024 hex digits."""
    xs = [i % 32 for i, c in enumerate(hexs) if c != "0"]
    ys = [i // 32 for i, c in enumerate(hexs) if c != "0"]
    return [min(xs), min(ys), max(xs), max(ys)] if xs else [0, 0, 31, 31]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def norm(a):
    a = ((a % 360) + 360) % 360
    return a - 360 if a > 180 else a


def js_round(x):
    return math.floor(x + 0.5)


def fit(spec, M, F, v, cells, profile=None, plan_head=None):
    """One view's fit. spec: the part's WEAR entry; M: this view's measures; F: the front view's (grip and tool mode live
    there); v: 'f' or 'b'; cells: {'f': hex, 'b': hex, 'bm': bool} the part's cells; profile: the Pokémon's profile
    (tool, grip, head overrides); plan_head: 'head' | 'merged' | 'none' as the page's plan says."""
    if not M or not F:
        return None
    if spec.get("front") and v == "b":
        return dict(hide=True, why="Nothing of it shows from behind.")
    pf = profile or {}
    head_kind = plan_head or ("merged" if M["hib"] else "head")
    r = dict(spec)
    why = []
    hat = spec.get("hat")
    M = dict(M)
    if head_kind != "head" and (spec.get("wear_as") == "HEAD" or spec["at"] in ("crown", "brow", "eyes", "face", "jaw", "ear", "mouth")):
        # a head that is the body: the part is sized to the top of it, never to the whole body
        M["headW"] = min(M["headW"], max(4, M["bodyW"] * 65 // 100))
        if hat:
            r.update(hat)
            why.append("its head is its body, so this sits on top like a hat")
    if v == "b" and spec.get("back"):
        r.update(spec["back"])
    grip = pf.get("grip") or F["grip"]
    mode = pf.get("tool") or grip
    modes = spec.get("modes")
    if modes:
        mm = modes.get(mode) or modes.get(grip) or modes.get("none")
        if mm == "hands":
            mm = dict(at="hands", grip=spec["grip"])
        r.update(mm)
        why.append(dict(hand="held in its hand", paw="clutched to its chest", claw="held in its claws", pincer="gripped in a pincer",
                        tentacle="held in a tentacle", vine="held in a vine", mouth="carried in its mouth", none="leaning on it, nothing to hold it with",
                        psychic="floating beside it").get(mode, ""))
    at_name = r["at"]
    size_f = r.get("size", 1.0)
    box = cell_box(cells[v])
    bw, bh = box[2] - box[0] + 1, box[3] - box[1] + 1
    measure, f = r["fit"]
    # the part's drawn width becomes f × the wearer's measure
    if at_name == "hands":
        by_head = 100 * f * M[measure] / max(4, bw / 2)  # each half sized to the wearer (its height: hands grow with the body)
        if M["handD"] and M["handD"] >= 6:
            at = [(M["hand"][0] + M["hand2"][0]) // 2, (M["hand"][1] + M["hand2"][1]) // 2]
            size = clamp(100 * M["handD"] / max(4, bw / 2), by_head * 0.8, by_head * 1.4)  # between the hands, never giant
            why.append("one on each hand")
        elif M["hand"]:
            at, size = list(M["hand"]), 100 * f * M["headW"] / max(4, bw / 2)
            why.append("on the hand that shows, the pair as one")
        else:
            at, size = list(M["chest"]), 100 * f * M["headW"] / max(4, bw / 2)
            why.append("no hand in view, so carried at the chest")
    else:
        at = M.get(at_name)
        if at is None and spec.get("fallback"):
            at = M.get(spec["fallback"])
            why.append(f"no {at_name} on it, so it goes at the {spec['fallback'].replace('lowback', 'small of the back')}")
        if at is None:
            at = M["chest"]
        at = list(at)
        size = 100 * f * M[measure] / max(4, max(bw, bh) if measure == "bodyH" else bw)  # a long part (a tail, a chain) by its length
    size = clamp(js_round(size * size_f / 5) * 5, 40, 175 if measure in ("chestW", "backW", "waistW") else 250)  # a torso run can span a tail or a shell
    faces = M["faces"]
    default = FRONT_FACES if v == "f" else BACK_FACES
    flip = bool(r.get("dir")) and faces not in default and faces != "up"
    u = 1 - r["grip"][0] if (v == "b" and cells.get("bm") and r.get("dir")) else r["grip"][0]
    hook = [js_round(box[0] + u * (bw - 1)), js_round(box[1] + r["grip"][1] * (bh - 1))]
    turn = (M["tilt"] if r.get("tilt") else 0) + (r.get("spin", 0) * (-1 if flip else 1))
    yaw = r.get("yaw_profile", 0) if faces in ("left", "right") else 0
    behind = bool(r.get("behind")) and v == "f"
    if v == "b" and spec.get("back") and not r.get("behind"):
        behind = False
    what = spec["what"].split(":")[0]
    m_word = dict(headW="head width", chestW="chest width", backW="back width", waistW="waist", bodyH="height", bodyW="width")[measure]
    why.insert(0, f"{what}; sized to {M['name'] if 'name' in M else 'its'} {m_word} ({int(M[measure])} px → {size}%)")
    return dict(at=at, hook=hook, size=size, turn=norm(turn), yaw=yaw, flip=flip, behind=behind, why="; ".join(w for w in why if w) + ".")
