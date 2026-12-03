extends Control
## The minimap's moving parts, drawn every frame over it (docs/HUD_PERFORMANCE.md): pulses on stops a waiting Load,
## Unload or Pin can pick and on recent alerts, the narrator's warning pings, the camera's view outline and the frame. The map under it (cleared
## cells, deposits, fog, track and markers) is redrawn only every TacticalMinimap REDRAW_SECONDS, so panning the
## camera no longer redraws the whole map each frame.
const Overlay = preload("res://scripts/ui/map_overlay.gd")
@onready var map: Control = get_parent()
## A narrator warning (docs/NARRATOR.md) pings the minimap where it happened: a ring closes in on the spot, then the
## warning's icon pulses there with ripples running out from it, and fades. Red for attacks, amber for the economy,
## green for research done. The Narrator's `warned` signal is connected to `ping` in the HUD scene.
const PING_SECONDS := 4.0
## How long the ring takes to close in.
const PING_CLOSE_SECONDS := 0.45
const PING_FADE_SECONDS := 0.6
const PING_LIMIT := 6
const PING_GREEN := Color(0.55,0.9,0.5)
const PING_COLORS := {
	&"base_attacked": Overlay.RED,
	&"units_attacked": Overlay.RED,
	&"storage_full": Overlay.AMBER,
	&"generator_stopped": Overlay.AMBER,
	&"housing_needed": Overlay.AMBER,
	&"research_complete": PING_GREEN,
}
const PING_EDGE := Color(0.05,0.055,0.047)
## Each warning's icon in its ping, by narrator line.
@export var warning_icons: Dictionary = {}
## Pings showing: line, world point and start time (seconds).
var pings: Array = []
func ping(line: StringName, at: Vector3) -> void:
	pings.append({line = line, point = at, time = Time.get_ticks_msec()/1000.0})
	if pings.size() > PING_LIMIT: pings.remove_at(0)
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
	pings = pings.filter(func(entry): return now-entry.time < PING_SECONDS)
	for entry in pings: draw_ping(entry,now-entry.time)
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
## One warning ping `age` seconds old.
func draw_ping(entry: Dictionary, age: float) -> void:
	var at: Vector2 = map.world_to_map(entry.point)
	var colour: Color = PING_COLORS.get(entry.line,Overlay.AMBER)
	var fade := clampf((PING_SECONDS-age)/PING_FADE_SECONDS,0.0,1.0)
	var arrived := clampf(age/PING_CLOSE_SECONDS,0.0,1.0)
	if arrived < 1.0:
		# Closing in: a wide ring eases down onto the spot.
		var radius := lerpf(32.0,9.0,1.0-pow(1.0-arrived,3.0))
		draw_arc(at,radius,0,TAU,40,Color(PING_EDGE,0.7*arrived),4.5)
		draw_arc(at,radius,0,TAU,40,Color(colour,0.35+0.65*arrived),2.5)
	else:
		# Ripples run out from the badge, one a second.
		var ripple := fmod(age-PING_CLOSE_SECONDS,1.0)
		draw_arc(at,9.0+13.0*ripple,0,TAU,32,Color(colour,(1.0-ripple)*fade),2.0)
	# The badge: the warning's icon on a dark disc in a rim of its colour, beating.
	var beat := 0.7+0.3*cos((age-PING_CLOSE_SECONDS)*TAU*1.5)
	var shown := fade*arrived
	draw_circle(at,8.5,Color(PING_EDGE,0.88*shown))
	draw_arc(at,8.5,0,TAU,28,Color(colour,shown*beat),2.0)
	var icon: Texture2D = warning_icons.get(entry.line)
	if icon != null: draw_texture_rect(icon,Rect2(at-Vector2(5.5,5.5),Vector2(11,11)),false,Color(colour.lightened(0.4),shown))
