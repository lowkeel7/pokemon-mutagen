#!/usr/bin/env python3
"""The fitting room's placement, in Python: the same arithmetic as tools/relics/fitroom.html, so a fit can be
drawn here for review and, later, written out for the ROM.

    tools/relics/fitsim.py sheet OUT.png --edits DIR --mon sableye [--mon poliwhirl] [--parts a b ...]

DIR holds the page's records as the Artifact tool saves them (DIR/mons/<id>.json, DIR/parts/<id>.json).
Needs build/fitroom/fitdata.json (tools/relics/fitroom.py writes it).
"""
import argparse
import base64
import io
import json
import math
import os

from PIL import Image, ImageDraw

import fit2
import wear

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(ROOT, "build/fitroom/fitdata.json")
GEOMETRY = os.path.join(HERE, "geometry.json")
PROFILES = os.path.join(HERE, "profiles.json")
SLOTS = ["HEAD", "FACE", "BODY", "BACK"]
SHAPE_HEAD = {1: "merged", 2: "head", 3: "merged", 4: "merged", 5: "merged", 6: "head", 7: "merged", 8: "head",
              9: "head", 10: "merged", 11: "head", 12: "head", 13: "head", 14: "head"}
OWNER_SAYS = {"gengar": {"head": "merged"}}
TF_DEF = {"turn": 0, "size": 100, "yaw": 0, "skew": 0, "flip": False}
TF_LIM = {"turn": (-180, 180), "size": (25, 300), "yaw": (-85, 85), "skew": (-60, 60)}


def load(edits_dir=None):
    data = json.load(open(DATA))
    edits = {"mons": {}, "parts": {}}
    if edits_dir:
        for coll in edits:
            d = os.path.join(edits_dir, coll)
            if os.path.isdir(d):
                for f in os.listdir(d):
                    if f.endswith(".json"):
                        edits[coll][f[:-5].replace("~", "/")] = json.load(open(os.path.join(d, f)))
    return data, edits


def norm(a):
    a = ((a % 360) + 360) % 360
    return a - 360 if a > 180 else a


