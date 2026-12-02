extends SceneTree
# The Two Lakes map (docs/TWO_LAKES_MAP.md): the playable scene loads, the east mirrors the west, every mine site
# is sound and holds its iron, both starts have their mine built, and the ways are as designed: open round the
# lakes, shut through the Crossing until trees are felled.
const MapLayout := preload("res://scripts/tools/map_layout.gd")
const SIZE := 500
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func run() -> void:
	var game: Node3D = load("res://scenes/maps/lakes_skirmish.tscn").instantiate()
	root.add_child(game)
	await process_frame
	await process_frame
	var ground = game.ground
	var cells: PackedByteArray = ground.terrain_cells
	if not check(ground.cells_path == "res://assets/maps/lakes/terrain_cells.bin","The scene plays on the wrong cells"): return
	# The layout the map was built from gives exactly these cells.
	var layout: Dictionary = MapLayout.read("res://assets/maps/lakes/layout.png")
	if not check(layout.errors.is_empty() and layout.cells == cells,"terrain_cells.bin is not built from layout.png"): return
	# East mirrors west.
	for z in range(SIZE):
		for x in range(SIZE/2):
			if not check(cells[z*SIZE+x] == cells[z*SIZE+SIZE-1-x],"The map is not mirrored at %d,%d" % [x,z]): return
	if not check(cells.count(5) == 0,"This map has no ore fields: iron is in mine sites"): return
	# Mine sites: twenty, sound, none looking north, 7,500 iron each.
	if not check(MapLayout.mine_site_errors(cells).is_empty(),"A mine site breaks the layout rule: %s" % [MapLayout.mine_site_errors(cells)]): return
	var sites: Array[Rect2i] = []
	for i in range(SIZE*SIZE):
		var cell := Vector2i(i%SIZE,i/SIZE)
		if cells[i] != MapLayout.MINE_SITE: continue
		var rect: Rect2i = ground.mine_site_rect(cell)
		if not rect in sites: sites.append(rect)
	if not check(sites.size() == 20,"Expected twenty mine sites: %d" % sites.size()): return
	var built := 0
	var tiers := {}
	for site in sites:
		var facing: Vector2i = ground.mine_site_facing(site.position,site.size)
		if not check(facing != Vector2i.ZERO and facing != Vector2i(0,-1),"Site %s faces north or nowhere" % site): return
		var iron := 0
		for dz in range(site.size.y):
			for dx in range(site.size.x): iron += ground.iron_amount(site.position+Vector2i(dx,dz))
		# Each site's mine sets its tier's reserve over the site (home 2,250, expansion 3,500, pass and gate 5,000,
		# crag 8,000).
		var reserve: int = ground.iron_mines[site.position].site_reserve if ground.iron_mines.has(site.position) else -1
		if not check(reserve in [2250,3500,5000,8000] and iron == reserve,"Site %s holds %d iron, not its tier's %d" % [site,iron,reserve]): return
		tiers[reserve] = tiers.get(reserve,0)+1
		if ground.iron_mines.has(site.position): built += 1
	# Every site has its mine from the start, and no coal lumps stand on the seams.
	if not check(built == 20,"Every mine site should start with its mine: %d of 20" % built): return
	if not check(tiers == {2250:6,3500:6,5000:6,8000:2},"Expected 6 home, 6 expansion, 6 pass or gate and 2 crag sites: %s" % tiers): return
	if not check(not game.get_node("Terrain").has_node("Landmarks/CoalDeposits"),"Coal should lie in the ground, with no lumps on it"): return
	# The forest tiles read the match's clearing mask, so their leaves thin over coal (docs/COAL_LOOK.md).
	var batch: MultiMeshInstance3D = game.get_node("Terrain/Landmarks/Forests").get_child(0)
	var rings: Array = game.get_node("Interface/MapOverlay").coal_rings()
	if not check(rings.size() == 11 and rings.all(func(ring): return ring.radius > 2.0),"Every coal field should have a ring round it: %d" % rings.size()): return
	if not check(batch.material_override is ShaderMaterial and batch.material_override.get_shader_parameter("cleared_cells") == ground.material_override.get_shader_parameter("cleared_cells"),"The forest tiles do not read the clearing mask"): return
	for name in ["IronMine","IronMineB"]:
		var mine = game.get_node("Entities/Buildings/"+name)
		if not check(is_instance_valid(mine) and mine.cells.size() == 12 and mine.get_node("Visuals/Model").player.has_animation(&"Work"),"%s is not a portal mine on its site" % name): return
	var depot = game.get_node("Entities/Buildings/Depot")
	var home = game.get_node("Entities/Buildings/IronMine")
	if not check(depot.global_position.distance_to(home.global_position) < 32.0,"The home mine is not beside the start"): return
	# Coal: eleven fields (six by the home lakes, two in the passes, two inside the mouths and the mother seam); the mother seam in the middle is the largest.
	if not check(ground.coal_fields.size() == 11,"Expected eleven coal fields: %d" % ground.coal_fields.size()): return
	var nearest := {}
	var largest := {}
	for field in ground.coal_fields:
		if nearest.is_empty() or field.center.distance_to(depot.global_position) < nearest.center.distance_to(depot.global_position): nearest = field
		if largest.is_empty() or field.cells.size() > largest.cells.size(): largest = field
	# No coal beside the start: the nearest seam lies well outside the starting Depot's 26.25 m range, in the lake woods.
	if not check(nearest.center.distance_to(depot.global_position) > 40.0,"Coal lies too near the start: %.1f m" % nearest.center.distance_to(depot.global_position)): return
	if not check(largest.cells.size() >= 110 and largest.center.distance_to(Vector3(0,0,19)) < 12.0,"The mother seam should be the largest field, at the middle: %d cells at %s" % [largest.cells.size(),largest.center]): return
	# Sunk water is in the saved scenery.
	# The drawn ground is a Terrain3D node (docs/TERRAIN3D.md) that carries the rock and the lakes' beds: level
	# wherever anything walks or builds, sunk under the water's surface, and high over the mountains.
	var sculpted = game.get_node_or_null("Terrain/Terrain3D")
	if not check(sculpted != null and sculpted.data.get_region_count() == 16,"The Terrain3D ground or its regions are missing"): return
	if not check(game.find_child("Surface",true,false) != null and game.find_child("Bed",true,false) == null and game.find_child("Massif",true,false) == null,"The scenery should hold the water's surface, and no bed or mountain mesh"): return
	var uneven := 0
	var deepest := 0.0
	var highest := 0.0
	for z in range(0,SIZE,2):
		for x in range(0,SIZE,2):
			var height: float = sculpted.data.get_height(Vector3(x+0.5-SIZE*0.5,0,z+0.5-SIZE*0.5))
			var kind := cells[z*SIZE+x]
			if (kind == 0 or kind == 2 or kind == 3 or kind == 6 or kind == 7) and absf(height) > 0.001: uneven += 1
			if kind == 1: deepest = minf(deepest,height)
			if kind == 4: highest = maxf(highest,height)
	if not check(uneven == 0,"%d cells of open ground are not level on the Terrain3D ground" % uneven): return
	if not check(deepest < -1.2 and highest > 8.0 and highest < 12.0,"The lakes should be sunk and the rock stand under Drone height: %.2f, %.2f" % [deepest,highest]): return
	# The ways: open ground joins the two starts round a lake; the straight road is shut by forest.
	var west: Vector2i = ground.get_tile_at_position(game.get_node("Sites/PlayerStart").global_position)+Vector2i(8,0)
	var east: Vector2i = ground.get_tile_at_position(game.get_node("Sites/EnemyStart").global_position)-Vector2i(8,0)
	var round_lake: Array[Vector2i] = ground.get_terrain_path(west,east)
	if not check(round_lake.size() > 300,"No open way joins the West and East starts"): return
	var crosses_middle := false
	for cell in round_lake:
		if cell.x > 240 and cell.x < 260 and cell.y > 195 and cell.y < 307: crosses_middle = true
	if not check(not crosses_middle,"The open way runs through the Crossing, which should be shut by forest"): return
	var forest_on_road := 0
	for x in range(180,320):
		if cells[250*SIZE+x] == 3: forest_on_road += 1
	if not check(forest_on_road >= 40,"The straight road should be shut by forest: %d cells" % forest_on_road): return
	# Scouts cross it from the start.
	var scout = load("res://scenes/gameplay/scout.tscn").instantiate()
	scout.team = "enemy"
	if not check(ground.can_traverse(Vector2i(250,250),scout.mobility_layer(),scout._owner_key()),"A Scout cannot enter the Crossing's forest"): return
	scout.free()
	print("Open way West to East: %d cells; forest across the straight road: %d cells" % [round_lake.size(),forest_on_road])
	print("TWO_LAKES_MAP_TEST_PASSED"); quit()
