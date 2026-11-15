#!/usr/bin/env python3
"""The parts fitting room (SG-09): a phone page for placing each species part on every Pokémon by hand.

    tools/relics/fitroom.py             # writes build/fitroom/fitroom.html
    tools/relics/fitroom.py --shapes F  # with a local copy of PokéAPI's pokemon_species.csv

The page holds every species in the game's dex (base forms and HnS's regional forms) as the ROM draws
it, the first front frame and the back sprite, and every part's two cells from cut.py. It starts each
part where src/relic.c's FindAnchor puts it today, and each Pokémon's body (has a head, head is the
body, legs...) from the Pokédex's body shape (PokéAPI's shape_id). The owner drags parts into place
and leaves notes; the page keeps those edits in its own store, not in this repository.

How a part is placed, in the page and for the ROM to follow:
    cell top-left = the Pokémon's spot for the part's slot - the part's hook + this pair's nudge
A spot is a point on the wearer per view and slot (HEAD the head line's middle, FACE 10 px under it,
BACK 4 px under it facing us and 14 facing away, BODY the drawn box's middle); a hook is the part's
point that lands on it (16, 26 - dy for a head part, 16, 16 - dy otherwise), with a second hook, the
hat (16, 29 - dy), for head parts on a wearer whose head is its body or who has none. With nothing
moved this is exactly FindAnchor's placement. A part is also shaped: spin (all the way round), size,
turn (about the up axis, so it narrows) and skew, each adding up (size multiplying) the same three ways
and pivoting on the hook. The page draws them as the GBA's affine sprites would (one 2x2 matrix, 8.8
fixed point, nearest pixel), so what it shows is what the hardware can do. From behind a
part can look as cut, as its front mirrored, plain (its outline and main colour, details filled: still
its own pixels' colours) or not be seen at all, or be drawn new where the owner asks for it (AI-made
art may fill the gaps, the owner's word of 2026-11-10; a drawn back rides in the data as px.d).
"""
import argparse
import base64
import csv
import io
import json
import os
import re
import sys
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import cut  # noqa: E402
import fit2  # noqa: E402
import wear  # noqa: E402
from PIL import Image  # noqa: E402

OUT = os.path.join(ROOT, "build/fitroom")
ANATOMY = os.path.join(HERE, "anatomy.json")
GEOMETRY = os.path.join(HERE, "geometry.json")  # the careful marks (Gen 1 so far), tools/relics/fit2.py
PROFILES = os.path.join(HERE, "profiles.json")  # what each Pokémon is and how it holds things

# How each part is worn, read off what it is (its 3D shape and use) and the owner's fits on Sableye and Poliwhirl
# (2026-11-10). at: the body points to try in turn (head, crown, eyes, mouth, hand, back, waist, tail, and the
# derived face, chest, brow); grip: the part's own point that goes there, as fractions of its drawn box (x, y);
# fit: what sizes it, the wearer's head ("head", by head widths) or its height ("body"), against the donor's, times
# k; tilt: turns with the head (less the donor's own head tilt, which the cut carries); spin: degrees more; dir: 1 faces
# the way the wearer faces (flipped if need be), -1 the other way (a plume that streams back);
# behind: drawn behind the Pokémon when it faces us; front: not seen from behind; needs: hidden without that point;
# hat: what changes on a Pokémon whose head is its body (a helm becomes a hat).
HELM = dict(at=["eyes", "head"], grip=(0.58, 0.45), fit="head", k=1.5, tilt=1, dir=1,
            hat=dict(at=["crown"], grip=(0.5, 1.0), spin=40, k=1.35))
