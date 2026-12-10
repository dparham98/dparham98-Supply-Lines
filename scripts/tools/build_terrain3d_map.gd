extends SceneTree
# Bakes a map's ground for Terrain3D (docs/TERRAIN3D.md) from its cells: the height map, the painted textures (the
# control map) and the colour map, saved as Terrain3D regions, with the texture list and the material beside them.
# Open ground stays level at height 0, where units and buildings stand; only rock, the beds of the lakes and the
# mountains beyond the map's edge have height. It is art only: gameplay keeps reading terrain_cells.bin. The sums are
# in scripts/tools/terrain3d_baker.gd, which the map editor (docs/MAP_EDITOR.md) shares.
# Run after the map's cells change (and after build_terrain3d_textures.gd and an import, the first time):
#   godot --headless --path . --script res://scripts/tools/build_terrain3d_map.gd -- --map=res://assets/maps/lakes --scene=res://scenes/maps/lakes_skirmish.tscn --crossing=70
# With --scene, the map's playable scene is read for its starts (the markers under Sites): each gets a worn track
# to its nearest mine. With --crossing=<metres>, the starts on the middle line also get a
# track towards the middle that stops that far from it, with trampled ground where it ends, and the bare ground
# round the middle is stained with iron. A texture paint layer beside the layout (<map>/paint.png, brushed in the map
# editor) is laid over the textures.
const ToolArgs := preload("res://scripts/tools/tool_args.gd")
const Terrain3DBaker := preload("res://scripts/tools/terrain3d_baker.gd")

func _initialize() -> void:
	var map_dir := ToolArgs.value("map","res://assets/maps/lakes")
	var cells := FileAccess.get_file_as_bytes(map_dir+"/terrain_cells.bin")
	if cells.size() != Terrain3DBaker.MAP*Terrain3DBaker.MAP:
		push_error("Unexpected size for "+map_dir+"/terrain_cells.bin"); quit(1); return
	var began := Time.get_ticks_msec()
	var starts := Terrain3DBaker.starts_in_scene(ToolArgs.value("scene",""))
	print("starts ",starts.size())
	var paint := Terrain3DBaker.load_paint(map_dir)
	if not paint.is_empty(): print("paint layer ",map_dir,"/paint.png")
	var baker := Terrain3DBaker.new(cells,starts,float(ToolArgs.value("crossing","0")),paint)
	baker.bake(func(step: String): print(step," ",Time.get_ticks_msec()-began," ms"))
	if not baker.save(map_dir+"/terrain3d"): quit(1); return
	print("TERRAIN3D_MAP_BUILT ",map_dir,"/terrain3d")
	quit()
