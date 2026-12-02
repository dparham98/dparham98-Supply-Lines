# HUD extras

Asked for on 2026-12-01: "Do it all, then I will review which ones I like or not after". These are the parts of the
round 3 HUD report not built by items 1 to 7 (`docs/HUD_CONSOLE.md` and the docs it links). Each is its own commit, so
any of them can be dropped after the play-test. `tests/hud_extras_test.gd` (headless) checks them, a function each.

## 1. The side plaque

The housing plaque at the top right, beside the storage panel (`HousingPanel`, docs/HUD_CONSOLE.md), becomes the side
plaque: figures for your whole side, whatever is selected.
- **Knights:** housing as before, then the side's **Arms** and **Mail** levels.
- **Cyborgs:** their **net energy** in place of housing, then **Infantry** and **Vehicle** Weapons and Armour levels,
  each pair after a small infantry or tank picture.
  - Net energy is what every Generator and Hydro Dam of your side banks now, a second ("+16.0 E/s"; "0 E/s" when
    nothing burns). Each Depot's panel still shows its own.
- **Levels** are a sword (Weapons) and a shield (Armour), each with its level as I, II or III, or a dim "–" before
  the first (`Upgrades.level`, docs/UPGRADES.md).
- **The hint** says what each figure is: the housing rules or where the energy comes from, then each line's level
  out of 3 and where it is researched (Forge or Foundry).
- It is hidden while spectating. Before, a Cyborg side had no plaque.
- New icons: `assets/ui/icons/weapons.svg` and `armour.svg`.

**Code:** `update_housing`, `update_side_tiers` and `update_net_energy` in `scripts/gameplay/skirmish_hud.gd`; the
`Energy`, `Infantry` and `Vehicles` rows are saved nodes under `HousingPanel/Row` in `scenes/ui/skirmish_hud.tscn`.

**Checks:** the Cyborgs' plaque shows no housing, "0 E/s", then a Generator's rate; levels read "–" until researched,
then II, –, –, I for Infantry Weapons II and Vehicle Armour I; the hint names the Foundry; a spectator sees none. The
Knights' plaque shows housing, Arms I and Mail III, no energy and no vehicle line, and a hint naming the Forge.
`playtest_fixes_nov29_test` now expects the plaque to stay, with energy in place of housing, for a side with no Keep.

## 2. Hub pills: coal and trucks

The hub pills at the top left (`HubRibbon`, docs/HUD_READOUTS.md) warn of two more things.
- **Short of Coal:** a red coal lump after a hub's figure while something it pays for is short of Coal:
  - a Generator assigned to it waits for coal fuel, or for coal the Depot keeps for vehicles;
  - a Stoke Brazier it pays for has no Coal to burn;
  - a queue it pays for (its own included) waits for Coal.

  The hint says which ("Short of Coal: 2 Generators waiting for coal, 1 brazier unlit"). The lump goes once the coal
  is back.
- **Deployed Cargo trucks:** each deployed Cargo truck gets a pill after the Hearth-Wains, with how full its hold is
  and "deployed" in the hint. A click selects it, a double click goes there. Packed, it has no pill. Trains and
  Depot trucks have none.

**Code:** `player_hubs`, `hub_pill` and `coal_shortage` in `scripts/gameplay/skirmish_hud.gd`; the optional `badge`
(drawn in `badge_tint`) in `scripts/ui/pill_row.gd`.

**Checks:** a Depot with coal has no lump; with its Generator set to Coal and no coal, its pill has the lump, is wider
and its hint says "1 Generator waiting for coal"; with coal back the lump goes. A packed truck has no pill; deployed it
is the last hub, its hint says "deployed", and clicking its pill selects it.

## 3. Badges: Detected, Stoked and Overclocked

The map overlay (`MapOverlay`, docs/HUD_READOUTS.md) shows three more states.
- **Detected:** an eye after a unit's other badges while it is camouflaged and a detector sees through it
  (`Detection.detected`, docs/MINES.md).
  - Red over your unit: within another side's Depot, Keep, Drone or Warhound range, so the camouflage hides it from
    no one there.
  - Teal over another side's unit: within one of your detectors, so you see it although it is camouflaged.
- **Stoked:** an orange flame beside your production building's bars while its Stoke Brazier burns; red while it is
  on with no Coal to burn (the building works at 1x).
- **Overclocked:** a cyan double chevron beside your production building's bars while it works above 1x power; red
  while its Depot can't pay for the extra power.
- Both building marks sit with its other marks (exit blocked, under attack), so they show when its bars do or while
  they are the building's only marks. The icons are `eye.svg`, `flame.svg` and the existing `speed.svg`.

**Code:** `Detection.detected` in `scripts/combat/detection.gd`; `add_badges` and `add_work_marks` in
`scripts/ui/map_overlay.gd`; the `flame` and `speed` icons in `MapOverlay`'s `icons` in `scenes/ui/skirmish_hud.tscn`.

**Checks:** your camouflaged unit has no eye out of the enemy's reach, a red eye beside an enemy Drone, none with the
Drone gone or the camouflage over; an enemy camouflaged unit beside your Depot has a teal eye. An idle Barracks has
no marks; stoked at 2x it has an orange flame and cyan chevrons; with no Coal and no energy both are red.

## 4. The queue: status pills and a line per building

