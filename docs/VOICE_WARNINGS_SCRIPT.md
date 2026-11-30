# Supply Lines: Warning Voice-Over Script

The voice actor reads the **Line** column. Save each take under the name in the **File** column.

## Recording notes
- Export: MP3, 44.1 kHz, mono, 192 kbps, with about 0.2 s of silence before and after each line.
- Tone: a calm, clipped military radio operator. Each line should be urgent but never shouted.
- Record 2 takes of every line, saved as `_a` and `_b` (for example `vo_unit_lost_a.mp3`). The game can switch between the two takes so repeats sound less mechanical.
- The in-game text names specific units, numbers and buildings. The spoken lines stay generic so that one recording fits every case, and the on-screen text keeps the details.

---

## 1. Combat and losses
| # | File | Line | Plays when |
|---|---|---|---|
| 1 | `vo_unit_lost` | "Unit lost." | One of the player's units dies |
| 2 | `vo_unit_lost_alt` | "We've lost a unit." | Alternate wording |
| 3 | `vo_under_attack` | "We're under attack!" | A friendly unit or building is hit |
| 4 | `vo_base_under_attack` | "Our base is under attack!" | A building is hit (optional variant) |
| 5 | `vo_track_destroyed` | "Track destroyed." | A rail piece is destroyed |

## 2. Fuel
| # | File | Line | Plays when |
|---|---|---|---|
| 6 | `vo_out_of_fuel` | "Vehicle out of fuel." | A vehicle runs dry |
| 7 | `vo_no_fuel_range` | "Not enough fuel to leave Depot range." | A vehicle is stopped at the edge of Depot range |

## 3. Construction
| # | File | Line | Plays when |
|---|---|---|---|
| 8 | `vo_builders_stopped` | "Construction halted. Builders need resources." | A build site stalls |
| 9 | `vo_site_needs_materials` | "The site needs more materials." | A stall because materials are missing |
| 10 | `vo_cannot_pay_labor` | "The Depot can't pay for construction." | A stall because energy or food can't be paid |
| 11 | `vo_no_trees` | "No trees to fell there." | A fell order finds nothing to cut |
| 12 | `vo_path_open` | "The way is already clear." | A fell order on an open path |
| 13 | `vo_terrain_blocked` | "That terrain is blocked." | An order is given on blocked ground |

## 4. Refused purchases (general)
| # | File | Line | Plays when |
|---|---|---|---|
| 14 | `vo_cant_train` | "Unable to train unit." | A unit is refused, as the lead line |
| 15 | `vo_cant_build` | "Unable to build." | A building, vehicle or train is refused |
| 16 | `vo_queue_full` | "Production queue is full." | The queue is at its limit |
| 17 | `vo_no_depot_coverage` | "No friendly Depot covers that building." | Production has no Depot in range |
| 18 | `vo_depot_cant_pay` | "The Depot couldn't pay for it." | A payment fails |
| 19 | `vo_need_housing` | "Not enough housing. Build a House near a Keep." | A Knights unit is short of housing |
| 20 | `vo_cant_research` | "Not enough resources for research." | The Temple of Science refuses research |
| 21 | `vo_wrong_building` | "That unit isn't made here." | The wrong building is asked for a unit |

## 5. Not enough of a resource
These can play after #14 or #15, or on their own.

| # | File | Line |
|---|---|---|
| 22 | `vo_need_food` | "Not enough food." |
| 23 | `vo_need_wood` | "Not enough wood." |
| 24 | `vo_need_energy` | "Not enough energy." |
| 25 | `vo_need_iron` | "Not enough iron." |
| 26 | `vo_need_coal` | "Not enough coal." |
| 27 | `vo_need_resources` | "Insufficient resources." (general fallback) |

## 6. Builder and stockpile
| # | File | Line | Plays when |
|---|---|---|---|
| 28 | `vo_builder_out_of_range` | "The builder must stay selected and inside stockpile range." | A build order is invalid |
| 29 | `vo_stockpile_short` | "The stockpile lacks the resources." | Construction, generator or mine payment fails |
| 30 | `vo_storage_nearly_full` | "Depot storage nearly full." | A Depot reaches 90% capacity (the map overlay warning) |

## 7. Gathering and rails
| # | File | Line | Plays when |
|---|---|---|---|
| 31 | `vo_need_coal_mine` | "Build a Mine on the coal seam first." | Gathering coal with no mine |
| 32 | `vo_need_iron_mine` | "Build an Iron Mine on the deposit first." | Gathering iron with no mine |
| 33 | `vo_maglev_piece` | "Maglev track is laid piece by piece from the Build page." | Trying to plan rail |

---

**Total: 33 lines, or 66 files with two takes each.**

Lines 1, 3, 6, 8, 14–16, 22–27 and 30 are the ones players will hear most often. If recording time is limited, do those first.
