# Bastion tank

The Bastion replaces the original tank model. It carries two weapons: the main gun and a roof gun. `assets/models/units/tank.glb` is the close-defence export, `Blender/Vehicles/Tank/Astra_Bastion/AutoTurret/export/Bastion_AutoTurret.glb`. It is the Bastion plus a roof turret on the hatch. Edit it in [Bastion_AutoTurret.blend](../Blender/Vehicles/Tank/Astra_Bastion/AutoTurret/source/Bastion_AutoTurret.blend); the plain Bastion's source is beside it in [Bastion.blend](../Blender/Vehicles/Tank/Astra_Bastion/source/Bastion.blend).

## Two weapons, two ranges

| | Main gun | Roof gun |
| --- | --- | --- |
| Range | 10–30 m | 0–10 m |
| Targets | Anything hostile, including buildings | Hostile units only |
| Damage | 36 every 3 s at units, and 50 every 3 s against armoured units and buildings; a 3 m splash round the burst, at half damage to units other than the target; a shell whose target is gone bursts on the ground | 3 every 0.35 s; 4 with Vehicle Weapons II or III |
| Round | Shell, damage on impact | Bullet at 18 m/s, damage on impact; a target that moves clear is missed |
| Orders | Follows attack and attack-move orders | Always on, picks the nearest hostile unit itself |

- **One heavy shell every 3 s** (2026-11-29). The owner found the Bastion far too slow to kill since the 2026-11-23 change (`SEE_TO_SHOOT.md`): 12 every 1.5 s with a 2 m half splash. The main gun now fires 36 every 3 s at units: 12 damage a second, as before 2026-11-23, but in one heavy shell. The splash is back to 3 m, still at half damage (18) to everyone but the target. Each Vehicle Weapons level still adds 2 to the shell at units and 5 against armour.
  - Against ordinary units the main gun's 12 a second is again above the roof gun's 8.6 (3 every 0.35 s).
- The main gun has a **minimum range** of 10 m (`min_attack_range` in `assets/units/tank.tres`). It cannot target anything nearer: it does not pick such targets on its own and holds its fire at them.
- Order the Tank to attack something inside 10 m and it **backs off** until the target is at 10 m, then fires.
- The roof gun fires **only at short range**. Its reach equals the main gun's minimum, so between them the Tank covers 0–30 m without overlap.
- The roof gun turns through 360° at 360°/s, independently of the main turret, and fires when it is within 3° of its target.
- Each roof-gun shot shows a barrel flash, a plain round with no tracer, and a small burst where it lands. The flash is `AuxMuzzleFx` in `scenes/models/tank_model.tscn`, the main gun's muzzle flash at 0.45 scale. The burst is `scenes/gameplay/aux_bullet_impact.tscn`, the shell impact at 0.55 scale in a hotter orange; like a shell, the round stops on the near face of what it hits.
- Its settings are on the `CloseDefense` node in `scenes/gameplay/tank.tscn` (`scripts/components/close_defense.gd`, round `scenes/gameplay/aux_bullet.tscn`).
- The unit card shows the main gun's range as "10–30" and lists the roof gun on the abilities line.
- **Upgrades** (2026-11-25, item 1 of the Round 3 handoff): the roof gun gains half a point a level of Vehicle Weapons, rounded down (`upgrade_bonus_per_level`, 0.5): 3 at levels 0 and 1, 4 at levels 2 and 3. Before, it gained nothing, so Mail took its 3 down to 2, 1 and 1. Armour is still taken off in full, also from splash hits.

The roof gun's numbers come from the art package and have not been balance-tested.

## Model

The model keeps the original tank's node paths, so the existing parts animate it as before:

- `scripts/components/turret_aim.gd` turns the turret through 360° at 240°/s, with the idle sway.
- `scripts/components/tank_rig.gd` recoils the barrel, rocks the hull, rolls the tread links, wheels and sprockets, and plays the muzzle flash at the brake.
- The three death scenes in `scripts/components/tank_death.gd` play on its hull, turret and gun mount. Bleed-out drops the left track and overload blows off both hatches. Loose debris still uses the old tank's effect models.

Six `team_color` surfaces take the team paint: four shoulder inserts, the turret panels and the roof stripe. The wrapper (`scenes/models/tank_model.tscn`) is unchanged, keeping its 180° turn and 0.6 scale. The selection marker, picking, ground cell, stats, fuel and shells are also unchanged.

| | Old tank | Bastion |
| --- | ---: | ---: |
| World width × length × height (m) | 3.384 × 6.885 × 3.000 | 3.348 × 6.885 × 2.454 |
| Triangles / materials | 3,200 / 1 | 7,412 / 12 (6,680 without the roof gun) |
| GLB surfaces | 68 | 117 |

The Bastion has no antenna mast, so it stands 0.55 m lower. The extra surfaces are the main rendering cost; many tanks on screen at once has not been benchmarked.

The package's production notes are in [REPORT.md](../Blender/Vehicles/Tank/Astra_Bastion/validation/REPORT.md) and its pivots in [CONTRACT.md](../Blender/Vehicles/Tank/Astra_Bastion/validation/audit/CONTRACT.md). The roof gun's own notes are in [AutoTurret/README.md](../Blender/Vehicles/Tank/Astra_Bastion/AutoTurret/README.md). The review ZIPs are not committed.

Checks: `roof_gun_runtime_check` (rendered: flash, round and hit), `bastion_weapons_test` (both ranges, backing off, the roof gun's hits and card line), `combat_batch_test`, `turret_aim_test`, `tank_tracks_test`, `tank_fire_test`, `tank_death_test`, `tank_factory_model_test`, `empty_tanks_test` (headless) and `tank_model_runtime_check`, `tank_factory_model_runtime_check` (rendered).

## In the game: the merged model

The game uses `scenes/models/tank_model_merged.tscn`, made from `tank_model.tscn` by `scripts/tools/merge_model_parts.gd`, with the Tank's static pieces folded together (docs/PERFORMANCE.md, Merged models). Edit `tank_model.tscn` or the GLB, then run the tool again.
