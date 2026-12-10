# End screen

Asked for on 2026-12-10: a victory and a defeat screen, and the match's important numbers at the end of the game.
It follows StarCraft: a banner over the game when the match is decided, then a score screen with tabs for both sides.

![The victory banner](images/end_victory.jpg)

(The numbers in these pictures were filled in by hand.)

## The banner

A moment (1.5 s) after the skirmish has an outcome, the banner comes up over the game, which goes on under it:

- **VICTORY** in gold or **DEFEAT** in red, from the player's side. In a spectated match it is **WEST WINS** or
  **EAST WINS**; an outcome line that names neither side reads **MATCH OVER**.
- Why: the outcome line without its title ("The enemy has nothing left.").
- The map and how long the match took ("Two Lakes · 14:52").
- **Score screen** (S), **Keep playing** (Esc) and **Main menu**. In a test of a map from the map editor the last is
  **Back to editor** (docs/MAP_EDITOR.md).

The frame is the player's faction's, as on the main menu.

## The score screen

![The score screen's Summary](images/end_summary.jpg)

Both sides side by side, each in its team colour, under the title, with the sides' names and factions and the
match's length. The tabs, chosen by clicking or with the keys **1** to **5**:

| Tab | Shows |
| --- | --- |
| Summary | Units made, lost and killed; buildings built, lost and razed; resources collected and spent; the largest army and the most workers. The better of each pair is brighter. |
| Units | Every kind of unit either side made, lost or killed, with its portrait: how many of each, for each side. |
| Buildings | The same for buildings: built, lost and razed. |
| Resources | Energy, iron, wood, coal and food: how much each side collected, spent, and held at the end. |
| Graphs | Army, workers, buildings, resources held and resources collected over the match, a line for each side. |

![The Graphs tab](images/end_graph.jpg)

Along the foot: **Watch replay** (when the match is being recorded: the replay is saved there and then and opens in
the replay viewer, docs/REPLAYS.md), **Rematch** (the same map and sides again), **Keep playing** (Esc) and
**Main menu**. Kept playing, a **Score screen** button at the top of the window brings the numbers back.

## Where the numbers come from

`scripts/gameplay/match_stats.gd`, the end screen's `Stats` node, keeps them from the start of the match until the
skirmish has an outcome; then they stop, clock and all. Every skirmish with the HUD has it
(`scenes/ui/skirmish_hud.tscn` holds `EndScreen`).

- **Units and buildings** are looked over four times a second. What is there at the start counts as starting units,
  not as made. A unit that turns up later was made, a building that turns up later was built (a finished
  construction site is a new building). One that leaves the map with no health left was lost by its side, and killed
  or razed by the other; a building is lost by the side that owned it then, so a captured one is lost by its new
  owner. Units that leave the map alive (into a transport, say) count as neither.
- **Resources** are counted from what each side holds: its Depots' and Keeps' stock, its vehicles' and trains' loads,
  its crates and what its workers carry. What that gains is collected, and what it loses is spent, so goods carried
  between a side's own stores count as neither. Stock lost with a destroyed store or vehicle counts as spent, and
  gains and losses within the same quarter-second partly cancel, so collected and spent are a little under the
  true figures in a busy economy.
- **Graphs** take a point every 5 s and one at the end: each side's army (fighting units), workers, buildings,
  resources held and resources collected so far.

No player is named for kills: what a side killed is what the other side lost.

## Code

- `scenes/ui/end_screen.tscn`: the banner, the score screen and its tabs, laid out in the scene; the rows of each tab are filled
  in when the score screen opens.
- `scripts/ui/end_screen.gd`: the banner, the tabs and the buttons.
- `scripts/ui/stats_graph.gd`: the graph.
- `scripts/gameplay/match_stats.gd`: the numbers.

## Checks

`tests/end_screen_test.gd`, on the balanced map: starting units are not made and a unit added later is; a unit
killed is lost and killed, a building destroyed (a mine taken by the enemy) is lost and razed; iron deposited is
collected, iron spent is spent, iron moved into a worker's hands is neither; the outcome stops the numbers and the
clock, and the banner follows with VICTORY, the reason and the length; S opens the Summary with the kill counted, the
Units tab lists the kinds, keys 1 to 5 show one tab each, the graph has its points and its series buttons work; Esc
keeps playing with the Score screen button, which brings the numbers back; a DEFEAT line reads as a defeat, in red.