WEAR = {
    "cubone_skull": HELM, "charizard_skull": HELM,
    "head_shell": dict(at=["crown"], grip=(0.5, 0.7), fit="head", k=1.2, tilt=1, dir=1),
    "arbok_venom": dict(at=["chest", "head"], grip=(0.5, 0.5), fit="head", front=1),
    "togepi_shell": dict(at=["crown"], grip=(0.5, 0.3), fit="head", k=1.0, tilt=1, spin=180),
    "pupitar_shell": dict(at=["crown"], grip=(0.5, 0.85), fit="head", k=1.2, tilt=1, dir=1),
    "lotad_lily": dict(at=["crown"], grip=(0.5, 0.85), fit="head", k=0.8, tilt=1, dir=1),
    "swellow_tail": dict(at=["tail", "back"], grip=(0.1, 0.95), fit="body", dir=1, behind=1),
    "kirlia_antenna": dict(at=["crown"], grip=(0.5, 1.0), fit="head", tilt=1),
    "breloom_cap": dict(at=["crown"], grip=(0.5, 0.8), fit="head", k=1.2, tilt=1, spin=-35, dir=1),
    "hariyama_pants": dict(at=["waist"], grip=(0.5, 0.45), fit="body", needs="waist"),
    "sableye_eyes": dict(at=["eyes"], grip=(0.5, 0.5), fit="head", tilt=1, front=1),
    "roselia_rose": dict(at=["hand", "crown"], grip=(0.5, 0.95), fit="body"),
    "sharpedo_skin": dict(at=["crown"], grip=(0.5, 1.0), fit="head", tilt=1, dir=1),
    "flygon_eyes": dict(at=["eyes"], grip=(0.5, 0.5), fit="head", tilt=1, front=1),
    "duskull_mask": dict(at=["eyes"], grip=(0.3, 0.4), fit="head", k=1.2, tilt=1, dir=1, front=1),
    "metagross_cross": dict(at=["eyes"], grip=(0.5, 0.5), fit="head", k=1.35, tilt=1, front=1),
    "bastiodon_shield": dict(at=["hand", "face"], grip=(0.5, 0.5), fit="body", dir=1),
    "skuntank_oil": dict(at=["tail", "back"], grip=(0.05, 0.85), fit="body", dir=1, behind=1),
    "scyther_wings": dict(at=["back"], grip=(0.5, 0.9), fit="body", behind=1),
    "lapras_shell": dict(at=["back"], grip=(0.5, 0.65), fit="body", dir=1, behind=1),
    "mareep_wool": dict(at=["chest", "head"], grip=(0.5, 0.5), fit="body", dir=1),
    "sneasel_feather": dict(at=["crown"], grip=(0.4, 1.0), fit="head", tilt=1, dir=1),
    "magcargo_shell": dict(at=["back"], grip=(0.5, 0.65), fit="body", dir=1, behind=1),
    "kabutops_cleavers": dict(at=["hand", "mouth"], grip=(0.5, 1.0), fit="body"),
    "pinsir_horns": dict(at=["crown"], grip=(0.5, 1.0), fit="head", k=0.85, tilt=1),
    "beedrill_stinger": dict(at=["chest"], grip=(0.5, 0.5), fit="body"),
    "pidgeot_feathers": dict(at=["crown"], grip=(0.1, 0.85), fit="head", tilt=1, dir=1, behind=1),
    "predator_teeth": dict(at=["mouth"], grip=(0.5, 0.3), fit="head", tilt=1, dir=1),
    "sandslash_claws": dict(at=["hand"], grip=(0.5, 0.5), fit="body", dir=1, needs="hand"),
    "drill_horn": dict(at=["brow"], grip=(0.85, 0.7), fit="head", tilt=1, dir=1),
    "bayleef_leaf_blade": dict(at=["crown"], grip=(0.5, 0.9), fit="head", tilt=1, dir=1),
    "loudred_ears": dict(at=["head"], grip=(0.5, 0.5), fit="head", k=1.3, tilt=1),
    "seviper_venom": dict(at=["mouth"], grip=(0.5, 0.2), fit="head", tilt=1),
    "absol_blade": dict(at=["crown"], grip=(0.5, 0.95), fit="head", tilt=1, dir=1),
    "empoleon_trident": dict(at=["crown"], grip=(0.5, 1.0), fit="head", tilt=1),
    "mamoswine_tusk": dict(at=["mouth", "head"], grip=(0.5, 0.25), fit="head", tilt=1),
    "octillery_cannon": dict(at=["mouth"], grip=(0.8, 0.5), fit="head", tilt=1, dir=1),
    "haxorus_blade": dict(at=["face", "head"], grip=(0.5, 0.5), fit="head", tilt=1),
    "tinkaton_hammer": dict(at=["hand", "mouth"], grip=(0.1, 0.85), fit="body", dir=1),
    "boxing_gloves": dict(at=["chest"], grip=(0.5, 0.5), fit="head", needs="hand"),
    "sceptile_tail": dict(at=["tail", "back"], grip=(0.6, 1.0), fit="body", dir=1, behind=1),
    "bulbasaur_bulb": dict(at=["back"], grip=(0.5, 0.9), fit="body", dir=1, behind=1),
    "heracross_shell": dict(at=["back"], grip=(0.5, 0.6), fit="body", dir=1, behind=1),
    "shiftry_bark": dict(at=["waist", "chest"], grip=(0.5, 0.5), fit="body", dir=1),
    "spoink_pearl": dict(at=["crown"], grip=(0.5, 1.0), fit="head", tilt=1),
    "shinx_star": dict(at=["tail", "crown"], grip=(0.5, 0.9), fit="head"),
    "shuckle_shell": dict(at=["back"], grip=(0.5, 0.6), fit="body", dir=1, behind=1),
    "beautifly_proboscis": dict(at=["crown"], grip=(0.55, 0.0), fit="head", tilt=1, spin=170),
    "hypno_pendulum": dict(at=["hand", "mouth"], grip=(0.0, 0.0), fit="body", dir=1),
    "sunflora_petals": dict(at=["head"], grip=(0.5, 0.5), fit="head", k=1.1, behind=1),
    "shedinja_shell": dict(at=["back"], grip=(0.5, 0.5), fit="body", behind=1),
}
POINTS = ["crown", "eyes", "mouth", "hand", "back", "waist", "tail"]


