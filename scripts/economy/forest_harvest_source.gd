extends Node3D
## Logic-only handle for a forest stand (docs/FOREST_STANDS.md): the Forest cells of one 2 x 2 block, cut and
## felled as one. All scenery remains in saved batches.
var ground: Node3D
## The stand's anchor (TerrainGrid.stand_anchor): its first Forest cell.
var cell: Vector2i
var resource_kind: StringName = &"wood"
## The wood it held untouched.
var full := 0
var amount: int:
	get: return full
var remaining: int:
	get: return ground.forest_amount(cell)
func _ready() -> void:
	add_to_group("forest_cells")
func can_extract(_team: String) -> bool: return remaining > 0
func extract(requested: int, _team: String = "") -> int: return ground.harvest_forest(cell,requested)
## The handle a worker moves on to when this stand is cut out: the nearest stand near it with wood left.
func next_source(near: Vector3) -> Node3D:
	var next: Vector2i = ground.next_forest_cell(cell,near)
	return ground.forest_source(next) if next.x >= 0 else null
