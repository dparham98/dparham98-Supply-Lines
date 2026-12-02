# HUD renders

Asked for on 2026-11-19: the HUD's unit and building icons, and the portraits (the Deforester's included), are pictures rendered from the models rather than drawn glyphs or paintings, "for now".

## The tool

`scripts/tools/render_hud_images.gd` makes them. Run it with a window from the project folder, then let Godot import the new images:

```
Godot --path . --script res://scripts/tools/render_hud_images.gd
Godot --headless --path . --import
```

Add ids after `--` to render only those, for example `-- tank depot`.

- For each entry in `ENTRIES`, it loads the gameplay scene and lifts out its `Visuals`.
  - The gameplay script never runs.
  - The model is shown in the player's team paint.
  - Its selection marker, labels and effects (`fx_*` materials, particles) are hidden.
- It lights and shoots the model in a world of its own, three-quarters from the front and 28° above:
  - `assets/ui/renders/<id>.png`: the whole model, 256 × 256, on a clear background.
  - `assets/ui/portraits/<id>.png`: a closer view, cut to what is drawn, on a clear background. A figure shows its upper half or so; a vehicle or building shows whole.
    The Deforester's and the Derailer's portraits are the exception: they are composed in Blender for the frame (`UNIT_PORTRAITS.md`; the Derailer's rider since PR #159), and the tool leaves them alone (`COMPOSED_PORTRAITS` in `skirmish_hud.gd`).
    The Warhound's, Azure Dragon's, Grail Sentinel's, Round Table Marine's, and Questing Marine's portraits were made in Blender with their current models; the tool writes their renders and cards and keeps those portraits (`BLENDER_PORTRAITS`).
  - `assets/ui/command_cards/sl_produce_<id>.png` and `sl_build_<id>.png`: the render inside the card's own frame and ground.
- An entry may give a sixth value, the portrait's fill (the Keep 1.02, the Farm 0.98); otherwise a figure fills 1.7 and anything else 1.2.
- Parts shown only in action are hidden for the picture (`HIDDEN_PARTS`): the Azure Dragon's breath cones, the Grail Sentinel's cast effects, and the Questing Marine's `Lance_Muzzle_Flash`.
- Run it again whenever a model changes.

| Id | Scene | Card |
| --- | --- | --- |
| infantry (the Deforester) | `infantry.tscn` | produce_infantry |
| scout, grenadier | their scenes | produce_scout, produce_grenadier |
| ubermech | `ubermech.tscn` (the walker) | produce_ubermech |
| hostile | `hostile.tscn` | |
| tank, motorcycle, drone | their scenes | produce_tank, produce_motorcycle, produce_drone |
| cargo | `cargo_vehicle.tscn` | produce_cargo |
| truck | `depot_truck.tscn` | produce_truck |
| train | `train.tscn` | produce_train |
| depot | `depot.tscn` | build_depot |
| barracks | `barracks.tscn` | build_barracks |
| tank_factory | `tank_factory.tscn` | build_factory |
| generator | `energy_generator.tscn` | build_generator |
| mine | `site_mine.tscn` (the portal mine) | build_mine |
| pithead | `iron_mine.tscn` (on an ore field or coal seam) | build_coal_mine |
| temple | `temple_of_science.tscn` (placeholder model) | build_temple |
| land_mine | `land_mine.tscn`, arming | lay_mine |
| foundry, forge | their scenes (docs/FOUNDRY_MODEL.md, docs/FORGE_MODEL.md) | build_foundry, build_forge |
| **Arthurian Knights** | | |
| keep | `keep.tscn` (timber and iron, PR #142) | build_keep |
| chapterhouse | `chapterhouse.tscn` (the Academy, 2026-11-29; it replaced the Marine armory yard) | build_chapterhouse |
| farm | `farm.tscn` (the vineyard) | build_farm |
| house | `house.tscn` | build_house |
| dragon_yard | `dragon_yard.tscn` | build_dragon_yard |
| forester_maiden, warhound | their scenes | produce_forester_maiden, produce_warhound (the Keep's Train tiles) |
| round_table_marine, grail_sentinel, questing_marine | their scenes | produce_round_table_marine, produce_grail_sentinel, produce_questing_marine (the Chapterhouse) |
| azure_dragon | `azure_dragon.tscn` | produce_azure_dragon |
| air_balloon | `air_balloon.tscn` | launch_balloon (the Keep's Launch balloon) |
| knights_train | `knights_train.tscn` | produce_knights_train |

`EXTRA_CARDS` makes more cards from a render: the train's render is also the Temple's **research_mining_trains** card, and the portal mine's is the train's **mine_iron** card (docs/TEMPLE_OF_SCIENCE.md). A card with no image yet starts from the Barracks card's frame.


## Where they show

- **Selection header:** the icon beside the name. A render keeps its own colours; a glyph is tinted gold as before (`skirmish_hud.gd` `set_icon`, `unit_image`).
- **Group portraits:** the buttons for each selected unit.
- **Portrait frame** (`Ornament/Portrait`): units and, now, buildings too.
  - The frame is 172 × 204 in every window (docs/HUD_SCALING.md). The portrait is shown whole and centred on the frame's own background (`stretch_mode` keep aspect centred), so a wide render has bands above and below it.
  - It used to be cropped to fill the frame.
- **Production tiles** on Barracks, Tank Factories and Depots, and **build tiles** on the Build page: the card images above.

`icon_name` gives each actor its id. Barracks and Tank Factories, and portal mines and pitheads, now have ids of their own. An id with no render falls back to its glyph (`glyph_name`).

Since 2026-11-29 every Knights unit and building has its own id, render and portrait. Until then the Keep showed the Depot (it is in the depots group too) and the Chapterhouse a Tank Factory; the Farm, House and Knights units had no render, so their icons were glyphs; the Round Table Marine's, Grail Sentinel's, Questing Marine's and Forester Maiden's portraits showed their models of 2026-11-22; the Air Balloon had no portrait; and the Keep's and Chapterhouse's tiles used Cyborg cards (the Forester the Deforester's, the Warhound the Scout's, the Launch balloon the Deliver card, the Chapterhouse's Build tile the Barracks'). `tests/knights_economy_test.gd` and `tests/command_cards_test.gd` check them.

The supplied Infantry painting is kept in `assets/ui/portraits/source/infantry_source.png`.