def anatomy_row(a):
    """One view's marked body points, packed: head x, y, width, tilt; then x, y of each of POINTS (-1, -1
    when absent); height; flags (1 arms, 2 head is the body, 4 faces left, 8 faces right)."""
    if not a or not a.get("head"):
        return None
    row = [int(round(v)) for v in a["head"][:4]]
    for k in POINTS:
        pt = a.get(k)
        row += [int(round(pt[0])), int(round(pt[1]))] if pt else [-1, -1]
    face = a.get("face")
    row += [int(a.get("h") or 0), (1 if a.get("arms") else 0) | (2 if a.get("headIsBody") else 0)
            | (4 if face == "left" else 8 if face == "right" else 0)]
    return row
SHAPES_URL = "https://raw.githubusercontent.com/PokeAPI/pokeapi/master/data/v2/csv/pokemon_species.csv"


def png(rows, pal):
    """A 4bpp indexed PNG data URI, index 0 transparent, in the sprite's own colours."""
    im = Image.new("P", (len(rows[0]), len(rows)))
    flat = [v for c in pal[:16] for v in c]
    im.putpalette(flat + [0] * (48 - len(flat)))
    im.putdata([v for r in rows for v in r])
    b = io.BytesIO()
    im.save(b, "PNG", optimize=True, transparency=0, bits=4)
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def spots(rows, back):
    """The four slots' spots on one view, and the drawn box. The head line is FindAnchor's: the first
    row from the top whose drawn width is 7/20 of the sprite's, at least 6 px."""
    counts = [sum(1 for v in r if v) for r in rows]
    xs = [x for x in range(64) if any(r[x] for r in rows)]
    ys = [y for y, c in enumerate(counts) if c]
    if not xs:
        return None, None
    threshold = max(6, (xs[-1] - xs[0] + 1) * 7 // 20)
    head = next((y for y in ys if counts[y] >= threshold), ys[0])
    row = rows[head]
    cx = (next(x for x in range(64) if row[x]) + max(x for x in range(64) if row[x])) // 2
    pts = {"HEAD": [cx, head], "FACE": [cx, head + 10], "BACK": [cx, head + (14 if back else 4)],
           "BODY": [(xs[0] + xs[-1]) // 2, (ys[0] + ys[-1]) // 2]}
    return pts, [xs[0], ys[0], xs[-1] + 1, ys[-1] + 1]


def title(name):
    return " ".join("-".join(p[:1].upper() + p[1:].lower() for p in w.split("-")) for w in name.split(" "))


def species():
    """(dex number, species constant, name, graphics folder) for every dex entry, its base form."""
    num = {m.group(1): int(m.group(2)) for m in re.finditer(
        r"^#define SPECIES_(\w+)\s+(\d+)\s*$", open(os.path.join(ROOT, "include/constants/species.h")).read(), re.M)}
    text = open(os.path.join(ROOT, "include/constants/pokedex.h")).read()
    enum = text[text.index("NATIONAL_DEX_NONE"):]
    dex = {}
    for i, m in enumerate(re.finditer(r"NATIONAL_DEX_(\w+)", enum[:enum.index("}")])):
        dex.setdefault(m.group(1), i)
    gfx = {}
    for m in re.finditer(r"(gMonFrontPic_\w+)\[\]\s*=\s*INCBIN_U32\(\"graphics/pokemon/([^\"]+)/[^/\"]+\"\)",
                         open(os.path.join(ROOT, "src/data/graphics/pokemon.h")).read()):
        gfx.setdefault(m.group(1), m.group(2))
    best = {}
    for g in range(1, 10):
        src = open(os.path.join(ROOT, f"src/data/pokemon/species_info/gen_{g}_families.h")).read()
        heads = list(re.finditer(r"\[SPECIES_(\w+)\]\s*=", src))
        for i, h in enumerate(heads):
            body = src[h.end():heads[i + 1].start() if i + 1 < len(heads) else len(src)]
            nm = re.search(r"\.speciesName\s*=\s*_\(\"([^\"]*)\"\)", body)
            nd = re.search(r"\.natDexNum\s*=\s*NATIONAL_DEX_(\w+)", body)
            fp = re.search(r"\.frontPic\s*=\s*(gMonFrontPic_\w+)", body)
            sid = h.group(1)
            if not (nm and nd and fp) or sid not in num or fp.group(1) not in gfx or not dex.get(nd.group(1)):
                continue
            n = dex[nd.group(1)]
            if n not in best or num[sid] < best[n][0]:  # the base form has the lowest constant
                best[n] = (num[sid], sid, nm.group(1), gfx[fp.group(1)])
    return [(n,) + best[n][1:] for n in sorted(best)]


def build(shapes_csv):
    shape = {}
    with open(shapes_csv, newline="") as f:
        for r in csv.DictReader(f):
            shape[int(r["id"])] = int(r["shape_id"] or 0)
    mons = []
    for n, sid, name, folder in species():
        front, back, pal = cut.donor_files(folder)
        if not (os.path.exists(front) and os.path.exists(back) and os.path.exists(pal)):
            print("no sprite:", sid, folder, file=sys.stderr)
            continue
        p = cut.read_pal(pal)
        fr, br = cut.frame(front), cut.frame(back)
        fpts, fbox = spots(fr, False)
        bpts, bbox = spots(br, True)
        if fpts and bpts:
            mons.append({"k": folder, "n": title(name), "d": n, "s": shape.get(n, 0), "f": png(fr, p), "b": png(br, p),
                         "a": {"f": fpts, "b": bpts}, "x": {"f": fbox, "b": bbox}})
    anat = json.load(open(ANATOMY)) if os.path.exists(ANATOMY) else {}
    geometry = json.load(open(GEOMETRY)) if os.path.exists(GEOMETRY) else {}
    profiles = json.load(open(PROFILES)) if os.path.exists(PROFILES) else {}
    for m in mons:
        a = anat.get(m["k"], {})
        rows = {v: anatomy_row(a.get(v)) for v in ("f", "b")}
        if rows["f"] and rows["b"]:
            m["an"] = rows
        g = geometry.get(m["k"])
        if g and g.get("f") and g.get("b"):  # Claude's fit v2: measured geometry, the page's claudeFit2 reads it
            front, back, _ = cut.donor_files(m["k"])
            meas = {"f": fit2.measures(cut.frame(front), g["f"]), "b": fit2.measures(cut.frame(back), g["b"])}
            if meas["f"] and meas["b"]:
                m["g"] = meas
        if m["k"] in profiles:
            m["pf"] = profiles[m["k"]]
    base = {m["k"]: m for m in mons}
    for m in mons:  # a regional form (rattata/alola) takes its species' Pokédex number and body shape
        b = base.get(m["k"].split("/")[0]) if "/" in m["k"] else None
        if b:
            m["s"], m["bd"] = b["s"], b["d"]
    parts = []
    for key, spec in cut.PARTS.items():
        sheet, icon, pal, _, _ = cut.build(key, spec)
        parts.append({"k": key, "n": title(spec["name"]), "donor": title(spec["donor"]), "slot": spec["anchor"],
                      "dy": spec.get("dy", 0), "lends": spec.get("lends", ""),
                      "does": f"{spec['ability']} (ability)" if spec.get("ability") else spec.get("effect", ""),
                      "f": png(sheet[:cut.CELL], pal), "b": png(sheet[cut.CELL:], pal), "i": png(icon, pal),
                      "bm": spec["back"] == cut.MIRROR, "pal": [list(c) for c in pal[:16]], "dk": spec["donor"],
                      "w": {k: (list(v) if isinstance(v, tuple) else v) for k, v in WEAR.get(key, {}).items()},
                      "w2": wear.WEAR.get(key),
                      "px": {v: "".join("%x" % i for r in rows for i in r)
                             for v, rows in (("f", sheet[:cut.CELL]), ("b", sheet[cut.CELL:]))}})
    return {"mons": mons, "parts": parts}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--shapes", help="PokéAPI's pokemon_species.csv (fetched into build/fitroom/ when absent)")
    args = ap.parse_args()
    os.makedirs(OUT, exist_ok=True)
    shapes = args.shapes or os.path.join(OUT, "pokemon_species.csv")
    if not os.path.exists(shapes):
        urllib.request.urlretrieve(SHAPES_URL, shapes)
    data = json.dumps(build(shapes), separators=(",", ":"))
    with open(os.path.join(OUT, "fitdata.json"), "w") as f:  # for tools/relics/fitsim.py
        f.write(data)
    page = open(os.path.join(HERE, "fitroom.html")).read().replace("__FITDATA__", data.replace("</", "<\\/"))
    out = os.path.join(OUT, "fitroom.html")
    with open(out, "w") as f:
        f.write(page)
    d = json.loads(data)
    print(f"{out}: {len(d['mons'])} Pokémon ({sum(1 for m in d['mons'] if m.get('g'))} with measured geometry), {len(d['parts'])} parts, {len(page) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
