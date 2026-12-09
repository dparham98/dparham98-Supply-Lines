extends Node3D
## One straight run of a King's Road (docs/KINGS_ROADS.md), saved in scenes/gameplay/road_segment.tscn: a Sovereign
## Marquetry timber-parquet strip from this node along its +Z, with a circular Art Deco sunburst roundel at each end so
## runs meet at any angle without a gap or z-fighting.
const TeamPaint = preload("res://scripts/components/team_paint.gd")
## Lays the run from `from` to `to` on the ground.
func set_span(from: Vector3, to: Vector3) -> void:
	var run := Vector3(to.x-from.x,0.0,to.z-from.z)
	var length := run.length()
	var jitter := fposmod(sin(from.x*12.9898+from.z*78.233+to.x*39.346+to.z*11.135)*43758.5453,1.0)*0.0014
	global_position = Vector3(from.x,0.0,from.z)
	rotation = Vector3(0.0,atan2(run.x,run.z),0.0)
	$Strip.position.y = jitter
	$Strip.scale = Vector3(1.0,1.0,maxf(length,0.001))
	$Strip.visible = length > 0.01
	$Strip.set_instance_shader_parameter(&"span_length",maxf(length,0.01))
	$Start.position.y = 0.032+jitter
	$End.position = Vector3(0.0,0.034+jitter,length)
## Tints the road's luminous centerline conduit and sunburst junction cabochons to `team`'s faction color.
func set_team(team: String) -> void:
	var paint := TeamPaint.paint_for(team) as StandardMaterial3D
	var color := paint.albedo_color if paint != null else Color(0.16,0.45,0.95,1.0)
	$Strip.set_instance_shader_parameter(&"team_color",color)
	$Start.set_instance_shader_parameter(&"team_color",color)
	$End.set_instance_shader_parameter(&"team_color",color)
## A planned road's piece (docs/KINGS_ROADS.md): only the strip shows, in `tint`, so overlaps don't darken it.
func show_as_plan(tint: Material) -> void:
	$Strip.set_surface_override_material(0,tint)
	$Start.visible = false
	$End.visible = false
