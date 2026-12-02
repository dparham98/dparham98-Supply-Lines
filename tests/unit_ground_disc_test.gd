extends SceneTree
## Ground discs (docs/TEAM_MARKERS.md): every ground unit scene carries a soft dark disc under Visuals, saved in the
## scene, the size of its team marker, always shown, and left out of picking. The player's colour is blue.
const TeamColors = preload("res://scripts/units/team_colors.gd")
const UNITS := ["infantry","scout","grenadier","tank","motorcycle","ubermech","cargo_vehicle","depot_truck","hostile","forester_maiden","warhound","round_table_marine","grail_sentinel","questing_marine","azure_dragon","hearth_wain"]
func _initialize() -> void:
	var material = load("res://assets/materials/units/unit_ground_disc.tres")
	for id in UNITS:
		var unit = load("res://scenes/gameplay/%s.tscn" % id).instantiate()
		var disc := unit.get_node_or_null("Visuals/GroundDisc") as MeshInstance3D
		var marker := unit.get_node_or_null("Visuals/TeamMarker") as MeshInstance3D
		assert(disc != null and marker != null, id)
		assert(disc.material_override == material, id)
		assert(disc.has_meta(&"not_selectable"), id)
		assert(disc.cast_shadow == GeometryInstance3D.SHADOW_CASTING_SETTING_OFF, id)
		# The marker's shape and size, just under it, so the selection rim draws over the disc.
		assert(disc.mesh == marker.mesh, id)
		assert(Vector2(disc.get_instance_shader_parameter(&"half_size")).is_equal_approx(marker.get_instance_shader_parameter(&"half_size")), id)
		assert(disc.position.y < marker.position.y and disc.position.y > 0.0, id)
		# Always shown, selected or not, for either side.
		unit.team = "player"
		for selected in [true,false]:
			unit.set_selected(selected)
			assert(disc.visible, id)
		unit.team = "enemy"
		assert(disc.visible, id)
		unit.free()
	# Flyers have none: a disc on the ground 12 m under a Drone would read as a second unit.
	for id in ["drone","air_balloon"]:
		var flyer = load("res://scenes/gameplay/%s.tscn" % id).instantiate()
		assert(flyer.get_node_or_null("Visuals/GroundDisc") == null, id)
		flyer.free()
	# The player is blue: bluer than it is green or red, on the marker colour and on the model paint.
	var player := TeamColors.of("player")
	assert(player.b > player.g and player.g > player.r)
	var paint: StandardMaterial3D = load("res://assets/materials/units/team_paint_player.tres")
	var shadow: StandardMaterial3D = load("res://assets/materials/units/team_paint_player_shadow.tres")
	assert(paint.albedo_color.b > paint.albedo_color.g and paint.albedo_color.g > paint.albedo_color.r)
	assert(shadow.albedo_color.b > shadow.albedo_color.g and shadow.albedo_color.get_luminance() < paint.albedo_color.get_luminance())
	print("UNIT_GROUND_DISC_TEST_PASSED")
	quit()
