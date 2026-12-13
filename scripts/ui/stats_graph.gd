extends Control
## The score screen's graph (docs/END_SCREEN.md): one of MatchStats' series over the match, a line for each side
## in its team colour, with the time along the bottom and the values up the left.
const TeamColors := preload("res://scripts/units/team_colors.gd")
## Series -> its title.
const SERIES := {"army": "Army", "workers": "Workers", "buildings": "Buildings", "stock": "Resources held", "collected": "Resources collected"}
const MARGIN := Vector2(64,28)
const GRID_COLOUR := Color(0.72,0.52,0.26,0.25)
const TEXT_COLOUR := Color(0.78,0.75,0.66)

## MatchStats.timeline.
var timeline: Array[Dictionary] = []:
	set(value):
		timeline = value
		queue_redraw()
var series := "army":
	set(value):
		series = value
		queue_redraw()
		series_changed.emit(value)

signal series_changed(name: String)

func _ready() -> void:
	resized.connect(queue_redraw)

## The top of the axis: the highest value either side reaches, rounded up so each of its four steps is a round
## number (at least 1).
func top() -> float:
	var highest := 1.0
	for point in timeline:
		for team in ["player","enemy"]: highest = maxf(highest,float(point.get(team,{}).get(series,0)))
	# Four lines up the axis, each a round number.
	var tick := highest/4.0
	var power := pow(10.0,floorf(log(tick)/log(10.0)))
	for factor in [1.0,2.0,3.0,4.0,5.0,6.0,8.0,10.0]:
		if tick <= power*factor + 0.0001: return maxf(4.0,power*factor*4.0) if power >= 1.0 else 4.0
	return highest

func _draw() -> void:
	var font := get_theme_default_font()
	var area := Rect2(Vector2(MARGIN.x,8),size-Vector2(MARGIN.x+12,MARGIN.y+8))
	if area.size.x <= 0 or area.size.y <= 0: return
	var length: float = timeline[-1].t if not timeline.is_empty() else 0.0
	var highest := top()
	for i in range(5):
		var y := area.end.y-area.size.y*i/4.0
		draw_line(Vector2(area.position.x,y),Vector2(area.end.x,y),GRID_COLOUR,1.0)
		draw_string(font,Vector2(0,y+5),_short(highest*i/4.0),HORIZONTAL_ALIGNMENT_RIGHT,MARGIN.x-10,13,TEXT_COLOUR)
	for i in range(5):
		var x := area.position.x+area.size.x*i/4.0
		draw_line(Vector2(x,area.position.y),Vector2(x,area.end.y),GRID_COLOUR,1.0)
		draw_string(font,Vector2(x-30,area.end.y+20),_clock(length*i/4.0),HORIZONTAL_ALIGNMENT_CENTER,60,13,TEXT_COLOUR)
	if timeline.size() < 2 or length <= 0.0: return
	for team in ["enemy","player"]:
		var line := PackedVector2Array()
		for point in timeline:
			var value := float(point.get(team,{}).get(series,0))
			line.append(Vector2(area.position.x+area.size.x*point.t/length,area.end.y-area.size.y*value/highest))
		draw_polyline(line,TeamColors.of(team).lightened(0.15),2.5,true)

static func _short(value: float) -> String:
	if value >= 10000: return "%dk" % roundi(value/1000.0)
	if value >= 1000: return "%.1fk" % (value/1000.0)
	return str(roundi(value))

static func _clock(seconds: float) -> String:
	var whole := int(seconds)
	return "%d:%02d" % [whole/60,whole%60]
