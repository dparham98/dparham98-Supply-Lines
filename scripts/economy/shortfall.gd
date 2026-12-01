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
## The resources `payer` holds too little of, in ORDER; none when it can pay or there is no payer. The cost chips on
## the command card turn these red (docs/COST_CHIPS.md).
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
