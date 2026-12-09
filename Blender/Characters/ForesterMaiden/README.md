# Forester Maiden

Open [the editable character](source/ForesterMaiden.blend) in Blender 4.5. The straw sunhat, kerchief, broad field hoe (`FarmingTool`), bearded felling axe (`WoodcuttingAxe`), mining pickaxe (`MiningPick`), steel framing hammer (`BuildingHammer`), timber load (`MaterialLoad`), iron ore crate (`IronLoad`), coal hod (`CoalLoad`), and harvest basket (`FoodBasket` + `HarvestGrapes`) share the same skeleton.

| Clip | Activity |
| --- | --- |
| Walk | Relaxed two-handed travel with the felling axe |
| Chop | Forward two-handed bearded-axe felling stroke into standing timber |
| Mine | Overhead two-handed pickaxe swing on Iron and Coal deposits |
| Gather | Half-kneel bare-handed pickup on loose piles and crates |
| Carry | Weighted two-handed cradle walk supporting Wood, Iron, or Coal loads |
| Build | Steel framing-hammer swing with active bracing hand |
| Till | Broad field hoe stroke to break and draw soil when developing a Farm |
| CarryFood | Walk holding the full basket level with both hands |
| PickFruit | Reach into a vine and pick a bunch of grapes into the basket (PR #169) |

Clips are authored at 24 fps. The first Blender frame is time zero in Godot. The cultivator first touches down on frame 18 of Till. CarryFood takes 32 frames per two steps at the authored speed of 0.84 m/s.

To export hand edits directly to the game, run this from this character folder.

```text
blender -b source/ForesterMaiden.blend -P source/build.py -- --publish-open --glb ../../../assets/models/units/forester_maiden.glb
```

The [model scene](../../../scenes/models/forester_maiden_model.tscn) uses the [Forester animator](../../../scripts/components/forester_animator.gd) to choose each worker's equipment and movement from her current orders. The [Knights economy](../../../docs/KNIGHTS_ECONOMY.md) describes assignment and delivery.
