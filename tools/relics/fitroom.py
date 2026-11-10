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
from PIL import Image  # noqa: E402

OUT = os.path.join(ROOT, "build/fitroom")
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
                      "bm": spec["back"] == cut.MIRROR, "pal": [list(c) for c in pal[:16]],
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
    page = open(os.path.join(HERE, "fitroom.html")).read().replace("__FITDATA__", data.replace("</", "<\\/"))
    out = os.path.join(OUT, "fitroom.html")
    with open(out, "w") as f:
        f.write(page)
    d = json.loads(data)
    print(f"{out}: {len(d['mons'])} Pokémon, {len(d['parts'])} parts, {len(page) / 1e6:.2f} MB")


if __name__ == "__main__":
    main()
