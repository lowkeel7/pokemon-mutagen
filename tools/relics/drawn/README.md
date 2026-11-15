# Drawn parts art

A file here takes the place of `tools/relics/cut.py`'s cut for one view of a species part, so a rerun
of the script keeps it:

- `<part>.front.png` and `<part>.back.png`: what the part's 32x32 cells show, facing you and from
  behind, trimmed and placed like a cut. A part whose back is the mirror of its front (`back=MIRROR` in
  `PARTS`) mirrors a drawn front too.
- `<part>.icon.png`: the 24x24 bag icon. Without one the front is shrunk to fit by whole pixels, which
  spoils anything much bigger than the icon.

Each is an indexed PNG in the part's own palette (the donor's `normal_gba.pal` or `normal.pal`, or the
recolour species' for a recoloured part), by index; `cut.py` refuses a file whose colours differ.
`tools/relics/cut.py --start <part>` copies the part's cut views here to draw over. An editor that
exports RGBA needs its export mapped back onto the palette by index first. Don't commit an editor's
project files: a Pixelorama `.pxo` keeps the absolute path it was saved from (`.gitignore` has them).

The bar is the donor's own GBA look: its 16 colours only, a dark outline that closes where the cut
left the body, no stray body pixels, the donor's shading and light, whole pixels with no smoothing.
Every file here is AI-made unless `docs/pokerom/PROVENANCE.md` says otherwise, and has a row there.
After a change: `tools/relics/cut.py`, `tools/relics/cut.py --docs`, `make hns`.
