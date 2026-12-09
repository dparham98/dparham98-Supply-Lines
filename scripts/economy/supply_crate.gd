extends Node3D
## A crate on the map (docs/CRATE_CONTAINERS.md): up to 25 units of one resource, separate from any
## Depot's storage. Workers gather from it like a pile or deliver into it; Cargo vehicles load it.
const CAPACITY := ResourceStockpile.CRATE
const TeamPaint := preload("res://scripts/components/team_paint.gd")
## "" for an empty crate, else energy, iron, wood, coal or food.
@export var material_kind := ""
@export_range(0,25) var amount := 0
@export var team := "player"
## Optional explicit faction (&"cyborgs" or &"arthurian_knights"); "" auto-detects from team/match.
@export var faction: StringName = &""
## How close a worker or vehicle must get to use the crate.
@export var dropoff_range := 2.5
var resource_kind: StringName:
	get: return StringName(material_kind)
var remaining: int:
	get: return amount
func _ready() -> void:
	add_to_group("supply_crates")
	amount = clampi(amount,0,CAPACITY)
	if amount == 0: material_kind = ""
	refresh()
func space() -> int: return CAPACITY-amount
func accepts(kind: StringName) -> bool:
	return amount < CAPACITY and ResourceStockpile.CRATED.has(kind) and (material_kind.is_empty() or kind == resource_kind)
## Adds up to `requested` units of one resource; returns what fit.
func receive(kind: StringName, requested: int) -> int:
	if not accepts(kind) or requested <= 0: return 0
	var accepted := mini(requested,space())
	material_kind = str(kind)
	amount += accepted
	refresh()
	return accepted
func can_extract(_team: String) -> bool: return amount > 0 and not is_queued_for_deletion()
## Workers and vehicles take from a crate like a pile. A crate emptied this way leaves the map, as a pile does
## (docs/CRATE_CONTAINERS.md).
func extract(requested: int, _team := "") -> int:
	if not can_extract(_team): return 0
	var taken := mini(maxi(0,requested),amount)
	amount -= taken
	if amount == 0:
		material_kind = ""
		remove_from_group("supply_crates")
		remove_from_group("resources")
		queue_free()
		return taken
	refresh()
	return taken
## Resolves which faction's crate shell to display (&"arthurian_knights" or &"cyborgs").
func resolved_faction() -> StringName:
	if faction != &"": return faction
	var tree := get_tree()
	if tree != null:
		var setup := tree.root.get_node_or_null("MatchSetup")
		if setup != null and setup.get("configured"):
			return setup.factions.get(team,&"cyborgs")
	if material_kind == "food": return &"arthurian_knights"
	if tree != null:
		var has_keep := false
		var has_depot := false
		for node in tree.get_nodes_in_group("depots"):
			if node.get("team") != team: continue
			if node.is_in_group("keeps"): has_keep = true
			else: has_depot = true
		if has_keep and not has_depot: return &"arthurian_knights"
	return &"cyborgs"
func _apply_visuals(resource_mat: Material) -> void:
	var model := get_node_or_null("Visuals/Model")
	if model == null: return
	var is_knights := resolved_faction() == &"arthurian_knights"
	var cyborg := model.get_node_or_null("Cyborg") as Node3D
	var knights := model.get_node_or_null("Knights") as Node3D
	if cyborg != null: cyborg.visible = not is_knights
	if knights != null: knights.visible = is_knights
	var active: Node = knights if (is_knights and knights != null) else (cyborg if cyborg != null else model)
	TeamPaint.apply(active,team)
	for node in active.find_children("*","MeshInstance3D",true,false):
		var mesh_node := node as MeshInstance3D
		if mesh_node.mesh == null: continue
		for i in mesh_node.mesh.get_surface_count():
			var base := mesh_node.mesh.surface_get_material(i)
			if base != null and base.resource_name == "resource_indicator":
				mesh_node.set_surface_override_material(i,resource_mat)
func refresh() -> void:
	# In "resources" only while it holds something, so right-click gathers from full crates only.
	if amount > 0 and not is_in_group("resources"): add_to_group("resources")
	elif amount == 0 and is_in_group("resources"): remove_from_group("resources")
	var active_mat: Material = null
	for band in $Visuals/Bands.get_children():
		var on := band.name.to_lower() == material_kind
		band.visible = on
		if on and band is MeshInstance3D:
			active_mat = (band as MeshInstance3D).material_override
	_apply_visuals(active_mat)
	$Label.text = "Empty crate" if amount == 0 else "%s crate · %d/%d" % [material_kind.capitalize(),amount,CAPACITY]
