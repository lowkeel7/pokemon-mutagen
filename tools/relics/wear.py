"""How each species part is worn, thought through part by part (SG-09, the fitting room's "Claude's fit", v2).

Each entry says what the part is as a thing in the world, which measure of the wearer sizes it (the part's drawn width
becomes `f` times that measure), where on the wearer it goes and by which of its own points (the grip, as fractions of
its drawn box: (0.5, 0) its top middle, (0.5, 1) its bottom middle), whether it leans with the head and turns with the
wearer's facing, whether it is drawn behind the wearer, and how a wearer that cannot hold things carries a tool.

Measures (tools/relics/fitsim.py `measures`, from the marked geometry and the sprite's own pixels):
  headW   the cranium's width (the head box, ears and horns left out)      headH  crown to the eye line
  chestW  the torso's drawn width at the chest point                        backW  at the back point
  waistW  at the waist (chestW when there is no waist)                      bodyW  the sprite's widest row
  bodyH   the sprite's drawn height                                         handD  between the first two hands

Points: crown (top middle of the head box), eyes, brow (between crown and eyes), face (the head box's middle), jaw (the
eye line, 0.3 headH lower), mouth, chest, back, waist, tail, hand (the first hand), hand2 (the second), belly (chest and
waist's middle), side (beside the head, on the side it faces away from), ear (the crown's far side).

Carry modes, by the wearer's grip (hand, paw, claw, pincer, tentacle, vine, mouth, none) and `tool` (psychic floats it).
"""

HEAD, FACE, BODY, BACK = "HEAD", "FACE", "BODY", "BACK"


def W(what, fit, at, grip, **k):
    d = dict(what=what, fit=fit, at=at, grip=grip)
    d.update(k)
    return d


# A tool in a hand, a paw, a claw, a pincer, a tentacle; in the mouth when there are no forelimbs; leaning on the body
# when there is nothing to hold it with; floating beside a psychic wearer.
def TOOL(hand_grip, mouth_grip=None, mouth_spin=0, lean_spin=20):
    return dict(hand=dict(at="hand", grip=hand_grip), paw=dict(at="chest", grip=(0.5, 0.5)),
                claw=dict(at="hand", grip=hand_grip), pincer=dict(at="hand", grip=hand_grip),
                tentacle=dict(at="hand", grip=hand_grip), vine=dict(at="hand", grip=hand_grip),
                mouth=dict(at="mouth", grip=mouth_grip or hand_grip, spin=mouth_spin),
                none=dict(at="chest", grip=(0.5, 0.6), behind=1, spin=lean_spin),
                psychic=dict(at="side", grip=(0.5, 0.5), spin=-10))


# Worn on the hands: on both when two are seen (sized so each half lands on a hand), else carried at the chest.
PAIR_ON_HANDS = dict(hand="hands", paw="hands", claw="hands", pincer="hands", tentacle="hands", vine="hands",
                     mouth=dict(at="chest", grip=(0.5, 0.5)), none=dict(at="chest", grip=(0.5, 0.5)),
                     psychic=dict(at="side", grip=(0.5, 0.5)))

HELM = W("Cubone's mother's skull, worn as a helmet: the dome over the cranium, the eye holes at the eyes, the snout over the brow.",
         ("headW", 1.12), "eyes", (0.5, 0.5), tilt=1, dir=1,
         hat=dict(at="crown", grip=(0.5, 0.95), spin=30))

