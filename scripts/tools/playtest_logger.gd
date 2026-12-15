extends Node
## Playtest recorder (docs/RAIL_GRID.md): writes what happens in a rail playtest to
## playtest_logs/<scene>_<time>.log in the project folder, flushed as it goes, so a session can be reviewed afterwards:
## frame times (average and worst each 5 s, plus any frame over 50 ms), track laid or taken up, Depot stock, the HUD
## message, errors printed by the engine are not captured. Add it as a child of the map.
const SPIKE_MS := 50.0
var _file: FileAccess
var _game: Node
var _rails: Node
var _revision := -1
var _pieces := -1
var _message := ""
var _frames := 0
var _frame_total := 0.0
var _frame_worst := 0.0
var _window := 0.0
var _clock := 0.0
func _ready() -> void:
	_game = get_parent()
	_rails = _game.get_node_or_null("RailNetwork")
	var folder := ProjectSettings.globalize_path("res://playtest_logs")
	DirAccess.make_dir_recursive_absolute(folder)
	var stamp := Time.get_datetime_string_from_system().replace(":","-")
	_file = FileAccess.open("%s/%s_%s.log" % [folder,_game.name,stamp],FileAccess.WRITE)
	_write("start %s, %s, %d x %d, renderer %s" % [_game.name,OS.get_name(),DisplayServer.window_get_size().x,DisplayServer.window_get_size().y,RenderingServer.get_video_adapter_name()])
func _write(text: String) -> void:
	if _file == null: return
	_file.store_line("[%7.1f] %s" % [_clock,text])
	_file.flush()
func _process(delta: float) -> void:
	_clock += delta
	var ms := delta*1000.0
	_frames += 1; _frame_total += ms; _frame_worst = maxf(_frame_worst,ms)
	if ms > SPIKE_MS: _write("SPIKE frame %.0f ms" % ms)
	_window += delta
	if _window >= 5.0:
		_write("frames avg %.1f ms (%.0f fps) worst %.0f ms" % [_frame_total/_frames,_frames/_window,_frame_worst])
		_frames = 0; _frame_total = 0.0; _frame_worst = 0.0; _window = 0.0
		_stock()
	if _rails != null and (_rails.revision != _revision or _rails.pieces.size() != _pieces):
		if _revision >= 0: _write("track %d pieces (%+d), plan %d pending" % [_rails.pieces.size(),_rails.pieces.size()-_pieces,_rails.pending.size()])
		_revision = _rails.revision; _pieces = _rails.pieces.size()
	var message := str(_game.get("message"))
	if message != _message:
		_message = message
		_write("message: %s" % message)
func _stock() -> void:
	var parts: Array[String] = []
	for depot in get_tree().get_nodes_in_group("depots"):
		if depot.get("team") == "player": parts.append("%s iron %s energy %s" % [depot.name,depot.get("iron"),depot.get("energy")])
	if not parts.is_empty(): _write("stock: "+", ".join(parts))
func _exit_tree() -> void:
	_write("end")
