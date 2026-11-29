extends SceneTree
## Makes the Knights' command cards (docs/COMMAND_CARDS.md): a copy of every card in assets/ui/command_cards/ with its
## ruby ground turned cobalt to match the Knights HUD frame, and its gold border, glyph or render kept.
## Writes assets/ui/command_cards/knights/sl_*.png. Rerun it after adding or changing a card:
##   Godot --headless --path . -s scripts/tools/make_knights_command_cards.gd
## then Godot --headless --path . --import, so the new images get their .import files.

const SOURCE := "res://assets/ui/command_cards/"
const TARGET := "res://assets/ui/command_cards/knights/"
## The ruby ground and gold of every card, measured from the pack.
const RUBY := Color("#4a0d20")
const GOLD := Color("#e9bc58")
## The cobalt that replaces the ruby, after the Knights frame's shield and header.
const COBALT := Color("#162c56")
## How far (in RGB) a pixel may sit from the ruby-to-gold blend and still count as ground. Renders and glyphs in
## other colours (a mine's red band, a Derail slash) are further off and are left alone.
const MATCH := 0.06
const MATCH_FADE := 0.04

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(TARGET))
	var made := 0
	for file in DirAccess.get_files_at(SOURCE):
		if not (file.begins_with("sl_") and file.ends_with(".png")): continue
		var image := Image.load_from_file(ProjectSettings.globalize_path(SOURCE+file))
		if image == null or image.is_empty():
			push_error("Could not read %s" % file); quit(1); return
		var cobalt := recolour(image)
		var error := cobalt.save_png(ProjectSettings.globalize_path(TARGET+file))
		if error != OK:
			push_error("Could not write %s: %s" % [file,error]); quit(1); return
		made += 1
	print("KNIGHTS_COMMAND_CARDS_MADE %d" % made)
	quit(0)

## The pixel with its ruby turned cobalt: ground, and the blended edges where ground meets gold, keep their mix.
static func recolour_pixel(colour: Color) -> Color:
	var ruby := Vector3(RUBY.r,RUBY.g,RUBY.b)
	var to_gold := Vector3(GOLD.r,GOLD.g,GOLD.b)-ruby
	var here := Vector3(colour.r,colour.g,colour.b)
	var t := clampf((here-ruby).dot(to_gold)/to_gold.length_squared(),0.0,1.0)
	var on_line := ruby+to_gold*t
	var off := here.distance_to(on_line)
	var weight := 1.0-clampf((off-MATCH)/MATCH_FADE,0.0,1.0)
	if weight <= 0.0 or t >= 1.0: return colour
	var cobalt_mix := COBALT.lerp(GOLD,t)
	var swapped := Color(cobalt_mix.r+here.x-on_line.x,cobalt_mix.g+here.y-on_line.y,cobalt_mix.b+here.z-on_line.z,colour.a).clamp()
	return colour.lerp(swapped,weight)

static func recolour(source: Image) -> Image:
	var image := source.duplicate()
	if image.is_compressed(): image.decompress()
	image.convert(Image.FORMAT_RGBA8)
	for y in image.get_height():
		for x in image.get_width():
			image.set_pixel(x,y,recolour_pixel(image.get_pixel(x,y)))
	return image