WEAR = {
    "cubone_skull": HELM,
    "charizard_skull": dict(HELM, what="The same skull, scorched Charizard-orange: a helmet, dome on the cranium, eye holes at the eyes."),
    "head_shell": W("The rock crown of an Onix's head: a stone cap over the top of the skull.",
                    ("headW", 1.15), "brow", (0.5, 0.9), tilt=1, dir=1, hat=dict(at="crown", grip=(0.5, 1.0))),
    "arbok_venom": W("Arbok's hood pattern, the warning face: worn flat on the chest like war paint; nothing to see from behind.",
                     ("chestW", 0.9), "chest", (0.5, 0.5), front=1, hat=dict(at="belly", grip=(0.5, 0.5))),
    "togepi_shell": W("Togepi's eggshell: the owner wears it upside down as an eggshell cap, the jagged rim down over the brow.",
                      ("headW", 1.15), "brow", (0.5, 0.15), spin=180, tilt=1, wear_as=HEAD,
                      hat=dict(at="crown", grip=(0.5, 0.05), spin=180)),
    "pupitar_shell": W("The spiked rock top of a Pupitar: a crested helmet.",
                       ("headW", 1.2), "brow", (0.5, 0.8), tilt=1, dir=1, hat=dict(at="crown", grip=(0.5, 1.0))),
    "lotad_lily": W("Lotad's lily pad: a wide leaf hat, carried flat on the crown as Lotad carries it.",
                    ("headW", 1.5), "crown", (0.5, 0.7), tilt=1, dir=1, hat=dict(at="crown", grip=(0.5, 0.85))),
    "swellow_tail": W("Swellow's forked tail feathers: fixed at the tail's base and streaming back; on a tailless wearer, at the small of the back.",
                      ("bodyH", 0.55), "tail", (0.1, 0.95), dir=1, behind=1, fallback="lowback"),
    "kirlia_antenna": W("Kirlia's two red hair horns: they stand up from the sides of the crown.",
                        ("headW", 0.9), "crown", (0.5, 1.0), tilt=1, pair=1, yaw_profile=40),
    "breloom_cap": W("Breloom's mushroom cap: a wide cap worn on the crown at a slant, like a beret.",
                     ("headW", 1.3), "crown", (0.5, 0.8), tilt=1, dir=1, spin=-30, hat=dict(at="crown", grip=(0.5, 0.9), spin=-25)),
    "hariyama_pants": W("Hariyama's belt and sumo wrap: the belt at the waist; a wearer with no waist wears it low on the body.",
                        ("waistW", 1.1), "waist", (0.5, 0.35), dir=1, fallback="belly"),
    "sableye_eyes": W("Sableye's gem eyes: set over the wearer's own eyes, or where eyes would be on an eyeless face; nothing from behind.",
                      ("headW", 0.6), "eyes", (0.5, 0.5), tilt=1, front=1, pair=1, yaw_profile=45),
    "roselia_rose": W("A Roselia's rose on its stem: held in a hand by the stem, carried in the mouth by a wearer without hands, tucked behind the ear by one with neither.",
                      ("headW", 0.55), "hand", (0.5, 1.0), dir=1, modes=dict(
                          TOOL((0.5, 1.0), mouth_grip=(0.5, 1.0), mouth_spin=80, lean_spin=0),
                          none=dict(at="ear", grip=(0.5, 1.0), spin=25), paw=dict(at="hand", grip=(0.5, 1.0)),
                          psychic=dict(at="side", grip=(0.5, 1.0)))),
    "sharpedo_skin": W("Sharpedo's dorsal fin: a fin crest standing on the crown.",
                       ("headW", 0.6), "crown", (0.5, 1.0), tilt=1, dir=1, hat=dict(at="crown", grip=(0.5, 1.0))),
    "flygon_eyes": W("Flygon's red goggle eyes: over the wearer's eyes, like flight goggles; nothing from behind.",
                     ("headW", 0.7), "eyes", (0.5, 0.5), tilt=1, front=1, pair=1, yaw_profile=45),
    "duskull_mask": W("Duskull's skull mask: a face mask, its one eye hole at the eyes; nothing from behind.",
                      ("headW", 1.0), "eyes", (0.5, 0.4), tilt=1, dir=1, front=1),
    "metagross_cross": W("Metagross's steel X: strapped over the face, its centre between the eyes; nothing from behind.",
                         ("headW", 0.7), "eyes", (0.5, 0.5), tilt=1, front=1),
    "bastiodon_shield": W("Bastiodon's wall of a face: a shield plate worn over the face; nothing from behind.",
                          ("headW", 1.25), "face", (0.5, 0.45), tilt=1, dir=1, front=1),
    "skuntank_oil": W("Skuntank's tail plume, the one it curls over its own head: it drapes over the crown from behind.",
                      ("headW", 1.4), "crown", (0.5, 0.75), dir=1, behind=1, hat=dict(at="crown", grip=(0.5, 0.8))),
    "scyther_wings": W("Scyther's wings: spread from the upper back, behind the wearer when it faces you.",
                       ("chestW", 1.6), "back", (0.5, 0.6), behind=1, pair=1, back=dict(fit=("backW", 1.6), at="back", grip=(0.5, 0.6))),
    "lapras_shell": W("Lapras's shell: strapped on the back, rising over the shoulders; from behind it covers the back.",
                      ("chestW", 1.1), "back", (0.5, 0.75), dir=1, behind=1, back=dict(fit=("backW", 1.05), at="back", grip=(0.5, 0.5))),
    "mareep_wool": W("Mareep's fleece: a wool coat wrapped round the torso.",
                     ("chestW", 1.1), "chest", (0.5, 0.45), back=dict(fit=("backW", 1.1), at="back", grip=(0.5, 0.5)),
                     hat=dict(at="belly", grip=(0.5, 0.5))),
    "sneasel_feather": W("Sneasel's ear feather: one pink plume from the side of the head, sweeping up.",
                         ("headW", 0.55), "ear", (0.3, 1.0), tilt=1, dir=1, hat=dict(at="ear", grip=(0.3, 1.0))),
    "magcargo_shell": W("Magcargo's lava shell: carried on the back like Magcargo's, showing over the shoulders from the front.",
                        ("chestW", 1.0), "back", (0.5, 0.8), dir=1, behind=1, back=dict(fit=("backW", 1.0), at="back", grip=(0.5, 0.5))),
    "kabutops_cleavers": W("Kabutops's scythe forearms: one blade strapped to each hand; with nothing to strap them to, they cross on the chest.",
                           ("bodyH", 0.3), "hands", (0.5, 0.5), pair=1, modes=PAIR_ON_HANDS),
    "pinsir_horns": W("Pinsir's pincer horns: they rise from the top of the head, roots at the crown.",
                      ("headW", 0.95), "crown", (0.5, 1.0), tilt=1, pair=1, yaw_profile=35, hat=dict(at="crown", grip=(0.5, 1.0))),
    "beedrill_stinger": W("Beedrill's forearm stingers: one on each hand, point down; carried at the chest without hands.",
                          ("bodyH", 0.2), "hands", (0.5, 0.15), pair=1, modes=PAIR_ON_HANDS),
    "pidgeot_feathers": W("Pidgeot's head crest: long feathers rooted at the crown and streaming back.",
                          ("headW", 1.3), "crown", (0.1, 0.85), tilt=1, dir=1, hat=dict(at="crown", grip=(0.1, 0.9))),
    "predator_teeth": W("Feraligatr's jaws: a set of teeth worn over the mouth.",
                        ("headW", 0.8), "mouth", (0.5, 0.3), tilt=1, dir=1),
    "sandslash_claws": W("A Sandslash forepaw's claws: worn on the near hand; held against the chest by a wearer without hands.",
                         ("bodyH", 0.22), "hand", (0.5, 0.5), dir=1, modes=dict(
                             TOOL((0.5, 0.5), mouth_grip=(0.5, 0.5)), paw=dict(at="hand", grip=(0.5, 0.5)),
                             mouth=dict(at="chest", grip=(0.5, 0.5)), none=dict(at="chest", grip=(0.5, 0.5)))),
    "drill_horn": W("Rhydon's drill horn: a horn on the brow, pointing the way the wearer faces.",
                    ("headW", 0.6), "brow", (0.85, 0.7), tilt=1, dir=1, hat=dict(at="brow", grip=(0.85, 0.7))),
    "bayleef_leaf_blade": W("Bayleef's head leaf: rooted at the crown, sweeping back over the head.",
                            ("headW", 1.4), "crown", (0.15, 0.8), tilt=1, dir=1, hat=dict(at="crown", grip=(0.15, 0.9))),
    "loudred_ears": W("Loudred's speaker ears: one on each side of the head, level with the brow.",
                      ("headW", 1.6), "brow", (0.5, 0.5), tilt=1, pair=1, yaw_profile=40, hat=dict(at="brow", grip=(0.5, 0.5))),
    "seviper_venom": W("Seviper's fangs: two red fangs hanging from the upper jaw; nothing from behind.",
                       ("headW", 0.35), "mouth", (0.5, 0.0), tilt=1, front=1, pair=1),
    "absol_blade": W("Absol's scythe horn: a curved blade rooted at the side of the crown, sweeping back.",
                     ("headW", 1.0), "ear", (0.5, 0.95), tilt=1, dir=1, hat=dict(at="ear", grip=(0.5, 0.95))),
    "empoleon_trident": W("Empoleon's trident crest: three prongs rising from the brow.",
                          ("headW", 0.9), "crown", (0.5, 1.0), tilt=1, pair=1, yaw_profile=30, hat=dict(at="crown", grip=(0.5, 1.0))),
    "mamoswine_tusk": W("Mamoswine's tusks: a pair rooted at the mouth, curving out and down.",
                        ("headW", 1.4), "mouth", (0.5, 0.15), tilt=1, pair=1, yaw_profile=45),
    "octillery_cannon": W("Octillery's mouth cannon: its base at the mouth, the muzzle pointing the way the wearer faces; nothing from behind.",
                          ("headW", 0.5), "mouth", (0.8, 0.5), tilt=1, dir=1, front=1),
    "haxorus_blade": W("Haxorus's tusk blades: a pair rooted at the cheeks beside the mouth, curving out.",
                       ("headW", 1.0), "jaw", (0.5, 0.2), tilt=1, pair=1, yaw_profile=45),
    "tinkaton_hammer": W("Tinkaton's hammer, as big as Tinkaton: held by the handle in a hand; in the mouth by the handle's end without hands; leaning against the body with nothing to hold it; floated by a psychic.",
                         ("bodyH", 0.7), "hand", (0.75, 0.85), dir=1,
                         modes=dict(TOOL((0.75, 0.85), mouth_grip=(0.8, 0.8), mouth_spin=35), paw=dict(at="chest", grip=(0.75, 0.85), spin=-20))),
    "boxing_gloves": W("Hitmonchan's boxing gloves: one on each hand; slung at the chest by a wearer with no hands.",
                       ("bodyH", 0.2), "hands", (0.5, 0.5), pair=1, modes=PAIR_ON_HANDS),
    "sceptile_tail": W("Sceptile's bushy tail: from the tail's base, hanging down and back; at the small of the back on a tailless wearer.",
                       ("bodyH", 0.6), "tail", (0.3, 0.05), dir=1, behind=1, fallback="lowback"),
    "bulbasaur_bulb": W("Bulbasaur's bulb: planted on the back, its tip showing over the shoulders from the front.",
                        ("chestW", 0.9), "back", (0.5, 0.9), dir=1, behind=1, back=dict(fit=("backW", 1.0), at="back", grip=(0.5, 0.5))),
    "heracross_shell": W("Heracross's wing case: a shell over the back.",
                         ("chestW", 1.0), "back", (0.5, 0.6), dir=1, behind=1, back=dict(fit=("backW", 1.0), at="back", grip=(0.5, 0.4))),
    "shiftry_bark": W("Shiftry's bark: a plate of bark over the chest.",
                      ("chestW", 0.9), "chest", (0.5, 0.5), dir=1, back=dict(fit=("backW", 0.9), at="back", grip=(0.5, 0.5)),
                      hat=dict(at="belly", grip=(0.5, 0.5))),
    "spoink_pearl": W("Spoink's pearl: balanced on the top of the head.",
                      ("headW", 0.55), "crown", (0.5, 0.95), tilt=1, hat=dict(at="crown", grip=(0.5, 0.95))),
    "shinx_star": W("Shinx's tail star: worn at the side of the head like a star pin.",
                    ("headW", 0.35), "ear", (0.5, 0.5), tilt=1, hat=dict(at="ear", grip=(0.5, 0.5))),
    "shuckle_shell": W("Shuckle's shell: the wearer sits in it; it wraps the body.",
                       ("chestW", 1.1), "chest", (0.5, 0.5), back=dict(fit=("backW", 1.1), at="back", grip=(0.5, 0.5)),
                       hat=dict(at="belly", grip=(0.5, 0.5))),
    "beautifly_proboscis": W("Beautifly's proboscis: curled at the mouth, hanging from it; nothing from behind.",
                             ("headW", 0.45), "mouth", (0.55, 0.0), tilt=1, dir=1, front=1),
    "hypno_pendulum": W("Hypno's pendulum on its chain: held by the chain's end in a hand; from the beak or mouth without hands; hung round the neck with nothing to hold it; floated beside the head by a psychic.",
                        ("bodyH", 0.25), "hand", (0.2, 0.05), dir=1,
                        modes=dict(TOOL((0.2, 0.05), mouth_grip=(0.2, 0.05)), none=dict(at="neck", grip=(0.2, 0.05)),
                                   paw=dict(at="hand", grip=(0.2, 0.05)), psychic=dict(at="side", grip=(0.5, 0.5)))),
    "sunflora_petals": W("Sunflora's petals: a ring round the face so the wearer's face is the flower's; behind the head from the front, over it from behind.",
                         ("headW", 1.7), "face", (0.5, 0.5), tilt=1, behind=1, back=dict(fit=("headW", 1.7), at="face", grip=(0.5, 0.5))),
    "shedinja_shell": W("Shedinja's two wing shards: on the upper back, between the shoulders.",
                        ("chestW", 1.0), "back", (0.5, 0.5), behind=1, pair=1, back=dict(fit=("backW", 1.0), at="back", grip=(0.5, 0.5))),
}
