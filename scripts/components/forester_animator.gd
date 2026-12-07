extends "res://scripts/components/character_animator.gd"
## Drives the Forester Maiden GLB inside Supply Lines: strips baked glTF scale keys on
## replaceable KIT meshes so outfit/tool visibility matches gathering, carrying, and constructing.
## A Farmer's assignment selects her outfit; her activity and cargo select the tool or load (PR #136). A Farmer
## picks grapes by hand and carries them in the willow basket (PR #169).

const KIT := [&"Kerchief", &"Sunhat", &"WoodcuttingAxe", &"FarmingTool", &"MaterialLoad", &"FoodBasket", &"HarvestGrapes", &"BuildingHammer"]
const WORK_CLIPS := [&"Walk", &"Chop", &"Gather", &"Carry", &"CarryFood", &"PickFruit", &"Build", &"Till"]
## The speed the Carry and CarryFood clips are authored at (Blender/Characters/ForesterMaiden/README.md).
const CARRY_REFERENCE_SPEED := 0.84
static var _clean_libraries: Dictionary = {}

var _kit_meshes: Dictionary = {}

func _ready() -> void:
	super._ready()
	for key: StringName in KIT:
		var mesh := find_child(String(key), true, false) as MeshInstance3D
		if mesh != null:
			_kit_meshes[key] = mesh
	_install_clean_clips()
	_update_kit(&"idle")

func _install_clean_clips() -> void:
	if player == null: return
	var source := player.get_animation_library(&"")
	if source == null: return
	if not _clean_libraries.has(source):
		var clean := AnimationLibrary.new()
		for clip: StringName in WORK_CLIPS:
			if not source.has_animation(clip): continue
			var anim := source.get_animation(clip).duplicate() as Animation
			for i in range(anim.get_track_count() - 1, -1, -1):
				var path := anim.track_get_path(i)
				if anim.track_get_type(i) == Animation.TYPE_SCALE_3D and path.get_name_count() > 0 and path.get_name(path.get_name_count() - 1) in KIT:
					anim.remove_track(i)
			anim.loop_mode = Animation.LOOP_LINEAR
			clean.add_animation(clip, anim)
		_clean_libraries[source] = clean
	player.remove_animation_library(&"")
	player.add_animation_library(&"", _clean_libraries[source])

func _owner_unit() -> Node:
	var parent := get_parent()
	return parent.get_parent() if parent != null else null

func _is_carrying() -> bool:
	var unit := _owner_unit()
	if unit == null: return false
	var cargo = unit.get("cargo")
	return cargo is int and cargo > 0

func _food_load() -> bool:
	return _is_carrying() and _owner_unit().get("cargo_kind") == &"food"

func _is_constructing() -> bool:
	var unit := _owner_unit()
	if unit == null: return false
	return str(unit.get("order")) == "construct"

func _building_farm() -> bool:
	if not _is_constructing(): return false
	var unit := _owner_unit()
	var target = unit.get("order_target") if unit != null else null
	return is_instance_valid(target) and target.get("kind") == &"farm"

## A Farmer (unit_agent.gd, docs/KNIGHTS_ECONOMY.md) wears the sun hat while working and delivering grapes.
func _is_farmer() -> bool:
	var unit := _owner_unit()
	return unit != null and unit.get("farmer") == true

## Her hands at work (PR #136): the axe for standing timber, the cultivator while developing a Farm,
## the hammer to build or repair, and bare hands for a loose pile or any resource but wood.
func _working_clip() -> StringName:
	var unit := _owner_unit()
	if unit == null: return work_clip
	if str(unit.get("state")).begins_with("Felling"): return &"Chop"
	if _building_farm(): return &"Till"
	if _is_constructing() or str(unit.get("order")) == "repair": return &"Build"
	var source = unit.get("source")
	if str(unit.get("order")) == "gather" and is_instance_valid(source) and not source.is_in_group("farms"):
		if source.is_in_group("material_piles") or source.get("resource_kind") != &"wood": return &"Gather"
	return work_clip

## Whether she shows her load: she finishes gathering before taking it into her arms, and puts it by to build,
## repair or fell (PR #136).
func _shows_load(kind: StringName) -> bool:
	if not _is_carrying(): return false
	var unit := _owner_unit()
	var source = unit.get("source")
	if str(unit.get("order")) == "gather" and is_instance_valid(source) and unit.get("cargo_kind") == source.get("resource_kind"): return false
	if kind == &"work" and (str(unit.get("order")) in ["construct", "repair", "fell"] or str(unit.get("state")).begins_with("Felling")): return false
	return true

## Grapes show in the basket once she has picked some (PR #169); any other Food once its load is shown.
func _shows_grapes(kind: StringName) -> bool:
	return _food_load() and (_is_farmer() or _shows_load(kind))

func _clip_for(kind: StringName) -> StringName:
	if kind == &"pick": return &"PickFruit"
	if _shows_load(kind): return &"CarryFood" if _food_load() else &"Carry"
	# A Farmer walks the vineyard and waits with her basket in both hands (PR #169).
	if _is_farmer() and kind in [&"run", &"idle"]: return &"CarryFood"
	if kind == &"work": return _working_clip()
	return super._clip_for(kind)

## A load is carried at the Carry clips' own pace and held still at rest; gathering takes one clip a work beat, and
## a pick one PickFruit.
func _pace(kind: StringName, clip: StringName) -> float:
	if clip in [&"Carry", &"CarryFood"]:
		return clampf(_value / CARRY_REFERENCE_SPEED, 0.5, 2.0) if kind == &"run" else 0.0
	if clip in [&"Till", &"Gather", &"PickFruit"] and _value > 0.0:
		return player.get_animation(clip).length / _value
	return super._pace(kind, clip)

func _process(delta: float) -> void:
	super._process(delta)
	_update_kit(motion())

func _update_kit(kind: StringName) -> void:
	var loaded := _shows_load(kind)
	var grapes := _shows_grapes(kind)
	var activity := _working_clip() if kind == &"work" else &""
	var building_farm := activity == &"Till"
	var building := activity == &"Build"
	var farming := _is_farmer() or building_farm
	for key: StringName in _kit_meshes:
		var mesh: MeshInstance3D = _kit_meshes[key]
		if not is_instance_valid(mesh): continue
		mesh.scale = Vector3.ONE
		match key:
			&"Kerchief": mesh.visible = not farming
			&"Sunhat": mesh.visible = farming
			&"FarmingTool": mesh.visible = building_farm
			&"MaterialLoad": mesh.visible = loaded and not grapes
			&"FoodBasket": mesh.visible = _is_farmer() or grapes or kind == &"pick"
			&"HarvestGrapes": mesh.visible = grapes
			&"BuildingHammer": mesh.visible = building
			&"WoodcuttingAxe": mesh.visible = not (loaded or building or farming) and activity != &"Gather"
