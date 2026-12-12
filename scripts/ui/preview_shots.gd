extends Node3D
## Where a unit on the main menu's pedestal (faction_preview.gd) fires its flourish: it stands in for the skirmish's
## show_shot, so the Ubermech's own laser and pod rounds (ubermech_animator.gd show_weapon_shot) play here. The node
## is scaled as the model is, so the effects come out its size; they place themselves in world space.
func show_shot(start: Vector3, end: Vector3, team: String, projectile: PackedScene = null) -> Node3D:
	if projectile == null: return null
	var shot: Node3D = projectile.instantiate()
	add_child(shot)
	shot.configure(start,end,team)
	return shot
