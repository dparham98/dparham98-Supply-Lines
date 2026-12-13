extends "res://scripts/production/production_building.gd"
## The Temple of Science (docs/TEMPLE_OF_SCIENCE.md): a research building. It is placed, built, repaired and
## paid for like a Barracks: it pays from the covering Depot that can (payer_for). It makes no units; it
## carries out one research at a time, and a finished research holds for its whole side.
@export var research: Array[ResearchStats] = []
## The research under way, or null.
var researching: ResearchStats
## Seconds of work done on it.
var research_progress := 0.0
## The Depot that paid for it, refunded on Cancel.
var _research_payer: Node3D
func _ready() -> void:
	super._ready()
	if is_queued_for_deletion(): return
	add_to_group("research_buildings")
	# Its team_color surfaces take its side's paint, as a Depot's do (docs/TEAM_MARKERS.md).
	preload("res://scripts/components/team_paint.gd").apply(get_node_or_null("Visuals/Model"),team)
func research_by_id(id: StringName) -> ResearchStats:
	for entry in research:
		if entry.research_id == id: return entry
	return null
## Whether the side already has it.
func is_done(id: StringName) -> bool:
	return Research.has(self,team,id)
## Why `id` cannot be started here now, or "" when it can.
func research_blocker(id: StringName) -> String:
	var entry := research_by_id(id)
	if entry == null: return "This building does not research that."
	if is_done(id): return "%s is already researched." % entry.display_name
	if researching != null: return "%s is researching %s." % [stats.display_name,researching.display_name]
	var elsewhere := Research.underway(self,team,id)
	if elsewhere != null: return "%s is already being researched at %s." % [entry.display_name,elsewhere.name]
	if entry.level > 1 and not Research.has(self,team,Upgrades.research_id(entry.line,entry.level-1)): return "Research level %d of this line first." % (entry.level-1)
	if not source_friendly(): return "No friendly %s's range covers %s." % [SupplySource.store_name(get_tree(),team),name]
	if payer_for(entry.energy_cost,entry.iron_cost,entry.food_cost,0,entry.coal_cost) == null: return "No stockpile in range has %s for %s." % [cost_text(entry),entry.display_name]
	return ""
## "100 E · 150 I", "100 F · 150 I" or "125 F · 150 I · 100 C".
static func cost_text(entry: ResearchStats) -> String:
	var parts: Array[String] = []
	if entry.energy_cost > 0: parts.append("%d E" % entry.energy_cost)
	if entry.food_cost > 0: parts.append("%d F" % entry.food_cost)
	if entry.iron_cost > 0: parts.append("%d I" % entry.iron_cost)
	if entry.coal_cost > 0: parts.append("%d C" % entry.coal_cost)
	return " · ".join(parts)
func request_research(id: StringName) -> bool:
	var blocker := research_blocker(id)
	var entry := research_by_id(id)
	if not blocker.is_empty():
		game.notify(blocker,team)
		# No stockpile in range can pay: what the paying Depot or Keep is short of goes in the alert feed too
		# (docs/SHORTFALL_WARNINGS.md).
		if entry != null and payer_for(entry.energy_cost,entry.iron_cost,entry.food_cost,0,entry.coal_cost) == null:
			Shortfall.feed(game,self,team,assigned_depot,Shortfall.price(entry.energy_cost,entry.iron_cost,entry.food_cost,0,entry.coal_cost))
		return false
	var payer := payer_for(entry.energy_cost,entry.iron_cost,entry.food_cost,0,entry.coal_cost)
	_set_source(payer)
	if not payer.spend_resources({&"energy":entry.energy_cost,&"iron":entry.iron_cost,&"food":entry.food_cost,&"coal":entry.coal_cost}): game.notify("%s lacks local resources for research." % payer.name,team); return false
	researching = entry
	research_progress = 0.0
	_research_payer = payer
	game.notify("%s research started at %s; paid by %s." % [entry.display_name,name,payer.name],team)
	return true
## Stops the research under way and gives its cost back to the Depot that paid, while that Depot is still yours.
func cancel_research() -> bool:
	if researching == null: return false
	var entry := researching
	researching = null
	research_progress = 0.0
	if _depot_ok(_research_payer):
		_research_payer.stockpile.deposit(&"energy",entry.energy_cost)
		_research_payer.stockpile.deposit(&"iron",entry.iron_cost)
		if entry.food_cost > 0: _research_payer.stockpile.deposit(&"food",entry.food_cost)
		if entry.coal_cost > 0: _research_payer.stockpile.deposit(&"coal",entry.coal_cost)
		game.notify("%s research cancelled; %s went back to %s." % [entry.display_name,cost_text(entry),_research_payer.name],team)
	else: game.notify("%s research cancelled." % entry.display_name,team)
	_research_payer = null
	return true
func fraction() -> float:
	return clampf(research_progress/researching.seconds,0.0,1.0) if researching != null else 0.0
## Seconds until it is done at the pace it goes now: faster while its Stoke Brazier burns.
func seconds_left() -> float:
	if researching == null: return 0.0
	return maxf(0.0,researching.seconds-research_progress)/(stats.stoked_speed if brazier_lit else 1.0)
## A captured paying Depot loses the research it paid for, as a production queue is lost (production_building).
func _source_changed() -> void:
	super._source_changed()
	researching = null
	research_progress = 0.0
	_research_payer = null
func _process(delta: float) -> void:
	if not source_friendly():
		$Status.text = stats.display_name+" · no %s in range%s" % [SupplySource.store_name(get_tree(),team)," · research paused" if researching != null else ""]
		_show_model(&"show_research",[false])
		return
	if researching == null:
		brazier_lit = false; brazier_starved = false
		$Status.text = "%s → %s" % [stats.display_name,assigned_depot.name]
		_show_model(&"show_research",[false])
		return
	# A lit Stoke Brazier speeds research too (docs/ROUND3_KNIGHTS_COAL.md).
	research_progress = minf(researching.seconds,research_progress+delta*brazier_scale(delta))
	_show_model(&"show_research",[true])
	if research_progress >= researching.seconds:
		var entry := researching
		researching = null
		research_progress = 0.0
		_research_payer = null
		Research.complete(self,team,entry.research_id)
		if team == "player": Narrator.tell(self,Narrator.RESEARCH_COMPLETE)
		game.notify("%s researched at %s." % [entry.display_name,name],team)
		$Status.text = "%s → %s" % [stats.display_name,assigned_depot.name]
		return
	$Status.text = "%s · %s · %d%%%s" % [stats.display_name,researching.display_name,roundi(fraction()*100),brazier_note()]
