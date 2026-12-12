extends SceneTree
## Renders the stills of Two Lakes that the placeholder loop behind the main menu is made from (docs/MAIN_MENU.md, "The
## background"). It needs a window (a real renderer):
##
##   godot --path . --resolution 2560x1440 --script res://scripts/tools/render_menu_background.gd -- --out=/tmp/stills
##
## It writes one PNG per view in VIEWS (view_0.png, ...), at the window's size. scripts/tools/make_menu_background_loop.py
## then pans and pushes in slowly on each, cross-fading from one to the next and from the last back to the first, into a
## clip that loops: an Ogg Theora .ogv, the video format Godot plays.
##
## Options: --out=DIR (required); --views=0,2 renders only those; --view=x,y,z:tx,ty,tz renders one more view, from
## x,y,z looking at tx,ty,tz (metres), to try a new one; --fov=N (degrees, default 40); --warmup=N frames before the
## first still (default 12), so textures and shadows have settled.
##
## The map is seen as a spectator sees it (no fog), with nobody playing: its AI is off and the HUD hidden.

const MAP := "res://scenes/maps/lakes_skirmish.tscn"
## Camera position and the point it looks at, in metres. The West start is at (-184, 0, -8), the East at (184, 0, -8).
## These are the three views in the placeholder loop: the lakes from the south-west, the centre from the north-east,
## and the whole map from high in the east. (Low views close to the middle crashed the software renderer used in cloud
## checks; try new ones with --view.)
const VIEWS: Array[Array] = [
	[Vector3(-60,58,150), Vector3(10,0,10)],
	[Vector3(120,34,-120), Vector3(20,0,-10)],
	[Vector3(260,90,60), Vector3(0,0,0)],
]

var _args := {}
var _camera: Camera3D
var _views: Array[Array] = []
var _names: Array[String] = []
var _wait := 0
var _index := 0
var _saving := false

func _initialize() -> void:
	for arg in OS.get_cmdline_user_args():
		var parts: PackedStringArray = arg.trim_prefix("--").split("=",true,1)
		_args[parts[0]] = parts[1] if parts.size() > 1 else ""
	if _args.get("out","") == "":
		push_error("render_menu_background: --out=DIR is required")
		quit(1)
		return
	DirAccess.make_dir_recursive_absolute(_args.out)
	var wanted: PackedStringArray = str(_args.get("views","")).split(",",false)
	for i in VIEWS.size():
		if wanted.is_empty() or str(i) in wanted:
			_views.append(VIEWS[i])
			_names.append("view_%d" % i)
	if _args.has("view"):
		var ends: PackedStringArray = _args.view.split(":")
		_views.append([_vector(ends[0]),_vector(ends[1])])
		_names.append("view_custom")
	var game: Node = load(MAP).instantiate()
	for path in ["EnemyPlayer","PlayerAI"]:
		var ai := game.get_node_or_null(path)
		if ai != null: ai.process_mode = Node.PROCESS_MODE_DISABLED
	var fog := game.get_node_or_null("FogOfWar")
	if fog != null: fog.viewer = "spectator"
	var hud := game.get_node_or_null("Interface")
	if hud != null: hud.visible = false
	_camera = Camera3D.new()
	_camera.fov = float(_args.get("fov","40"))
	_camera.far = 3000.0
	game.add_child(_camera)
	root.add_child(game)
	current_scene = game
	_camera.make_current()
	_aim()
	_wait = int(_args.get("warmup","12"))

func _vector(text: String) -> Vector3:
	var v: PackedFloat64Array = text.split_floats(",")
	return Vector3(v[0],v[1],v[2])

func _aim() -> void:
	if _index < _views.size(): _camera.look_at_from_position(_views[_index][0],_views[_index][1],Vector3.UP)

func _process(_delta: float) -> bool:
	if _camera == null or _saving: return false
	if _index >= _views.size(): return true
	if _wait > 0:
		_wait -= 1
		return false
	_saving = true
	RenderingServer.frame_post_draw.connect(_save,CONNECT_ONE_SHOT)
	return false

func _save() -> void:
	root.get_texture().get_image().save_png("%s/%s.png" % [_args.out,_names[_index]])
	print("saved ",_names[_index])
	_index += 1
	_aim()
	_wait = 3
	_saving = false