The production queue in the Context bay (`Production/Queue`, docs/PRODUCTION_QUEUE.md) already counts down the head
job ("40% · 3 s left"). Two additions:
- **Status pills:** up to two small pills after the queue's slots, one over the other, say how the head job goes:
  - "Exit blocked" (amber): a finished unit waits for a free cell;
  - "No Coal" (red): the Stoke Brazier is on with nothing to burn, so it works at 1x; or "Stoked 1.6×" (orange)
    while it burns;
  - "2× power" (cyan) while it works above 1x power; "No energy" (red) while its Depot can't pay for that.

  The hint over a pill says it in full. The brazier's words left the progress line ("· Brazier lit"), as the pill
  says it; a research building's line keeps them.
- **A line per building:** with several of your buildings of one type selected, the queue gives way to a line for
  each (`Context/Rows`, up to four), the one the card shows first and edged gold. Each line has the head job's
  picture and progress, its time left ("3 s"), "Waiting" or "Idle", a small picture for each job behind it, dashed
  free places, and its marks as coloured words. The hint gives its state in full; a click selects that building alone,
  a double click also goes there. Orders from the card still go to the least busy one.

**Code:** `work_status`, `show_rows`, `select_row` and `select_only` (now also behind `select_hub`) in
`scripts/gameplay/skirmish_hud.gd`; the status pills in `scripts/ui/queue_strip.gd`; the new
`scripts/ui/queue_rows.gd` on the saved `Context/Rows` node in `scenes/ui/skirmish_hud.tscn`.

**Checks:** a Barracks at 2x shows one cyan "2× power" pill, and the queue with its pills fits the 262 px bay; with
its brazier starved, "No Coal" comes first. One Barracks shows no lines. Two selected: lines in place of the queue,
the shown one first, counting down with its marks; the other "Idle". The console stays 272 tall. Clicking the second
line selects that Barracks alone, and the lines go.

## 5. The portrait's caption: count and crest

A dark strip across the foot of the big portrait (`Ornament/Caption`, docs/UNIT_PORTRAITS.md) names the outlined unit.
- **Count:** "Deforester ×4" when four of its type are selected. The type pills over the group's portraits still
  show every type's count; the caption is the one the card's commands are for.
- **Crest:** a sword and a shield with the unit's weapons and armour levels (I to III, a dim "–" for none), as on
  the side plaque, while it has any upgrade (`Upgrades.attack_level`, `armour_level`).
- **When:** for a unit with a portrait, when more of its type are selected or it has an upgrade; a single unit
  with none shows the portrait alone. Never for a building. Another side's unit shows its own side's levels.
- **The hint** says how many of the type are selected and names the upgrades (`Upgrades.summary`).

**Code:** `update_caption` in `scripts/gameplay/skirmish_hud.gd`, called after `update_portrait`; the saved
`Caption` node and its `portrait_caption` style in `scenes/ui/skirmish_hud.tscn`.

**Checks:** with Infantry Weapons II researched, one Cyborg infantry unit shows its name, II and –, and a hint
naming the upgrade; two of its type show "×2"; the console stays 272 tall; a Depot shows no caption. Before any
research, one Knights unit shows none, and two show the count without levels.

## 6. Ultrawide end-plates: not built

The idea was painted plates in the black bars either side of the 16:9 picture on a wider screen. Godot 4.7 has no
way to draw there: Godot 3's `RenderingServer.black_bars_set_images` is gone, and with the stretch aspect `keep` the
engine clears the bars itself. Plates would need the `expand` aspect and the whole HUD rebuilt to stay in a centred
16:9 frame (every top-level panel, edge panning, the selection box and the minimap's sums), a much larger change
than the rest. Left for a separate decision.

## 7. Text that fits

The selection column's Details end in an ellipsis when too long (docs/HUD_CONSOLE.md), with the whole text as the
hint. Every building plan and finished building on both sides' maps, and their units, were checked; these were cut:
- **The Keep, Chapterhouse and Forge plans** (Wood and Iron): each material took two lines. Now one line a material
  ("Wood on site 0/50 · built 0/50"), and the "Energy 0/0" line is left out when a building costs no energy.
- **The Farm:** shortened to "A field units can cross. Its Farmer carries grapes to a Keep or pitched Hearth-Wain
  in range; with neither, it lies dormant, and an enemy ground unit on it stops it. A Grail Sentinel beside it
  refills mana, a Food off each payout."

**Checks:** `details_fit` in `hud_extras_test`: the three plans and a Farm show their Details whole, with no hint, and
the plans have a line a material and no energy line. `hud_console_test` now checks the Farm fits and, with a text
three times as long, the ellipsis and hint inside the 272 console.

## Play-test

1. **The side plaque:** play once as each side. The Cyborgs see their energy rise as Generators start; both sides see
   a level appear after a Foundry or Forge research.
2. **Hub pills:** set a Generator to Coal with none in its Depot: a red lump on the Depot's pill, gone when coal
   arrives. Deploy a Cargo truck: it gets a pill; pack it and the pill goes.
3. **Badges:** as the Knights, take camouflaged Warhounds into forest near an enemy Depot or Drone: a red eye. Stoke
   a Brazier (flame) and, as the Cyborgs, raise a Barracks' power (chevrons).
4. **The queue:** raise a Barracks' power and queue units: a "2× power" pill after the queue. Box-select three
   Barracks with different queues: a line each; click one to select it alone.
5. **The caption:** select a group of one type: its count across the portrait's foot. Research a weapons or armour
   level: the crest appears, even for one unit.
7. **Text that fits:** as the Knights, plan a Forge and select the plan, and select a Farm: no "…" at the end.
