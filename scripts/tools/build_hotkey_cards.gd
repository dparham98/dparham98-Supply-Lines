extends SceneTree
## Saves every faction's command cards as scripts/ui/hotkey_cards.gd, for the Hotkeys screen (docs/CUSTOM_HOTKEYS.md).
## It shows each card on a live HUD (scripts/tools/card_sweep.gd) and keeps the tiles it shows: their slots, keys,
## card art and names. Run it again after a card changes; tests/hotkey_factions_test.gd fails while the saved cards and
## the HUD differ.
##
##   Godot --headless --path . --script res://scripts/tools/build_hotkey_cards.gd
const CardSweep = preload("res://scripts/tools/card_sweep.gd")
const OUT := "res://scripts/ui/hotkey_cards.gd"

func _initialize() -> void: call_deferred("run")

func run() -> void:
	root.size = Vector2i(1600,900)
	var sweep := CardSweep.new(self)
	var done: bool = await sweep.run()
	if not done:
		sweep.finish()
		push_error("The cards could not all be shown")
		quit(1)
		return
	var file := FileAccess.open(OUT,FileAccess.WRITE)
	file.store_string(source(sweep.cards))
	file.close()
	var count := 0
	for faction in sweep.cards: count += sweep.cards[faction].size()
	print("Saved %d cards to %s" % [count,OUT])
	sweep.finish()
	quit(0)

static func source(cards: Dictionary) -> String:
	var lines: PackedStringArray = [
		"extends RefCounted",
		"## Each faction's command cards, as the Hotkeys screen draws them (docs/CUSTOM_HOTKEYS.md). Written by",
		"## scripts/tools/build_hotkey_cards.gd from the HUD itself: do not edit it by hand, run the tool again after a card",
		"## changes. Each card has its name, its group (Units, Buildings or Pages), the selection's picture and its tiles:",
		"## [slot, action, card image, name] each, the slot row-major on the 4 × 4 grid, the action empty for a tile with no key.",
		"const CARDS := {",
	]
	for faction in cards:
		lines.append("\t%s: [" % var_to_str(faction))
		for card in cards[faction]:
			lines.append("\t\t{\"name\": %s, \"group\": %s, \"icon\": %s, \"tiles\": [" % [var_to_str(card.name),var_to_str(card.group),var_to_str(card.icon)])
			for tile in card.tiles:
				lines.append("\t\t\t[%d, %s, %s, %s]," % [tile[0],var_to_str(StringName(tile[1])),var_to_str(tile[2]),var_to_str(tile[3])])
			lines.append("\t\t]},")
		lines.append("\t],")
	lines.append("}")
	return "\n".join(lines)+"\n"
