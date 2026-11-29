extends SceneTree
# Headless (docs/COMMAND_CARDS.md): a Knights player's command cards are cobalt, to match their HUD frame. Every ruby
# card has a cobalt copy made by scripts/tools/make_knights_command_cards.gd, with only the ruby ground changed, and
# the HUD uses those copies (and blue empty slots) in a Knights match. Cyborg matches keep the ruby set.
const CARDS := "res://assets/ui/command_cards/"
const KNIGHTS := "res://assets/ui/command_cards/knights/"
const MakeCards = preload("res://scripts/tools/make_knights_command_cards.gd")
func _initialize() -> void: call_deferred("run")
func check(value: bool, message: String) -> bool:
	if value: return true
	push_error(message); quit(1); return false
func near(a: Color, b: Color) -> bool:
	return absf(a.r-b.r) < 0.02 and absf(a.g-b.g) < 0.02 and absf(a.b-b.b) < 0.02
func card_buttons(hud: Node) -> Array:
	return hud.commands.find_children("*","Button",true,false).filter(func(b): return b.theme_type_variation == &"CommandCard" and b.icon != null)
func open(map: String) -> Node:
	var game = load(map).instantiate()
	root.add_child(game)
	for i in range(3): await process_frame
	return game
func run() -> void:
	# Every ruby card has its cobalt copy, the same size, with ruby ground turned cobalt and the gold kept.
	var ruby_cards := Array(DirAccess.get_files_at(CARDS)).filter(func(f): return f.begins_with("sl_") and f.ends_with(".png"))
	if not check(ruby_cards.size() > 100,"The ruby cards should be found (%d)" % ruby_cards.size()): return
	for file in ruby_cards:
		if not check(ResourceLoader.exists(KNIGHTS+file),"%s has no Knights copy: rerun make_knights_command_cards.gd" % file): return
		var ruby: Texture2D = load(CARDS+file)
		var cobalt: Texture2D = load(KNIGHTS+file)
		if not check(cobalt.get_size() == ruby.get_size(),"%s's Knights copy should be %s" % [file,ruby.get_size()]): return
	var ruby_move: Image = load(CARDS+"sl_move.png").get_image()
	var cobalt_move: Image = load(KNIGHTS+"sl_move.png").get_image()
	if not check(near(ruby_move.get_pixel(2,64),MakeCards.RUBY) and near(cobalt_move.get_pixel(2,64),MakeCards.COBALT),"The ground should go from ruby to cobalt: %s" % cobalt_move.get_pixel(2,64).to_html(false)): return
	if not check(near(cobalt_move.get_pixel(7,64),MakeCards.GOLD),"The gold border should stay gold: %s" % cobalt_move.get_pixel(7,64).to_html(false)): return
	# Colours that aren't ruby ground stay: a render's red, white, black and gold glyphs.
	for colour in [Color("#c62b2b"),Color.WHITE,Color.BLACK,Color("#3a7d44"),MakeCards.GOLD]:
		if not check(near(MakeCards.recolour_pixel(colour),colour),"%s isn't ground and should stay" % colour.to_html(false)): return
	# A blend of ruby and gold keeps its share of gold.
	var edge: Color = MakeCards.recolour_pixel(MakeCards.RUBY.lerp(MakeCards.GOLD,0.5))
	if not check(near(edge,MakeCards.COBALT.lerp(MakeCards.GOLD,0.5)),"A ruby-gold edge should become a cobalt-gold edge: %s" % edge.to_html(false)): return

	# A Knights match: the grid, build page and pick prompt show cobalt cards; the empty slots are blue.
	var game = await open("res://scenes/maps/arthurian_skirmish.tscn")
	var hud = game.get_node("Interface")
	if not check(hud.knights_build() and hud.card_folder == KNIGHTS,"The Arthurian skirmish should use the Knights cards"): return
	var buttons := card_buttons(hud)
	if not check(buttons.size() >= 30,"The command tiles should be found (%d)" % buttons.size()): return
	for button in buttons:
		if not check(button.icon.resource_path.begins_with(KNIGHTS),"%s should show a Knights card: %s" % [button.name,button.icon.resource_path]): return
	for slot in hud.card.get_node("Slots").get_children():
		if not check(slot.get_theme_stylebox("panel") == hud.KNIGHTS_SLOT,"%s should be a Knights slot" % slot.name): return
	# Art that follows a button's state picks the Knights copy too.
	var pin: Button = hud.build_menu.get_node("Actions/Pin")
	hud.set_card(pin,"unpin_payer")
	if not check(pin.icon.resource_path == KNIGHTS+"sl_unpin_payer.png","set_card should pick the Knights copy: %s" % pin.icon.resource_path): return
	game.queue_free()
	await process_frame

	# A Cyborg match keeps the ruby cards and slots.
	game = await open("res://scenes/maps/resource_skirmish.tscn")
	hud = game.get_node("Interface")
	if not check(not hud.knights_build() and hud.card_folder == CARDS,"A Cyborg match should keep the ruby cards"): return
	for button in card_buttons(hud):
		if not check(not button.icon.resource_path.begins_with(KNIGHTS),"%s should keep its ruby card: %s" % [button.name,button.icon.resource_path]): return
	for slot in hud.card.get_node("Slots").get_children():
		if not check(slot.get_theme_stylebox("panel") != hud.KNIGHTS_SLOT,"%s should keep the bronze slot" % slot.name): return
	pin = hud.build_menu.get_node("Actions/Pin")
	hud.set_card(pin,"unpin_payer")
	if not check(pin.icon.resource_path == CARDS+"sl_unpin_payer.png","A Cyborg set_card should stay ruby: %s" % pin.icon.resource_path): return
	game.queue_free()
	await process_frame
	print("KNIGHTS_COMMAND_CARDS_TEST_PASSED")
	quit(0)