class Fit:
    """Placement as the page does it: spot - hook + pair nudge, then a shape (spin, size, turn, skew) about the hook."""

    def __init__(self, data, edits, geometry=None, profiles=None):
        self.mons = {m["k"]: m for m in data["mons"]}
        self.parts = {p["k"]: p for p in data["parts"]}
        self.edits = edits
        self.geometry = geometry if geometry is not None else (json.load(open(GEOMETRY)) if os.path.exists(GEOMETRY) else {})
        self.profiles = profiles if profiles is not None else (json.load(open(PROFILES)) if os.path.exists(PROFILES) else {})
        self._measures = {}

    def measures(self, m, v):
        """fit2's measures for one view of a Pokémon, from its marked geometry and its sprite's pixels (None without marks)."""
        key = (m["k"], v)
        if key not in self._measures:
            g = self.geometry.get(m["k"], {}).get(v)
            self._measures[key] = fit2.measures(mon_rows(m, v), g) if g else None
        return self._measures[key]

    def claude_pair2(self, m, p):
        """Claude's fit v2 for both sides, shaped like a pair record, or None when the Pokémon has no geometry."""
        F = self.measures(m, "f")
        if not F:
            return None
        spec = wear.WEAR.get(p["k"])
        if not spec:
            return None
        cells = {"f": p["px"]["f"], "b": p["px"]["b"], "bm": p["bm"]}
        out = {"by": "claude", "v": 2}
        for v in ("f", "b"):
            c = fit2.fit(spec, self.measures(m, v), F, v, cells, self.profiles.get(m["k"]), self.plan_head(m))
            if not c:
                continue
            if c.get("hide"):
                out.setdefault("hide", {})[v] = True
                out.setdefault("why", {})[v] = c["why"]
                continue
            s = self.spot(m, v, self.slot(p))
            out[v] = [c["at"][0] - s[0], c["at"][1] - s[1]]
            out.setdefault("hook", {})[v] = c["hook"]
            out.setdefault("behind", {})[v] = c["behind"]
            out.setdefault("why", {})[v] = c["why"]
            if c["turn"]:
                out.setdefault("turn", {})[v] = c["turn"]
            if c["size"] != 100:
                out.setdefault("size", {})[v] = c["size"]
            if c.get("yaw"):
                out.setdefault("yaw", {})[v] = c["yaw"]
            if c["flip"]:
                out.setdefault("flip", {})[v] = True
        return out

    def plan_head(self, m):
        e = self.edits["mons"].get(m["k"], {}).get("plan", {})
        a = m.get("an", {}).get("f")
        marked = ("merged" if a[19] & 2 else "head") if a else None
        return e.get("head") or OWNER_SAYS.get(m["k"], {}).get("head") or marked or SHAPE_HEAD.get(m["s"], "head")

    def slot(self, p):
        return self.edits["parts"].get(p["k"], {}).get("slot") or p["slot"]

    def kind(self, m, slot):
        return "hat" if slot == "HEAD" and self.plan_head(m) != "head" else "hook"

    def spot(self, m, v, slot):
        e = self.edits["mons"].get(m["k"], {})
        return list(e.get("pts", {}).get(v, {}).get(slot) or m["a"][v][slot])

    def hook(self, p, v, kind):
        e = self.edits["parts"].get(p["k"], {})
        h = e.get(kind, {}).get(v)
        if h:
            return list(h)
        if self.slot(p) == "HEAD":
            return [16, (29 if kind == "hat" else 26) - p["dy"]]
        return [16, 16 - p["dy"]]

    def pair(self, m, p):
        """Yours where set, else Claude's fit (as fitroom.html's pairOf)."""
        mine = self.edits["mons"].get(m["k"], {}).get("pairs", {}).get(p["k"])
        if mine:
            return mine
        return self.claude_pair2(m, p) or self.claude_pair(m, p) or {}

    def anat(self, m, v):
        a = m.get("an", {}).get(v)
        if not a:
            return None
        pt = lambda i: None if a[i] < 0 else [a[i], a[i + 1]]
        o = dict(head=[a[0], a[1]], hw=max(4, a[2]), tilt=a[3], crown=pt(4), eyes=pt(6), mouth=pt(8), hand=pt(10),
                 back=pt(12), waist=pt(14), tail=pt(16), h=max(8, a[18]), flags=a[19])
        mid = lambda p, q: [js_round((p[0] + q[0]) / 2), js_round((p[1] + q[1]) / 2)]
        o["face"] = mid(o["eyes"], o["mouth"]) if o["eyes"] and o["mouth"] else (o["eyes"] or o["mouth"] or o["head"])
        low = o["waist"] or [o["head"][0], min(63, o["head"][1] + o["hw"])]
        o["chest"] = [js_round(o["head"][0] + (low[0] - o["head"][0]) * 0.55), js_round(o["head"][1] + (low[1] - o["head"][1]) * 0.55)]
        o["brow"] = mid(o["crown"], o["eyes"]) if o["crown"] and o["eyes"] else (o["crown"] or o["head"])
        return o

    def bbox(self, p, v):
        hexs = p["px"][v]
        xs = [i % 32 for i, c in enumerate(hexs) if c != "0"]
        ys = [i // 32 for i, c in enumerate(hexs) if c != "0"]
        return [min(xs), min(ys), max(xs), max(ys)] if xs else [0, 0, 31, 31]

    def claude_fit(self, m, p, v):
        base, A, F = p.get("w"), self.anat(m, v), self.anat(m, "f")
        if not base or not base.get("at") or not A or not F:
            return None
        if base.get("front") and v == "b":
            return {"hide": True}
        r = dict(base, **base["hat"]) if base.get("hat") and self.plan_head(m) != "head" else base
        at = next((A[k] for k in r["at"] if A.get(k)), None)
        if not at or (r.get("needs") and not F.get(r["needs"])):
            return {"hide": True}
        dm = self.mons.get(p["dk"])
        D = dm and self.anat(dm, "f")
        size = 100
        head_w = lambda X: X["hw"] * (0.6 if X["flags"] & 2 else 1)
        if D and r.get("fit") == "head":
            size = 100 * r.get("k", 1) * head_w(F) / head_w(D)
        elif D and r.get("fit") == "body":
            size = 100 * r.get("k", 1) * F["h"] / D["h"]
        size = max(40, min(250, js_round(size / 5) * 5))
        faces = bool(A["flags"] & (8 if v == "f" else 4))
        flip = faces if r.get("dir", 0) > 0 else (not faces) if r.get("dir", 0) < 0 else False
        Db = dm and self.anat(dm, "b")
        donor_tilt = 0 if not D else D["tilt"] if v == "f" else -D["tilt"] if p["bm"] else (Db["tilt"] if Db else 0)
        bb = self.bbox(p, v)
        u = 1 - r["grip"][0] if v == "b" and r.get("dir") else r["grip"][0]
        hook = [js_round(bb[0] + u * (bb[2] - bb[0])), js_round(bb[1] + r["grip"][1] * (bb[3] - bb[1]))]
        turn = norm((A["tilt"] - (-donor_tilt if flip else donor_tilt) if r.get("tilt") else 0) + r.get("spin", 0) * (-1 if flip else 1))
        return dict(at=at, hook=hook, size=size, turn=turn, flip=flip, behind=v == "f" and bool(r.get("behind")))

    def claude_pair(self, m, p):
        out = None
        for v in ("f", "b"):
            c = self.claude_fit(m, p, v)
            if not c:
                continue
            out = out or {"by": "claude"}
            if c.get("hide"):
                out.setdefault("hide", {})[v] = True
                continue
            s = self.spot(m, v, self.slot(p))
            out[v] = [c["at"][0] - s[0], c["at"][1] - s[1]]
            out.setdefault("hook", {})[v] = c["hook"]
            out.setdefault("behind", {})[v] = c["behind"]
            if c["turn"]:
                out.setdefault("turn", {})[v] = c["turn"]
            if c["size"] != 100:
                out.setdefault("size", {})[v] = c["size"]
            if c["flip"]:
                out.setdefault("flip", {})[v] = True
        return out

    def tf(self, m, v, p, slot, f):
        me = self.edits["mons"].get(m["k"], {}).get(f, {}).get(v, {}).get(slot)
        pe = self.edits["parts"].get(p["k"], {}).get(f, {}).get(v)
        pr = self.pair(m, p).get(f, {}).get(v)
        if f == "flip":
            return bool(me) != bool(pe) != bool(pr)
        if f == "size":
            return max(25, min(300, js_round((me or 100) * (pe or 100) * (pr or 100) / 10000)))
        t = (me or 0) + (pe or 0) + (pr or 0)
        lo, hi = TF_LIM[f]
        return norm(t) if f == "turn" else max(lo, min(hi, t))

    def look(self, p):
        return self.edits["parts"].get(p["k"], {}).get("look") or "game"

    def place(self, m, v, p):
        slot = self.slot(p)
        kind = self.kind(m, slot)
        s, pr = self.spot(m, v, slot), self.pair(m, p)
        h = list(pr["hook"][v]) if pr.get("hook", {}).get(v) else self.hook(p, v, kind)
        o = pr.get(v) or [0, 0]
        tf = {f: self.tf(m, v, p, slot, f) for f in TF_DEF}
        look = self.look(p) if v == "b" else "game"
        hide = pr.get("hide")
        pl = dict(behind=pr["behind"][v] if v in pr.get("behind", {}) else (slot == "BACK" and v == "f"),
                  hidden=hide is True or bool(isinstance(hide, dict) and hide.get(v)), gone=look == "hidden", slot=slot,
                  kind=kind, look=look, tf=tf, claude=pr.get("by") == "claude")
        if tf == TF_DEF:
            pl.update(x=s[0] - h[0] + o[0], y=s[1] - h[1] + o[1], size=32, A=None)
            return pl
        A = matrix(tf)
        dx, dy = h[0] - 16, h[1] - 16
        ox, oy = js_round(A[0] * dx + A[1] * dy), js_round(A[2] * dx + A[3] * dy)
        pl.update(x=s[0] + o[0] - ox - 64, y=s[1] + o[1] - oy - 64, size=128, A=A)
        return pl


def js_round(x):
    """Math.round: halves go up, as the page rounds."""
    return math.floor(x + 0.5)


def matrix(tf):
    r, k = math.radians(tf["turn"]), math.tan(math.radians(tf["skew"]))
    w, z = math.cos(math.radians(tf["yaw"])), tf["size"] / 100
    c, n = math.cos(r), math.sin(r)
    x = -w if tf.get("flip") else w
    return [z * c * x, z * (c * k - n), z * n * x, z * (n * k + c)]


def part_rgba(p, v, look):
    """The part's 32x32 view as RGBA rows, with the look from behind applied; None when it is not seen."""
    def cells(key):
        hexs, pal = p["px"][key], p["pal"]
        return [[(tuple(pal[int(hexs[y * 32 + x], 16)]) + (255,)) if int(hexs[y * 32 + x], 16) else None
                 for x in range(32)] for y in range(32)]
    if v == "f" or look == "game":
        return cells(v)
    if look == "hidden":
        return None
    if look == "draw" and "d" in p["px"]:
        return cells("d")
    mirrored = [list(reversed(r)) for r in cells("f")]
    return plain(mirrored) if look in ("plain", "draw") else mirrored


def plain(rows):
    counts = {}
    for r in rows:
        for c in r:
            if c:
                counts[c] = counts.get(c, 0) + 1
    if not counts:
        return rows
    dark = min(counts, key=lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2])
    others = {c: n for c, n in counts.items() if c != dark}
    fill = max(others, key=others.get) if others else dark
    out = [[None] * 32 for _ in range(32)]
    for y in range(32):
        for x in range(32):
            if rows[y][x]:
                edge = x in (0, 31) or y in (0, 31) or not rows[y][x - 1] or not rows[y][x + 1] or not rows[y - 1][x] or not rows[y + 1][x]
                out[y][x] = dark if edge else fill
    return out


