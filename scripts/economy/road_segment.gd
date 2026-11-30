extends Node3D
## One straight run of a King's Road (docs/KINGS_ROADS.md), saved in scenes/gameplay/road_segment.tscn: a strip from
## this node along its +Z, with a round joint at each end so runs meet at any angle without a gap. The stone is laid
## in world space, so where pieces overlap they match.
## Lays the run from `from` to `to` on the ground.
func set_span(from: Vector3, to: Vector3) -> void:
	var run := Vector3(to.x-from.x,0.0,to.z-from.z)
	global_position = Vector3(from.x,0.0,from.z)
	rotation = Vector3(0.0,atan2(run.x,run.z),0.0)
	$Strip.scale = Vector3(1.0,1.0,maxf(run.length(),0.001))
	$Strip.visible = run.length() > 0.01
	$End.position.z = run.length()
## A planned road's piece (docs/KINGS_ROADS.md): only the strip shows, in `tint`, so overlaps don't darken it.
func show_as_plan(tint: Material) -> void:
	$Strip.set_surface_override_material(0,tint)
	$Start.visible = false
	$End.visible = false
