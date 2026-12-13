extends "res://scripts/components/character_animator.gd"
## The motion choices unique to the Cyborg worker. The shared animator still
## handles blending, aim, one-shot priority, speed and corpse lifetime.
func worker_motion(kind: StringName, task: String, loaded: bool) -> StringName:
	if kind == &"work" and (task.begins_with("Constructing") or task.begins_with("Repairing")):
		return &"build"
	if loaded:
		if kind == &"run": return &"carry"
		if kind == &"idle": return &"loaded"
	return kind

func _clip_for(kind: StringName) -> StringName:
	match kind:
		&"carry": return &"Carry"
		&"loaded": return &"CarryIdle"
		&"build": return &"Build"
		&"rev": return &"Rev"
	return super._clip_for(kind)

func _pace(kind: StringName, clip: StringName) -> float:
	if kind == &"carry": return super._pace(&"run",clip)
	if kind == &"build" and _value > 0.0:
		return clampf(player.get_animation(clip).length/(2.0*_value),0.75,1.5)
	return super._pace(kind,clip)
