class_name Shortfall
extends RefCounted
## What a side is missing for something it tried to train or build (docs/SHORTFALL_WARNINGS.md). Every refused
## purchase, for either faction, words its warning here, so it always says what is missing: "Can't train a Forester
## Maiden: Keep needs 20 more food; 2 more housing (13 / 14 used): build a House inside a Keep's range." A price is
## a Dictionary of resource -> amount.
## The order the resources are named in, as the cost lines on the tiles name them.
const ORDER: Array[StringName] = [&"food",&"wood",&"energy",&"iron",&"coal"]
## A price from the usual cost fields, leaving out the zeros.
static func price(energy := 0, iron := 0, food := 0, wood := 0, coal := 0) -> Dictionary:
	var out := {}
	for pair in [[&"food",food],[&"wood",wood],[&"energy",energy],[&"iron",iron],[&"coal",coal]]:
		if pair[1] > 0: out[pair[0]] = pair[1]
	return out
## How much of `kind` `payer` holds.
static func held(payer: Node, kind: StringName) -> int:
	var amount = payer.get(kind)
	return int(amount) if amount != null else 0
## The resources `payer` holds too little of, in ORDER; none when it can pay or there is no payer. A tile's hint shows
## these red in its price (docs/RESOURCE_ICONS.md).
static func short_kinds(payer: Node, cost: Dictionary) -> Array[StringName]:
	var out: Array[StringName] = []
	if not is_instance_valid(payer): return out
	for kind in ORDER:
		if int(cost.get(kind,0)) > held(payer,kind): out.append(kind)
	return out
## "20 more food" for each resource `payer` holds too little of; nothing when it can pay or there is no payer.
static func missing(payer: Node, cost: Dictionary) -> PackedStringArray:
	var out := PackedStringArray()
	for kind in short_kinds(payer,cost): out.append("%d more %s" % [int(cost[kind])-held(payer,kind),kind])
	return out
## "Keep needs 20 more food and 5 more iron", or "" when `payer` holds the price.
static func payer_reason(payer: Node, cost: Dictionary) -> String:
	var short := missing(payer,cost)
	return "" if short.is_empty() else "%s needs %s" % [payer.name," and ".join(short)]
## The housing a Knights side lacks for one more `id` (docs/KNIGHTS_ECONOMY.md), or "" when it has room.
static func housing(tree: SceneTree, team: String, id: StringName) -> String:
	if KnightHousing.room(tree,team,id): return ""
	var short := KnightHousing.used(tree,team)+KnightHousing.cost(id)-KnightHousing.cap(tree,team)
	return "%d more housing (%s used): build a House inside a Keep's range" % [short,KnightHousing.text(tree,team)]
## "a Forester Maiden", "an Azure Dragon".
static func a(name: String) -> String:
	return ("an " if not name.is_empty() and name[0].to_lower() in "aeiou" else "a ")+name
## The warning for a refused `action` ("train a Forester Maiden") and its reasons.
static func warning(action: String, reasons: PackedStringArray) -> String:
	return "Can't %s: %s." % [action,"; ".join(reasons)]
## Everything stopping `payer` from paying `cost` for one more `id` (housing too, for a unit that takes it).
static func reasons(tree: SceneTree, team: String, payer: Node, cost: Dictionary, id: StringName = &"") -> PackedStringArray:
	var out := PackedStringArray()
	var paying := payer_reason(payer,cost)
	if not paying.is_empty(): out.append(paying)
	if not id.is_empty():
		var room := housing(tree,team,id)
		if not room.is_empty(): out.append(room)
	return out
## The alert feed's line for a purchase refused for want of resources or housing: "Not enough Food and Iron",
## "Not enough housing", "Not enough Food, Coal and housing"; "" when neither is short.
static func feed_text(tree: SceneTree, team: String, payer: Node, cost: Dictionary, id: StringName = &"") -> String:
	var parts := PackedStringArray()
	for kind in short_kinds(payer,cost): parts.append(str(kind).capitalize())
	if not id.is_empty() and not KnightHousing.room(tree,team,id): parts.append("housing")
	if parts.is_empty(): return ""
	var listed := parts[0] if parts.size() == 1 else ", ".join(parts.slice(0,parts.size()-1))+" and "+parts[parts.size()-1]
	return "Not enough "+listed
## A refused purchase at `building`, short of resources or housing, also goes in the alert feed at the right, as a
## lost unit does (asked for at the play-test of 2026-12-01): "Not enough Food and Iron", in amber with the cost icon.
## Clicking it moves the camera to the building. The same line from the same building shows at most once every
## ALERT_REPEAT_SECONDS, so clicking a tile again doesn't fill the feed. Only the player's own purchases, not an AI's
## or a spectated side's.
static func feed(game: Node, building: Node3D, team: String, payer: Node, cost: Dictionary, id: StringName = &"") -> void:
	if team != "player" or game == null or not game.has_method("alert") or game.get("spectating") == true: return
	var text := feed_text(building.get_tree(),team,payer,cost,id)
	# A Knights unit refused for want of housing is also told aloud (docs/NARRATOR.md).
	if not id.is_empty() and not KnightHousing.room(building.get_tree(),team,id): Narrator.tell(building,Narrator.HOUSING_NEEDED)
	if not text.is_empty(): game.alert(text,building.global_position,"short:%d:%s" % [building.get_instance_id(),text],"short")