def affine(rows, A, B=128, n=32):
    det = A[0] * A[3] - A[1] * A[2]
    pa, pb = js_round(A[3] / det * 256), js_round(-A[1] / det * 256)
    pc, pd = js_round(-A[2] / det * 256), js_round(A[0] / det * 256)
    half, mid = B // 2, (n // 2) * 256
    out = [[None] * B for _ in range(B)]
    for y in range(B):
        for x in range(B):
            dx, dy = x - half, y - half
            tx, ty = (pa * dx + pb * dy + mid) >> 8, (pc * dx + pd * dy + mid) >> 8
            if 0 <= tx < n and 0 <= ty < n and rows[ty][tx]:
                out[y][x] = rows[ty][tx]
    return out


def to_image(rows):
    im = Image.new("RGBA", (len(rows[0]), len(rows)), (0, 0, 0, 0))
    im.putdata([c or (0, 0, 0, 0) for r in rows for c in r])
    return im


def mon_image(m, v):
    return Image.open(io.BytesIO(base64.b64decode(m[v].split(",", 1)[1]))).convert("RGBA")


def mon_rows(m, v):
    """The sprite's 64 rows of palette indices (the page's PNG is the frame as cut.frame reads it)."""
    im = Image.open(io.BytesIO(base64.b64decode(m[v].split(",", 1)[1])))
    px = im.load()
    return [[px[x, y] for x in range(64)] for y in range(64)]


