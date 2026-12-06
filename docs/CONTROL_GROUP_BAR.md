# Control group bar

The owner asked on 2026-12-06 for control groups to show in the HUD as in StarCraft II, and to be set there by right-clicking.

## The tabs

- **Where:** a row of nine tabs just above the console, over the Info column, one per group key (1–9).
- **What each shows:**
  - its key, top left, as the Input Map has it;
  - the picture of its lead unit, the first of its first type, whose card a recall opens on (a building's picture for a group of buildings);
  - how many it holds, bottom right.
- **Empty tabs** are dim, with only their key.
- **The current group:** the tab whose group is exactly what is selected is outlined in gold.
- **The hint** lists what the group holds by type ("3 Tank, 1 Deforester") and how to use the tab.
- **Spectating:** no tabs show.

## Using them

- **Click** a tab: selects its group, as its key does. A second click soon after centres the camera on it, as a second press of the key does.
- **Right-click** a tab: makes the selection that group, as Ctrl with its key does. Units, or with no units selected the selected buildings or construction sites, as with the key. The right-click is not taken as a map order. With nothing selected it leaves the group as it is.
- The keys work as before: a key recalls its group, Ctrl with it saves the selection.
- A unit or building lost from a group leaves its count at once.

## Code and checks

- **Scene:** `ControlGroups` in `scenes/ui/skirmish_hud.tscn`, with tabs `Group1`–`Group9`. Each tab has `Key`, `Count` and `Current` (the outline), in the portrait slots' style.
- **`skirmish_hud.gd`:**
  - `update_control_groups()` fills the tabs each frame, and only when a group or the selection changes;
  - `pick_group()` (click) and `_on_group_tab_input()` (right-click);
  - `show_image()` is the portraits' picture-and-tint code, shared with the tabs.
- **`selection_manager.gd`:** `members_of()` reads a group's standing members without changing it. `save_group()` and `recall_group()` are the keys' own.
- **`tests/control_group_bar_test.gd`** (headless) checks:
  - nine dim tabs on keys 1–9, above the console and over the Info column;
  - a right-click making the selection a group, without moving the units, and the count, picture, outline and hint;
  - a click selecting the group;
  - a right-click with nothing selected leaving the group alone;
  - Ctrl+1 filling tab 1;
  - a lost member leaving the count;
  - the Depot as a group;
  - no tabs while spectating.

Needs a human play-test for the feel.
