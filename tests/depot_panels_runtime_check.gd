extends SceneTree
# Rendered check of the Depot panels (docs/DEPOT_PANELS.md, docs/HUD_CONSOLE.md): with your Depot selected, its
# storage and then its energy fill the logistics bay, between the selection and the portrait inside the bottom HUD,
# and the alert feed keeps the top right. Saves depot_panels.png.
const TestOutput = preload("res://tests/test_output.gd")
var game: Node3D
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func run() -> void:
	root.size = Vector2i(1600,900)
	game = load("res://scenes/maps/balanced_skirmish.tscn").instantiate()
	root.add_child(game)
	for frame in range(4): await process_frame
	var rig = game.get_node("CameraRig"); rig.set_process(false)
	rig.focus_position(game.depot.global_position,60)
	for frame in range(200): rig.advance_camera(1.0/60)
	game.selected_building = game.depot
	game.notify("A notice, to show where the alert feed sits.")
	for frame in range(6): await process_frame
	await RenderingServer.frame_post_draw
	TestOutput.save_png(self,root.get_texture().get_image(),"depot_panels.png")
	var hud = game.get_node("Interface")
	var energy: Rect2 = hud.depot_panel.get_global_rect()
	var storage: Rect2 = hud.storage_panel.get_global_rect()
	var bay: Rect2 = hud.logistics.get_global_rect()
	var bottom: Rect2 = hud.get_node("Bottom").get_global_rect()
	var info: Rect2 = hud.get_node("Bottom/Body/Row/Info").get_global_rect()
	var portrait: Rect2 = hud.get_node("Bottom/Body/Row/Ornament").get_global_rect()
	var feed: Rect2 = hud.feed.get_global_rect()
	if not check(hud.depot_panel.visible and hud.storage_panel.visible and hud.logistics.visible,"Both sections should show for your Depot"): return
	if not check(is_equal_approx(bottom.size.y,272) and bottom.encloses(bay) and bay.encloses(storage) and bay.encloses(energy),"The sections should fit the bay inside the bottom HUD: %s %s %s" % [bay,storage,energy]): return
	if not check(energy.size.y > 60 and storage.size.y > 30 and storage.end.y <= energy.position.y,"Storage should sit above energy: %s %s" % [storage,energy]): return
	if not check(bay.position.x > info.end.x and bay.end.x < portrait.position.x,"The bay should sit between the selection and the portrait: %s" % bay): return
	if not check(feed.position.y < 40 and not feed.intersects(bottom),"The alert feed should keep the top right: %s" % feed): return
	print("DEPOT_PANELS_RUNTIME_CHECK_PASSED energy=%s storage=%s" % [energy,storage])
	quit(0)