def compose(fit, m, p, v, margin=16):
    """The wearer with the part on, in a (64 + 2 margin) square, as the page draws it (pair hidden = faint)."""
    W = 64 + 2 * margin
    scene = Image.new("RGBA", (W, W), (236, 230, 238, 255))
    mon = mon_image(m, v)
    pl = fit.place(m, v, p) if p else None
    part = None
    if pl and not pl["gone"]:
        rows = part_rgba(p, v, pl["look"])
        if rows:
            part = to_image(affine(rows, pl["A"]) if pl["A"] else rows)
            if pl["hidden"]:
                part.putalpha(part.getchannel("A").point(lambda a: a // 4))
    pos = (pl["x"] + margin, pl["y"] + margin) if pl else None
    if part and pl["behind"]:
        scene.alpha_composite(part, dest=pos) if pos[0] >= 0 and pos[1] >= 0 else paste_any(scene, part, pos)
    scene.alpha_composite(mon, dest=(margin, margin))
    if part and not pl["behind"]:
        paste_any(scene, part, pos)
    return scene


def paste_any(scene, part, pos):
    """alpha_composite with a position that may be negative or run off the edge."""
    x, y = pos
    sx, sy = max(0, -x), max(0, -y)
    w, h = min(part.width - sx, scene.width - max(0, x)), min(part.height - sy, scene.height - max(0, y))
    if w > 0 and h > 0:
        scene.alpha_composite(part.crop((sx, sy, sx + w, sy + h)), dest=(max(0, x), max(0, y)))


def sheet(out, fit, tiles, scale=3, cols=6):
    """tiles: (label, scene) pairs, drawn at `scale` with the label under each."""
    if not tiles:
        return
    tw, th = tiles[0][1].width * scale, tiles[0][1].height * scale + 18
    rows = (len(tiles) + cols - 1) // cols
    im = Image.new("RGB", (cols * (tw + 6) + 6, rows * (th + 6) + 6), (24, 16, 24))
    dr = ImageDraw.Draw(im)
    for i, (label, scene) in enumerate(tiles):
        x, y = 6 + (i % cols) * (tw + 6), 6 + (i // cols) * (th + 6)
        im.paste(scene.resize((tw, tw), Image.NEAREST).convert("RGB"), (x, y))
        dr.text((x + 4, y + tw + 3), label, fill=(238, 238, 238))
    im.save(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["sheet", "review", "merge"])
    ap.add_argument("out")
    ap.add_argument("--edits")
    ap.add_argument("--mon", action="append", default=[])
    ap.add_argument("--parts", nargs="*")
    ap.add_argument("--edited-only", action="store_true", help="only the parts the owner fitted on each Pokémon")
    ap.add_argument("--src", help="merge: the directory of the helpers' NN.json files")
    args = ap.parse_args()
    if args.cmd == "merge":
        n, problems = merge_geometry(args.src, GEOMETRY)
        print(f"{GEOMETRY}: {n} Pokémon with both views; {len(problems)} problems")
        for pr in problems:
            print(" ", pr)
        return
    data, edits = load(args.edits)
    fit = Fit(data, edits)
    if args.cmd == "review":
        review(args.out, fit, args.mon, args.parts)
        return
    tiles = []
    for k in args.mon:
        m = fit.mons[k]
        keys = args.parts or ([pk for pk in fit.parts if pk in fit.pair(m, {"k": pk}) or True] if not args.edited_only
                              else list(edits["mons"].get(k, {}).get("pairs", {})))
        for pk in keys:
            p = fit.parts[pk]
            for v in ("f", "b"):
                tiles.append((f"{m['n']} {p['n']} {v}", compose(fit, m, p, v)))
    sheet(args.out, fit, tiles)
    print(args.out, len(tiles), "tiles")



def review(out, fit, keys, part_keys, scale=3):
    """A sheet of each Pokémon wearing each part, front then back, with the fit's size and why under each pair."""
    tiles = []
    for k in keys:
        m = fit.mons[k]
        for pk in part_keys or list(fit.parts):
            p = fit.parts[pk]
            pr = fit.pair(m, p)
            pair_img = Image.new("RGBA", (2 * 96, 96 + 24), (24, 16, 24, 255))
            for i, v in enumerate(("f", "b")):
                pair_img.paste(compose(fit, m, p, v), (i * 96, 0))
            dr = ImageDraw.Draw(pair_img)
            sz = pr.get("size", {})
            dr.text((2, 97), f"{m['n']} · {p['n']} · f {sz.get('f', 100)}% b {sz.get('b', 100)}%", fill=(238, 238, 238))
            why = (pr.get("why") or {}).get("f", "")
            dr.text((2, 109), why[:60], fill=(190, 190, 200))
            tiles.append(pair_img)
    cols = 3
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    im = Image.new("RGB", (cols * (tw * scale // 3 + 6) + 6, rows * (th * scale // 3 + 6) + 6), (24, 16, 24))
    for i, t in enumerate(tiles):
        t2 = t.resize((tw * scale // 3, th * scale // 3), Image.NEAREST).convert("RGB")
        im.paste(t2, (6 + (i % cols) * (tw * scale // 3 + 6), 6 + (i // cols) * (th * scale // 3 + 6)))
    im.save(out)
    print(out, len(tiles), "pairs")


def merge_geometry(src_dir, out):
    """Gather the helpers' sheets (src_dir/NN.json, each {folder: {f: {...}, b: {...}}}) into geometry.json, checking
    every point lies in the frame and every head box is a box."""
    merged, problems = {}, []
    for f in sorted(os.listdir(src_dir)):
        if not f.endswith(".json"):
            continue
        got = json.load(open(os.path.join(src_dir, f)))
        for k, views in got.items():
            for v in ("f", "b"):
                a = views.get(v)
                if not a or not a.get("head"):
                    problems.append(f"{f} {k} {v}: no head box")
                    continue
                hb = a["head"]
                if len(hb) != 4 or not (0 <= hb[0] <= hb[2] <= 63 and 0 <= hb[1] <= hb[3] <= 63):
                    problems.append(f"{f} {k} {v}: head box {hb}")
                for name in ("eyes", "mouth", "chest", "back", "waist", "tail"):
                    pt = a.get(name)
                    if pt is not None and not (isinstance(pt, list) and len(pt) == 2 and all(isinstance(c, (int, float)) and 0 <= c <= 63 for c in pt)):
                        problems.append(f"{f} {k} {v}: {name} {pt}")
                for h in a.get("hands") or []:
                    if not (isinstance(h, list) and len(h) == 2 and all(0 <= c <= 63 for c in h)):
                        problems.append(f"{f} {k} {v}: hand {h}")
            merged[k] = views
    json.dump(merged, open(out, "w"), indent=0, sort_keys=True)
    return sum(1 for a in merged.values() if "f" in a and "b" in a), problems


def grid_tile(m, v, scale=3):
    """One sprite at `scale` on a light ground with a line every 8 px (labelled) and a faint one every 4 px,
    for reading body points off by eye."""
    pad_l, pad_t = 18, 26
    S = 64 * scale
    im = Image.new("RGB", (S + pad_l + 4, S + pad_t + 4), (250, 250, 250))
    dr = ImageDraw.Draw(im)
    dr.rectangle([pad_l, pad_t, pad_l + S - 1, pad_t + S - 1], fill=(240, 236, 242))
    for i in range(0, 65, 4):
        col = (150, 150, 170) if i % 8 == 0 else (215, 212, 222)
        dr.line([pad_l + i * scale, pad_t, pad_l + i * scale, pad_t + S], fill=col)
        dr.line([pad_l, pad_t + i * scale, pad_l + S, pad_t + i * scale], fill=col)
        if i % 8 == 0 and i < 64:
            dr.text((pad_l + i * scale + 1, pad_t - 11), str(i), fill=(90, 60, 100))
            dr.text((1, pad_t + i * scale + 1), str(i), fill=(90, 60, 100))
    im.paste(mon_image(m, v).resize((S, S), Image.NEAREST), (pad_l, pad_t), mon_image(m, v).resize((S, S), Image.NEAREST))
    dr.text((pad_l, 1), f"{m['k']} {'FRONT' if v == 'f' else 'BACK'}", fill=(20, 10, 20))
    return im


def grid_sheet(out, mons, v, cols=5, scale=3):
    tiles = [grid_tile(m, v, scale) for m in mons]
    tw, th = tiles[0].width, tiles[0].height
    rows = (len(tiles) + cols - 1) // cols
    im = Image.new("RGB", (cols * (tw + 8), rows * (th + 8)), (255, 255, 255))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % cols) * (tw + 8), (i // cols) * (th + 8)))
    im.save(out)


def merge_anatomy(src_dir, manifest, out):
    """Gather the per-sheet body points (src_dir/<f|b>-NN.json) into one {key: {f: {...}, b: {...}}} file, and
    say what is missing or out of range."""
    man = json.load(open(manifest))
    merged, problems = {}, []
    for sheet, keys in sorted(man.items()):
        path = os.path.join(src_dir, sheet + ".json")
        if not os.path.exists(path):
            problems.append(f"{sheet}: no file")
            continue
        got = json.load(open(path))
        v = sheet[0]
        for k in keys:
            a = got.get(k)
            if not a or not a.get("head"):
                problems.append(f"{sheet} {k}: no head")
                continue
            for name, val in a.items():
                if isinstance(val, list) and name != "head" and any((not isinstance(c, (int, float))) or c < -8 or c > 72 for c in val):
                    problems.append(f"{sheet} {k}: {name} {val}")
            merged.setdefault(k, {})[v] = a
    json.dump(merged, open(out, "w"), indent=0, sort_keys=True)
    both = sum(1 for a in merged.values() if "f" in a and "b" in a)
    return both, problems


MARK = {"crown": (240, 200, 0), "eyes": (0, 190, 220), "mouth": (230, 40, 40), "hand": (40, 170, 40),
        "back": (40, 80, 230), "waist": (240, 130, 0), "tail": (160, 60, 200)}


def points_tile(m, v, a, scale=3):
    """The sprite with its marked body points: the head as a circle with its tilt, each point a dot."""
    S = 64 * scale
    im = Image.new("RGB", (S, S + 14), (244, 240, 246))
    im.paste(mon_image(m, v).resize((S, S), Image.NEAREST), (0, 0), mon_image(m, v).resize((S, S), Image.NEAREST))
    dr = ImageDraw.Draw(im)
    if a and a.get("head"):
        hx, hy, hw, tilt = (a["head"] + [0, 0, 0, 0])[:4]
        r = hw * scale / 2
        dr.ellipse([hx * scale - r, hy * scale - r, hx * scale + r, hy * scale + r], outline=(255, 255, 255), width=2)
        t = math.radians(tilt or 0)
        dr.line([hx * scale, hy * scale, hx * scale + math.sin(t) * r, hy * scale - math.cos(t) * r], fill=(255, 255, 255), width=2)
        for k, col in MARK.items():
            pt = a.get(k)
            if pt:
                x, y = pt[0] * scale, pt[1] * scale
                dr.ellipse([x - 4, y - 4, x + 4, y + 4], fill=col, outline=(0, 0, 0))
    dr.text((2, S + 1), f"{m['k']} {v}", fill=(20, 10, 20))
    return im


def points_sheet(out, fit, anat, keys, views=("f", "b"), cols=6):
    tiles = [points_tile(fit.mons[k], v, anat.get(k, {}).get(v)) for k in keys for v in views]
    tw, th = tiles[0].size
    rows = (len(tiles) + cols - 1) // cols
    im = Image.new("RGB", (cols * (tw + 4), rows * (th + 4)), (255, 255, 255))
    for i, t in enumerate(tiles):
        im.paste(t, ((i % cols) * (tw + 4), (i // cols) * (th + 4)))
    im.save(out)


if __name__ == "__main__":
    main()
