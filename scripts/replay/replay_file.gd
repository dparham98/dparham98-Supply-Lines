extends RefCounted
## Replay files (docs/REPLAYS.md). A replay is two values stored with FileAccess.store_var in one zstd-compressed file
## under user://replays: a small header (map, players, date, length, result), then the body the viewer plays (what was
## where, when). The Replays screen reads only the headers, so listing many replays stays quick.
const DIR := "user://replays"
## The folder replays are kept in: DIR, unless a test points it at a folder of its own, so the player's are never
## touched.
static var folder := DIR
const EXTENSION := "slreplay"
## Raised when the body's layout changes; a replay from a newer game is not opened.
const VERSION := 1
## Characters a replay's name may not hold (it is the file's name).
const BAD_CHARACTERS := ["/","\\",":","*","?","\"","<",">","|"]
const NAME_LENGTH := 48

## Saves a replay and returns its path, or "" if it could not be written.
static func save(header: Dictionary, body: Dictionary, title := "") -> String:
	DirAccess.make_dir_recursive_absolute(folder)
	var path := free_path(title if title != "" else default_title(header))
	var file := FileAccess.open_compressed(path,FileAccess.WRITE,FileAccess.COMPRESSION_ZSTD)
	if file == null: return ""
	file.store_var(header)
	file.store_var(body)
	file.close()
	return path
## "Two Lakes 2026-12-10 14.03", from the header.
static func default_title(header: Dictionary) -> String:
	var date := str(header.get("date","")).replace("T"," ")
	return "%s %s" % [header.get("map_name","Replay"),date.left(16).replace(":",".")]
## A path in `folder` for `title` that no replay has yet: "Title", "Title (2)", ...
static func free_path(title: String) -> String:
	var base := clean_title(title)
	if base == "": base = "Replay"
	var path := folder.path_join("%s.%s" % [base,EXTENSION])
	var number := 2
	while FileAccess.file_exists(path):
		path = folder.path_join("%s (%d).%s" % [base,number,EXTENSION])
		number += 1
	return path
static func clean_title(title: String) -> String:
	var clean := title.strip_edges()
	for bad in BAD_CHARACTERS: clean = clean.replace(bad,"")
	return clean.left(NAME_LENGTH).strip_edges()
## A replay's name: its file name without the extension.
static func title_of(path: String) -> String:
	return path.get_file().get_basename()
## Its header, or {} if the file is not a replay this game can read.
static func read_header(path: String) -> Dictionary:
	var file := FileAccess.open_compressed(path,FileAccess.READ,FileAccess.COMPRESSION_ZSTD)
	if file == null: return {}
	var header = file.get_var()
	return header if header is Dictionary and header.has("version") else {}
## Header and body, or {} if it cannot be read: {header = {...}, body = {...}}.
static func read(path: String) -> Dictionary:
	var file := FileAccess.open_compressed(path,FileAccess.READ,FileAccess.COMPRESSION_ZSTD)
	if file == null: return {}
	var header = file.get_var()
	if not header is Dictionary or int(header.get("version",0)) < 1 or int(header.version) > VERSION: return {}
	var body = file.get_var()
	if not body is Dictionary or not body.has("frames"): return {}
	return {header = header, body = body}
## Every replay's header with its path and name, newest first.
static func list() -> Array[Dictionary]:
	var found: Array[Dictionary] = []
	var dir := DirAccess.open(folder)
	if dir == null: return found
	for file in dir.get_files():
		if file.get_extension() != EXTENSION: continue
		var path := folder.path_join(file)
		var header := read_header(path)
		if header.is_empty(): continue
		header.path = path
		header.title = title_of(path)
		found.append(header)
	found.sort_custom(func(a: Dictionary, b: Dictionary) -> bool: return float(a.get("unix",0)) > float(b.get("unix",0)))
	return found
static func remove(path: String) -> bool:
	return path.begins_with(folder) and DirAccess.remove_absolute(path) == OK
## Renames a replay; returns its new path, or "" if the name is empty or taken.
static func rename(path: String, title: String) -> String:
	var clean := clean_title(title)
	if clean == "" or not path.begins_with(folder): return ""
	if clean == title_of(path): return path
	var target := folder.path_join("%s.%s" % [clean,EXTENSION])
	if FileAccess.file_exists(target): return ""
	return target if DirAccess.rename_absolute(path,target) == OK else ""
## "12:05" or "1:02:09".
static func clock(seconds: float) -> String:
	var whole := maxi(0,floori(seconds))
	if whole >= 3600: return "%d:%02d:%02d" % [whole/3600,(whole/60)%60,whole%60]
	return "%d:%02d" % [whole/60,whole%60]
