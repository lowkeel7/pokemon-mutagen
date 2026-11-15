# Species items (SG-09): draft

Status: **draft for review; slices 1 to 4 built 2026-11-09** (RELICS option, the worn-part field, the bag
flow, the ability hook, the overlay sprite placed by anchor; all 24 ability parts as data rows with art
cut by `tools/relics/cut.py`; wild donors drop their part; the type a part lends while worn, with the
player's pick when the Pokémon has a third type of its own; the 17 move-family parts on two move flags
of ours; `src/relic.c`, the parts' page [relics.md](../relics.md)). Decided: about 6 effect templates;
each item is a data row.

## Two rules every slice keeps (owner, 2026-11-09)
- **Reversible by construction** ("Toffoli", nothing destroyed). Every Mutagen action on a Pokémon has
  an exact inverse, so an undo is always one action away and no information is lost: a part writes
  nothing to the Pokémon but its own index, its ability, its type, the move family it strengthens and
  the stat it raises are *read while worn*, so taking it off restores the Pokémon exactly; the part returns to the bag; no
  part is ever used up.
  A third type a part lends is never written over the Pokémon's own: it shows while worn and the own
  one comes back after (the one bit the choice needs records the player's pick, not a type). Where a
  mechanic cannot be inverted in place (evolution), the inverse is a later feature (DP-10 devolution),
  never a silent loss.
- **The ceiling of memory and speed.** ROM: a row is 12 bytes, a part's art is its donor's pixels
  smol-compressed (about 0.5 KB; the 24 parts take 13 KB of art), the palette is the donor's, which
  the ROM holds anyway (none is stored twice, not for the bag icons either). RAM: four bytes of EWRAM
  for the battle's overlays; the Pokémon pays its 6 bits. VRAM: 512 bytes per part on screen (the
  view that is not shown stays in ROM), one palette per kind of part. CPU: placing a part reads the
  wearer's frame once, two pixels a step and one test for a blank byte (about 2,000 steps), at
  send-out; each frame after that the overlay copies five fields from the wearer's sprite; reading
  the worn part costs one `GetMonData`, and nothing at all with RELICS off. In battle the part is
  cached in one byte per battler as its types are filled, so the damage, critical-hit and move-end
  paths read a byte, and with nothing worn do one test; the two move flags sit in spare bits.

## The idea: hold one way, use another
Every species part has two sides:
- **Hold**: one template effect (below), active while held.
- **Use** (consumed): grafts the donor species' type onto the target as its **third type**
  (SG-01/SG-04). That's the Mutagen theme in one rule, and it costs no per-item code. Only works
  with the THIRD TYPE option on; otherwise "Use" is greyed out.

Where they come from: HnS's **WildMonDropItems** option (`tx_Features_WildMonDropItems`) already
drops held items from wild Pokémon, so each part drops from its donor species. Donors that aren't
obtainable in HnS (Gen 4+: Haxorus, Tinkaton, Hoopa, Torterra…) sell at the Rocket black market
(DP-18/19) instead. Poached parts (tusks, antennae) are black-market only.

## Templates
| Code | Hold effect | Engine hook |
|---|---|---|
| ABIL | grants an ability (replaces the holder's while held) | one new hook where the battler's ability is resolved; build first |
| FAM | a move family ×1.2 (punch, slash, stab, bite, sound, wind, ballistic, blunt) | `CalcMoveBasePowerAfterModifiers`, after the hold effects, from the battler's cached part; riders in `CalcCritChanceStage` and the move's end (built) |
| SPEC | big boost for its own species line only (like Thick Club) | `GetAttackerItemsModifier` / defender equivalent |
| STAT | a stat ×1.2 for a wearer of the part's type (Shuckle: both defenses ×1.1, any wearer) | `CalcAttackStat` / `CalcDefenseStat` (battle_util.c) and `GetBattlerTotalSpeedStat` (battle_main.c), after the hold effects, from the battler's cached part (built) |
| EVO | evolves or changes form (held at a level, or used) | evolution / form-change tables |
| ING | crafting ingredient only (DP-07) | crafting recipe table |
| MISC | a one-off effect, written by hand | per item; keep these few |

Move flags, built (`include/move.h`, spare bits): `stabbingMove` on 19 moves (horns, drills, stings,
needles, spears, jabs, pecks) and `bluntMove` on 26 (hammers, clubs, slams, head and tail blows,
Pound); blunt counts the punches too. Every non-ING item is also an ingredient.

## The items
| # | Item | Donor (use → type) | Hold | Effect |
|---|---|---|---|---|
| 1 | Cubone Skull | Cubone (Ground) | SPEC | Cubone/Marowak Defense ×1.5. ❓ "Charizard skull" variant: a Fire-type skull for the evolution-cross story |
| 2 | Kabutops Cleavers | Kabutops (Rock) | FAM | slash ×1.2 |
| 3 | Pinsir Horns | Pinsir (Bug) | FAM | stab ×1.2 |
| 4 | Brick | — | EVO | Eevee → ghost Eeveelution (DP-11; needs art) |
| 5 | Shell Core (Cloyster/Clamperl) | Cloyster (Water) | ING | spirit-core ingredient (DP-09) |
| 6 | Starmie Gem | Starmie (Psychic) | FAM | consumed: first Water or Psychic move ×1.3 |
| 7 | Boxing Gloves | Hitmonchan (Fighting) | EVO | Tyrogue holding it at Lv 20 → Hitmonchan; otherwise punch ×1.1 |
| 8 | Victreebel Nectar | Victreebel (Grass) | MISC | consumed: heals ¼ HP below half HP |
| 9 | Empty Bottle | — | ING | container: bottle + nectar / venom / spirit = a vial |
| 10 | Beedrill Stinger | Beedrill (Poison) | FAM | stab ×1.2; stab hits 10% poison |
| 11 | Feathers | birds (Flying) | FAM | wind ×1.2 |
| 12 | Predator Teeth (shark/croc) | Sharpedo, Feraligatr (Water) | FAM | bite ×1.2 |
| 13 | Sceptile Tail | Sceptile (Grass) | STAT | Speed ×1.2 for Grass holders |
| 14 | Beautifly Proboscis | Beautifly (Bug) | MISC | draining moves heal 30% more (Big Root clone). **Built** (slice 6) |
| 15 | Bulbasaur Bulb | Bulbasaur (Grass) | STAT | Sp. Def ×1.2 for Grass holders |
| 16 | Arbok Venom | Arbok (Poison) | ABIL | Poison Touch |
| 17 | Sandslash Claws | Sandslash (Ground) | FAM | slash ×1.1 and +1 crit stage |
| 18 | Ninetales Spirit Drop | Ninetales (Fire) | ING | spirit-core ingredient |
| 19 | Diglett Ore | Dugtrio (Ground) | ING | metal for crafting |
| 20 | Alakazam Spoons | Alakazam (Psychic) | SPEC | Abra line Sp. Atk ×1.5 (Twisted Spoon stays for everyone) |
| 21 | Magnemite Core | Magnemite (Electric) | ING | spirit-core ingredient |
| 22 | Leek (exists) | Farfetch'd (Normal) | FAM | adds slash ×1.2 to the existing crit effect; option: its slash moves become Grass |
| 23 | Head Shell (Onix/Aron/Cranidos) | Onix (Rock) | ABIL | Rock Head |
| 24 | Hypno Pendulum | Hypno (Psychic) | MISC | sleep moves' accuracy ×1.2. **Built** (slice 6) |
| 25 | Drill Horn | Rhydon (Ground) | FAM | stab ×1.2; Drill Run +1 crit |
| 26 | Dragonite Antenna (poached) | Dragonite (Dragon) | ING | black market only; high sell price |
| 27 | Bayleef Leaf Blade | Bayleef (Grass) | FAM | slash ×1.2 |
| 28 | Togepi Shell | Togepi (Fairy) | ABIL | Serene Grace ❓ (strong; maybe Super Luck) |
| 29 | Sudowoodo Berry | Sudowoodo (Rock) | MISC | consumed: when hit by a Water move, Defense +2 |
| 30 | Heracross Shell | Heracross (Bug) | STAT | Defense ×1.2 for Bug holders |
| 31 | Donphan Tusk (poached) | Donphan (Ground) | FAM | stab ×1.2; black market only |
| 32 | Smeargle Paint | Smeargle (Normal) | MISC | use: teach the target any one move (consumed) |
| 33 | Pupitar Shell | Pupitar (Rock) | ABIL | Shed Skin |
| 34 | Lotad Lily | Lotad (Water) | ABIL | Rain Dish |
| 35 | Shiftry Bark | Shiftry (Grass) | STAT | Defense ×1.2 for Grass holders |
| 36 | Swellow Tail | Swellow (Flying) | ABIL | Guts ❓ |
| 37 | Kirlia Antenna | Kirlia (Psychic) | ABIL | Telepathy |
| 38 | Breloom Cap | Breloom (Grass) | ABIL | Effect Spore |
| 39 | Shedinja Shell | Shedinja (Bug) | MISC | once per battle, survive a hit that isn't super effective with 1 HP (a softer Wonder Guard). **Built** (slice 6) |
| 40 | Loudred Ears | Loudred (Normal) | FAM | sound ×1.2 |
| 41 | Hariyama Belt | Hariyama (Fighting) | ABIL | Thick Fat |
| 42 | Sableye Eyes | Sableye (Dark) | ABIL | Keen Eye |
| 43 | Roselia Rose | Roselia (Grass) | ABIL | Natural Cure |
| 44 | Gulpin Bile | Gulpin (Poison) | ING | bottle + bile = Toxin Vial |
| 45 | Sharpedo Skin | Sharpedo (Water) | ABIL | Rough Skin |
| 46 | Spoink Pearl | Spoink (Psychic) | STAT | Sp. Atk ×1.2 for Psychic holders |
| 47 | Compound Eyes (Flygon/Claydol) | Flygon (Ground) | ABIL | Compound Eyes |
| 48 | Cacnea Spikes | Cacnea (Grass) | MISC | consumed on switch-in: one layer of Spikes on the foe's side |
| 49 | Snake Venom | Seviper (Poison) | FAM | bite ×1.1; bite hits 10% poison |
| 50 | Duskull Mask | Duskull (Ghost) | ABIL | Infiltrator; the Skulls' story item (DP-14) |
| 51 | Absol Blade | Absol (Dark) | FAM | slash ×1.1 and +1 crit stage |
| 52 | Heart Scale (exists) | Luvdisc (Water) | — | unchanged (move relearner currency) |
| 53 | Metagross Cross | Metagross (Steel) | ABIL | Clear Body |
| 54 | Torterra Wood | Torterra (Grass) | ING | homestead building material (DP-08) |
| 55 | Empoleon Trident | Empoleon (Water) | FAM | stab ×1.2 |
| 56 | Shinx Star | Shinx (Electric) | STAT | Speed ×1.2 for Electric holders |
| 57 | Bastiodon Shield | Bastiodon (Rock) | ABIL | Sturdy |
| 58 | Skuntank Oil | Skuntank (Poison) | ABIL | Stench |
| 59 | Mamoswine Tusk (poached) | Mamoswine (Ice) | FAM | stab ×1.2; black market only |
| 60 | Dragon Flame | Charmander (Fire → Draco Fire) | EVO | use: Draco Fire third type (needs TYPE ROOTS = FULL); story hook for "the flame goes out" crosses |
| 61 | Spirit Tether | Gengar (Ghost) | EVO | ghost forms (Clefable → Gengar-like); needs art ❓ |
| 62 | Scyther Wings | Scyther (Bug) | ABIL | Technician |
| 63 | Lapras Shell | Lapras (Water) | ABIL | Shell Armor |
| 64 | Mareep Wool | Mareep (Electric) | ABIL | Static; also cloth for wearables (DP-12) |
| 65 | Sunflora Seeds | Sunflora (Grass) | MISC | heals 1/16 per turn in sun. **Built** (slice 6) as SUNFLORA PETALS: the sprite has no seeds ❓ |
| 66 | Shuckle Shell | Shuckle (Bug) | STAT | Defense and Sp. Def ×1.1 for any holder |
| 67 | Sneasel Feather | Sneasel (Dark) | ABIL | Pickpocket |
| 68 | Magcargo Shell | Magcargo (Fire) | ABIL | Flame Body |
| 69 | Octillery Cannon | Octillery (Water) | FAM | ballistic ×1.2 |
| 70 | Beast Masks (Entei/Suicune/Raikou) | the beasts | — | cosmetic wearables (DP-12) ❓ |
| 71 | Tropius Bananas | Tropius (Grass) | MISC | consumed: heals ¼ HP below half HP |
| 72 | Spiritomb Spirit | Spiritomb (Ghost → Spirit) | EVO | use: Spirit third type (FULL); possession story (DP-09) |
| 73 | Haxorus Blade | Haxorus (Dragon) | FAM | slash ×1.2 |
| 74 | Tinkaton Hammer | Tinkaton (Fairy) | FAM | blunt ×1.2 |
| 75 | Hoopa Hoop | Hoopa (Psychic) | MISC | key item: story warps (DP-14) |

## Crafted
| Item | Recipe | Effect |
|---|---|---|
| Axe of Hax | Haxorus Blade + Tinkaton Hammer | slash and blunt ×1.2 |
| Fortified Leaf Blade | Bayleef Leaf Blade + Absol Blade | slash ×1.3; Grass slash moves +1 crit |
| Venom / Toxin / Spirit Vial | Empty Bottle + venom / bile / spirit drop | use: badly poison / Septic-coat a move / spirit third type ❓ |

## Built: the 24 ability parts (slice 2, 2026-11-09)
What each part shows is a cut of the donor's own sprite, placed by an anchor (`src/relic.c`): HEAD
sits on the head line, FACE over the face, BODY around the middle, BACK at the shoulders and behind
the Pokémon when it faces you. The table and both views of every part: [relics.md](../relics.md).

| Part | Donor | Worn | What shows | Where |
|---|---|---|---|---|
| CUBONE SKULL | Cubone | Rock Head | the skull | head |
| CHARIZARD SKULL | Cubone, in Charizard's colours | Solar Power ❓ (Charizard's hidden ability; Rock Head is taken twice already) | the skull, orange | head |
| HEAD SHELL | Onix | Rock Head | the rock crest of the head | head |
| ARBOK VENOM | Arbok | Poison Touch | the hood's marking | face |
| TOGEPI SHELL | Togepi | Serene Grace | the shell | body |
| PUPITAR SHELL | Pupitar | Shed Skin | the spiked crest | head |
| LOTAD LILY | Lotad | Rain Dish | the lily pad | head |
| SWELLOW TAIL | Swellow | Guts | the tail feathers | back |
| KIRLIA ANTENNA | Kirlia | Telepathy | the two horns | head |
| BRELOOM CAP | Breloom | Effect Spore | the cap | head |
| HARIYAMA PANTS | Hariyama | Thick Fat | the wrap and belt (the owner's word is pants) | body, low |
| SABLEYE EYES | Sableye | Keen Eye | the gem eyes | face |
| ROSELIA ROSE | Roselia | Natural Cure | one rose | head |
| SHARPEDO SKIN | Sharpedo | Rough Skin | the dorsal fin | head |
| FLYGON EYES | Flygon | Compound Eyes | the eye covers, one eye mirrored into two | face |
| DUSKULL MASK | Duskull | Infiltrator | the mask, the eye hole open | face |
| METAGROSS CROSS | Metagross | Clear Body | the steel X | face |
| BASTIODON SHIELD | Bastiodon | Sturdy | the face shield | face |
| SKUNTANK OIL | Skuntank | Stench | the striped tail fur | head |
| SCYTHER WINGS | Scyther | Technician | one wing mirrored into two, crossed at the root | back |
| LAPRAS SHELL | Lapras | Shell Armor | the shell | back |
| MAREEP WOOL | Mareep | Static | the wool | body |
| SNEASEL FEATHER | Sneasel | Pickpocket | the ear feather | head |
| MAGCARGO SHELL | Magcargo | Flame Body | the rock shell | back |

Source: a wild Pokémon of the donor species drops its part one time in four when it faints (RELICS
on); CHEAT SHELF → ALL sells them; the sandbox bag starts with one of each. Parts whose donors are not
wild in Johto and Kanto (Charizard, Bastiodon, Skuntank, Metagross…) wait for the black market
(DP-18/19). A new part is one row and one cut (`tools/relics/cut.py`, the repo's items rule).

## Built: the 17 move-family parts (slice 4, 2026-11-09)
Each is a cut of the donor's own sprite, like the ability parts; the row says the family and the boost
(`FAM(SLASH, 2)` is slash moves ×1.2), a rider what else those moves do. The boost multiplies the base
power after the held item's (a Punching Glove and the gloves stack). Owner's rows not in this slice:
**Donphan Tusk** (its GBA sprite shows two white flecks for tusks; the part waits for the black market
and a better source), **Starmie Gem** (consumed on use: against the reversible rule; rethink it as an
effect that holds while worn), **Leek** (an existing item; its extra slash boost is not done).

| Part | Donor | Worn | What shows | Where |
|---|---|---|---|---|
| KABUTOPS CLEAVERS | Kabutops | slash ×1.2 | both cleavers, raised (cut from the back sprite, where one is raised) | back |
| PINSIR HORNS | Pinsir | stab ×1.2 | the two horns (one, mirrored) | head |
| BEEDRILL STINGER | Beedrill | stab ×1.2; a stab that hits poisons 1 in 10 | the two arm stingers | body |
| PIDGEOT FEATHERS | Pidgeot | wind ×1.2 | the head crest | head |
| PREDATOR TEETH | Feraligatr | bite ×1.2 | the jaws | face |
| SANDSLASH CLAWS | Sandslash | slash ×1.1, +1 critical-hit stage | the claws | body |
| DRILL HORN | Rhydon | stab ×1.2 | the horn | face |
| BAYLEEF LEAF BLADE | Bayleef | slash ×1.2 | the head leaf | head |
| LOUDRED EARS | Loudred | sound ×1.2 | the speaker ears | head |
| SEVIPER VENOM | Seviper | bite ×1.1; a bite that hits poisons 1 in 10 | the fangs | face |
| ABSOL BLADE | Absol | slash ×1.1, +1 critical-hit stage | the scythe horn | head |
| EMPOLEON TRIDENT | Empoleon | stab ×1.2 | the three-pronged crest | head |
| MAMOSWINE TUSK (poached) | Mamoswine | stab ×1.2 | the tusks; no wild drop | face |
| OCTILLERY CANNON | Octillery | ballistic ×1.2 | the siphon | face |
| HAXORUS BLADE | Haxorus | slash ×1.2 | the axe tusks | face |
| TINKATON HAMMER | Tinkaton | blunt ×1.2 | the hammer, at half size | back |
| BOXING GLOVES | Hitmonchan | punch ×1.1 | the two gloves | body |

## Built: the 7 stat parts (slice 5, 2026-11-09)
Each is a cut of the donor's own sprite, like the others; the row says the stat and the rise
(`STAT(SPEED, 2)` is Speed ×1.2) and `.typed` asks for a wearer of the part's type, the type it lends,
so with THIRD TYPE on the part itself qualifies any wearer, unless it keeps a third type of its own.
The rise multiplies the stat after the held item's (a Choice Scarf and the tail stack) on the attack,
defence and Speed paths, from the byte cached at send-out. The row's own spare bits hold it: `ability`
needs nine of its sixteen (fewer than 512 abilities; a static assert holds it), so `stat:3` and
`typed:1` sit beside it and the row stays twelve bytes.

| Part | Donor | Worn | What shows | Where |
|---|---|---|---|---|
| SCEPTILE TAIL | Sceptile | Speed ×1.2, a Grass type | the leaf tail (cut from the back sprite, where it is whole) | back |
| BULBASAUR BULB | Bulbasaur | Sp. Def ×1.2, a Grass type | the bulb; from behind, the back sprite's bulb, 32 px of its 34 | back, raised 4 px |
| HERACROSS SHELL | Heracross | Defense ×1.2, a Bug type | the shell of the back (from the back sprite, the arm resting on it blanked) | back |
| SHIFTRY BARK | Shiftry | Defense ×1.2, a Grass type | the trunk; from behind, the dark patch of bark | body |
| SPOINK PEARL | Spoink | Sp. Atk ×1.2, a Psychic type | the pearl (the owner's "ball") | head |
| SHINX STAR | Shinx | Speed ×1.2, an Electric type | the tail's star, small as Shinx wears it (DS art: Shinx has no other) | head |
| SHUCKLE SHELL | Shuckle | Defense and Sp. Def ×1.1, any wearer | the red shell, its holes open | body |

Not in this slice: the SPEC rows (the Cubone Skull as Marowak's club, the Alakazam Spoons), which want
a species test in the row; they wait with the MISC rows.

## Built: the 4 misc parts (slice 6, 2026-11-09)
A misc part does one thing of its own, so its row carries no effect (no ability, family or stat) and
the battle reads the part by its name, `GetBattlerRelic(battler) == RELIC_X` (the byte cached at
send-out), at the one place its effect happens; with nothing worn or RELICS off that is one test. Both
rules hold: nothing is written to the Pokémon, nothing is used up (the shell's once a battle is a bit of
the battle's party state, `relicShellUsed`, gone with the battle), and nothing is stored twice.

| Part | Donor | Worn | What shows | Where |
|---|---|---|---|---|
| BEAUTIFLY PROBOSCIS | Beautifly | HP-stealing moves, Leech Seed, Ingrain and Aqua Ring heal 30% more (`GetDrainedBigRootHp`: Big Root's rule again, the two stack) | the coiled tongue | face, 8 px down |
| HYPNO PENDULUM | Hypno | sleep moves ×1.2 accuracy (`GetTotalAccuracy`, after the held item's) | the coin on its string (the owner's "circle on string"); from behind, hanging straight | body |
| SUNFLORA PETALS | Sunflora | 1/16 of the HP back at the end of each turn in harsh sunlight (a step of the end turn's first block, before Leftovers; Heal Block and a Utility Umbrella stop it) | the ring of petals, the face blanked: behind the wearer's head, so the wearer's face is the flower's | back |
| SHEDINJA SHELL | Shedinja | once a battle, a hit the wearer isn't weak to leaves it 1 HP (`GetAdjustedDamage`, after a held Focus Band or Sash; real hits only, never the AI's sums); "hung on using its SHEDINJA SHELL!", a held Focus Sash left alone | the shell's two wing-shards, from the back sprite: the whole shell is wider than a part's 32-pixel cell | back |

The design's name was SUNFLORA SEEDS; Sunflora's sprite has no seeds, so the part is its petals, the
ring that catches the sun (renaming is the item's name alone: saves keep the index). Not in this slice:
the used-up rows (Victreebel Nectar, Tropius Bananas, Sudowoodo Berry, Cacnea Spikes, Smeargle Paint),
which want a rethink as effects that hold while worn, and the Hoopa Hoop (a key item, DP-14).

## Build order
1. ~~ABIL hook~~ (built) + ~~FAM flags and the FAM rows~~ (built 2026-11-09) + ~~STAT rows~~ (built
   2026-11-09, in the row's spare bits).
2. ~~Third-type USE~~ → ~~the type a part lends while worn~~ (built 2026-11-09: a worn part's donor type
   shows as the third type while THIRD TYPE is on, read, never written; a Pokémon with a third type of its
   own is asked which to show, the pick is one bit, `relicTypeOff`; off comes the part, back comes the own).
   TAKE OFF in the party menu's ITEM submenu takes a worn part off without a second copy in the bag.
3. EVO rows; MISC rows one by one (~~the Proboscis, the Pendulum, the Petals and the Shell~~, built
   2026-11-09; the used-up rows want a rethink as effects that hold while worn first); ING after crafting exists.
4. ~~Icons~~: every part's icon is its own cut, no asset pack needed.

## Owner's notes (2026-11-09)
- **Worn, not held.** Using a part on a Pokémon puts it *on* the Pokémon: the part shows on its
  battle sprite (front and back) and in the summary, and its ABIL effect applies whatever the
  species is. The example: a Cubone Skull worn by any Pokémon draws the skull on its sprite and
  gives it Rock Head, regardless of the Pokémon's type or anything else. The worn part is a
  per-Pokémon field (one index, 6 bits: up to 63 parts), separate from the held item, so a worn
  part and a held item coexist. Using another part asks to swap; the old one goes back to the bag.
- **The third type is the player's choice.** Whenever a source offers a third type (the Mutagen's
  graft, a part's USE, inheritance) and the Pokémon already has one, the game asks which to keep;
  nothing overwrites a third type silently. Breeding (SG-18): when the parents carry different
  third types, the player chooses which one the egg inherits; one parent's type passes down
  unasked. Evolution keeps the third type (it is per-Pokémon data already).
- Build order, revised: (1) the worn-part field and option (MUTAGEN → RELICS OFF (0) / ON), the
  bag "use" flow with the swap prompt, the ABIL hook in `GetMonAbility` (summary and battle read
  it), the sprite overlay (an extra OAM sprite following the battler as the DS shadows do, anchored
  at the top centre of the first frame's drawn pixels, with a per-species override table for the
  odd shapes), and the Cubone Skull as the first part; its art is cut from Cubone's own sprite
  (PROVENANCE row, no new drawing). (2) The other ABIL rows as data. (3) USE → third type with the
  choice prompt. (4) FAM / STAT / EVO / MISC rows. **Done: (1) and (2), 2026-11-09.** The per-species
  override table became a per-part anchor (head, face, body, back) plus a nudge: the frame's shape
  places the part well enough on every wearer tried.
- The owner's full list arrived again on 2026-11-09 with notes: the Charizard skull variant, the
  Kabutops cleavers as a set, "Hariyama pants", Spoink's "ball", "Hypno circle on string", Sceptile's
  "shed tail", Spirit Tether as Gengar's ghost item, Spiritomb's possession; "crafting later" with the
  Axe of Hax and the Fortified Leaf Blade. And two rules for everything: **the ceiling of memory and
  speed**, and **everything reversible, an undo for every action ("Toffoli gates")**; both above.

## Open for review
The ❓ rows; any item you meant differently; whether a worn ABIL part should replace the
holder's ability or add a second one (proposal: replace, which the engine already understands);
the Starmie Gem's effect, now that nothing is consumed; whether "Feathers" meant Pidgeot's crest;
the Sunflora part, which is its petals (SUNFLORA PETALS: the sprite has no seeds), or another name; the
Shedinja shell as its two wing-shards (the whole shell is wider than a part's 32-pixel cell); the
parts' art as a whole, which the owner finds poor (2026-11-09): the page is marked work in progress until
it is redone. The rework runs through the parts fitting room (`tools/relics/fitroom.py`, a phone page):
the owner places and turns each part on every Pokémon, sets each one's body, picks how each part looks
from behind and leaves notes; AI-made art may fill the gaps where the game has no pixels, such as a
back the donor never shows (the owner, 2026-11-10), each piece marked in PROVENANCE.md. Since 2026-11-15
the cuts themselves may be redrawn so the parts look like the donors' own sprites: a drawn view in
`tools/relics/drawn/` takes the place of its cut (cut.py), in the donor's 16 colours by index, with the
donor's outline, shading and light. The Tinkaton hammer was first (the cut had been halved by dropping
every other pixel, a blob).
