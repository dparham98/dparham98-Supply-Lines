extends Control
## The minimap's moving parts, drawn every frame over it (docs/HUD_PERFORMANCE.md): pulses on stops a waiting Load,
## Unload or Pin can pick and on recent alerts, the camera's view outline and the frame. The map under it (cleared
## cells, deposits, fog, track and markers) is redrawn only every TacticalMinimap REDRAW_SECONDS, so panning the
## camera no longer redraws the whole map each frame.
const Overlay = preload("res://scripts/ui/map_overlay.gd")
@onready var map: Control = get_parent()
func _ready() -> void:
	mouse_filter = Control.MOUSE_FILTER_IGNORE
func _process(_delta: float) -> void:
	queue_redraw()
func _draw() -> void:
	var game = map.game
	if not is_instance_valid(game): return
	var now := Time.get_ticks_msec()/1000.0
	for stop in game.hud.pick_stops():
		var at: Vector2 = map.world_to_map(stop.global_position)
		draw_arc(at,7,0,TAU,20,Overlay.TEAM_COLORS["player"],2)
		draw_arc(at,7+5*fmod(now*1.5,1.0),0,TAU,20,Color(Overlay.TEAM_COLORS["player"],1.0-fmod(now*1.5,1.0)),1.5)
	for alert in game.alerts:
		var age: float = now-alert.time
		if age > map.ALERT_PULSE_SECONDS: continue
		var pulse := fmod(age,1.0)
		draw_arc(map.world_to_map(alert.point),4+8*pulse,0,TAU,20,Color(Overlay.RED,1.0-pulse),2)
	var camera: Camera3D = game.get_viewport().get_camera_3d()
	if camera != null:
		var viewport_size: Vector2 = game.get_viewport().get_visible_rect().size
		var hud_top: float = game.get_node("Interface/Bottom").global_position.y
		var outline := PackedVector2Array()
		for screen in [Vector2.ZERO,Vector2(viewport_size.x,0),Vector2(viewport_size.x,hud_top),Vector2(0,hud_top)]:
			var point = Plane(Vector3.UP,0).intersects_ray(camera.project_ray_origin(screen),camera.project_ray_normal(screen))
			if point != null: outline.append(map.world_to_map(point))
		if outline.size() == 4:
			outline.append(outline[0])
			draw_polyline(outline,Color(1,1,1,0.85),1.0,true)
	draw_rect(Rect2(Vector2.ZERO,size),Color(0.451,0.42,0.349),false,2)
