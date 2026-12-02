extends SceneTree
# Packs the ground textures Terrain3D paints with (docs/TERRAIN3D.md) into assets/textures/terrain3d: for each
# one <name>_alb_ht.png (colour, with height in alpha) and <name>_nrm_rgh.png (normal, with roughness in alpha), all
# 512 px, and the import settings Terrain3D needs. Sources are the project's own ground tiles
# (Blender/Terrain/ground_tiles/textures) and two CC0 ambientCG sets (Blender/Terrain/ground_tiles/ambientcg).
#   godot --headless --path . --script res://scripts/tools/build_terrain3d_textures.gd
#   godot --headless --path . --import
const TILES := "res://Blender/Terrain/ground_tiles/textures/"
const DEMO := "res://Blender/Terrain/ground_tiles/ambientcg/"
const OUT := "res://assets/textures/terrain3d/"
const SIZE := 512
# name, colour source, normal source, tint (multiplied), saturation, roughness, how much of the source's own
# light and shade becomes height. A source ending in _alb_ht or _nrm_rgh is already packed.
const SETS := [
	["grass", TILES+"tile_grass_01_albedo.png", TILES+"tile_grass_01_normal.png", Color(0.95,0.96,0.8), 0.62, 0.93],
	["grass_flowers", TILES+"tile_grass_03_albedo.png", TILES+"tile_grass_03_normal.png", Color(0.95,0.96,0.8), 0.7, 0.93],
	["forest_floor", DEMO+"ground037_alb_ht.png", DEMO+"ground037_nrm_rgh.png", Color(0.62,0.66,0.52), 0.8, -1.0],
	["sand", TILES+"tile_desert_01_albedo.png", TILES+"tile_desert_01_normal.png", Color(0.96,0.92,0.86), 0.78, 0.95],
	["sand_stones", TILES+"tile_desert_03_albedo.png", TILES+"tile_desert_03_normal.png", Color(0.96,0.92,0.86), 0.78, 0.95],
	["cracked_earth", TILES+"tile_desert_04_albedo.png", TILES+"tile_desert_04_normal.png", Color(0.97,0.91,0.84), 0.76, 0.95],
	["cliff", DEMO+"rock023_alb_ht.png", DEMO+"rock023_nrm_rgh.png", Color(0.9,0.86,0.8), 1.0, -1.0],
	["scree", TILES+"tile_desert_03_albedo.png", TILES+"tile_desert_03_normal.png", Color(0.74,0.7,0.66), 0.2, 0.9],
	["dirt", TILES+"tile_desert_02_albedo.png", TILES+"tile_desert_02_normal.png", Color(0.6,0.55,0.45), 0.3, 0.96],
	["snow", "", "", Color(0.9,0.93,0.98), 1.0, 0.55],
	["coal", TILES+"tile_desert_04_albedo.png", TILES+"tile_desert_04_normal.png", Color(0.24,0.245,0.27), 0.0, 0.5],
	# The cliff's stone again, paler and greyer, for the weathered tops and shelves of the rock.
	["stone", DEMO+"rock023_alb_ht.png", DEMO+"rock023_nrm_rgh.png", Color(1.12,1.1,1.06), 0.55, -1.0],
]
const IMPORT := """[remap]

importer="texture"
type="CompressedTexture2D"

[params]

compress/mode=2
compress/high_quality=true
compress/lossy_quality=0.7
compress/uastc_level=0
compress/rdo_quality_loss=0.0
compress/hdr_compression=1
compress/normal_map=2
compress/channel_pack=0
mipmaps/generate=true
mipmaps/limit=-1
roughness/mode=0
roughness/src_normal=""
process/channel_remap/red=0
process/channel_remap/green=1
process/channel_remap/blue=2
process/channel_remap/alpha=3
process/fix_alpha_border=false
process/premult_alpha=false
process/normal_map_invert_y=false
process/hdr_as_srgb=false
process/hdr_clamp_exposure=false
process/size_limit=0
detect_3d/compress_to=0
"""

func _initialize() -> void:
	DirAccess.make_dir_recursive_absolute(ProjectSettings.globalize_path(OUT))
	for entry in SETS:
		var colour := _colour(entry)
		var normal := _normal(entry)
		for pair in [[colour,"_alb_ht.png"],[normal,"_nrm_rgh.png"]]:
			var path: String = OUT+entry[0]+pair[1]
			if pair[0].save_png(ProjectSettings.globalize_path(path)) != OK:
				push_error("Could not write "+path); quit(1); return
			if not FileAccess.file_exists(path+".import"):
				var file := FileAccess.open(path+".import",FileAccess.WRITE)
				file.store_string(IMPORT)
				file.close()
	print("TERRAIN3D_TEXTURES_BUILT ",SETS.size())
	quit()

func _source(path: String) -> Image:
	var image := Image.load_from_file(ProjectSettings.globalize_path(path))
	image.convert(Image.FORMAT_RGBA8)
	if image.get_width() != SIZE: image.resize(SIZE,SIZE,Image.INTERPOLATE_LANCZOS)
	return image

func _colour(entry: Array) -> Image:
	var tint: Color = entry[3]
	var saturation: float = entry[4]
	var packed: bool = str(entry[1]).ends_with("_alb_ht.png")
	var out := Image.create(SIZE,SIZE,false,Image.FORMAT_RGBA8)
	if str(entry[1]).is_empty():
		# Snow: nearly even white, with soft drifts for the height blend to break its edge along.
		var drift := FastNoiseLite.new()
		drift.noise_type = FastNoiseLite.TYPE_SIMPLEX_SMOOTH
		drift.fractal_octaves = 4
		drift.frequency = 0.012
		drift.seed = 5
		var field := drift.get_seamless_image(SIZE,SIZE)
		for y in range(SIZE):
			for x in range(SIZE):
				var v := field.get_pixel(x,y).r
				out.set_pixel(x,y,Color(tint.r*(0.94+0.06*v),tint.g*(0.94+0.06*v),tint.b*(0.95+0.05*v),v))
		return out
	var source := _source(entry[1])
	# The source's mean brightness, so its light and shade can be read as height.
	var mean := 0.0
	for y in range(0,SIZE,4):
		for x in range(0,SIZE,4): mean += source.get_pixel(x,y).get_luminance()
	mean /= (SIZE/4)*(SIZE/4)
	for y in range(SIZE):
		for x in range(SIZE):
			var c := source.get_pixel(x,y)
			var grey := c.get_luminance()
			var height := c.a if packed else clampf(0.5+(grey-mean)*1.6,0.0,1.0)
			out.set_pixel(x,y,Color(lerpf(grey,c.r,saturation)*tint.r,lerpf(grey,c.g,saturation)*tint.g,lerpf(grey,c.b,saturation)*tint.b,height))
	return out

func _normal(entry: Array) -> Image:
	var roughness: float = entry[5]
	if str(entry[2]).is_empty():
		var flat := Image.create(SIZE,SIZE,false,Image.FORMAT_RGBA8)
		flat.fill(Color(0.5,0.5,1.0,roughness))
		return flat
	var source := _source(entry[2])
	if roughness < 0.0: return source
	for y in range(SIZE):
		for x in range(SIZE):
			var c := source.get_pixel(x,y)
			c.a = roughness
			source.set_pixel(x,y,c)
	return source
