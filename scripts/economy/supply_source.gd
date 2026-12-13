class_name SupplySource
extends RefCounted
## The sides that play: the player and the enemy player (docs/ENEMY_AI.md). "neutral" holds shared things.
static func plays(team) -> bool: return team == "player" or team == "enemy"
static func available(node, team: String) -> bool:
	if not is_instance_valid(node) or node.is_queued_for_deletion(): return false
	if not node.is_in_group("depots") and not node.is_in_group("mobile_supplies"): return false
	if node.health <= 0 or node.team != team: return false
	return node.is_in_group("depots") or (node.is_in_group("mobile_supplies") and node.supplies_available())
static func radius(node: Node3D) -> float:
	return node.rules.construction_radius if node.is_in_group("depots") else node.supply_radius()
static func covers(node, point: Vector3, team: String) -> bool:
	return available(node,team) and node.global_position.distance_to(point) <= radius(node)
static func candidates(tree: SceneTree, point: Vector3, team: String) -> Array[Node3D]:
	var result: Array[Node3D] = []
	for group in ["depots","mobile_supplies"]:
		for node in tree.get_nodes_in_group(group):
			if covers(node,point,team): result.append(node)
	result.sort_custom(func(a,b):
		var da: float = a.global_position.distance_squared_to(point)
		var db: float = b.global_position.distance_squared_to(point)
		return a.get_instance_id() < b.get_instance_id() if is_equal_approx(da,db) else da < db)
	return result
static func can_receive(node, team: String) -> bool: return available(node,team)
## The Knights' units, by `unit_stats.unit_id`.
const KNIGHTS_UNIT_IDS := [&"forester_maiden",&"warhound",&"round_table_marine",&"grail_sentinel",&"questing_marine",&"azure_dragon"]
## Whether `team` plays the Arthurian Knights: the faction the menu started the match with, or, on a map loaded
## without the menu (tests, the map editor), whether it owns a Keep or Knights units.
static func knights(tree: SceneTree, team: String) -> bool:
	if tree == null: return false
	var setup = tree.root.get_node_or_null("MatchSetup")
	if setup != null and setup.configured: return setup.factions.get(team,&"cyborgs") == &"arthurian_knights"
	for keep in tree.get_nodes_in_group("keeps"):
		if keep.get("team") == team: return true
	for unit in tree.get_nodes_in_group("units"):
		if unit.get("team") == team and unit.get("unit_stats") != null and unit.unit_stats.unit_id in KNIGHTS_UNIT_IDS: return true
	return false
## The building that holds and pays for `team`'s stock, as text says it: the Knights have Keeps, never Depots
## (play-test of 2026-12-10).
static func store_name(tree: SceneTree, team: String) -> String:
	return "Keep" if knights(tree,team) else "Depot"
