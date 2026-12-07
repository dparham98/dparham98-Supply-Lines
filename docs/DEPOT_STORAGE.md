# Expanded Storage

Asked for on 2026-12-06: a new upgrade that can be researched. The first one adds 1,000 to a Depot's storage. It is researched at the Depot, and it upgrades only the Depot that paid for it.

The cost and time are a play-test starting point.

## Researching it

- **Where:** the Depot's card, on its own tile (**Research Expanded Storage**, key **S**). Keeps don't have it.
- **Cost:** 150 E and 100 I, paid by this Depot.
- **Time:** 45 s.
- **How it runs:** it is a job in the Depot's production queue, like a Depot truck or a train.
  - It is paid when it starts, and waits while the Depot is short.
  - Cancel production gives the cost back.
  - It takes a place in the queue: trucks, Cargo vehicles and trains queued behind it wait for it.
  - The queue shows it by name, with the Depot's picture.
  - If the Depot is captured while it runs, it is lost with the rest of the queue, as a paid truck is.
- **Several Depots selected:** a click on the tile queues it at the selected Depot with the shortest queue that can still take it.

## What it does

- **The paying Depot stores 1,000 more:** 2,000 becomes 3,000. Other Depots keep their storage until they research it themselves.
- **Once per Depot:** once done, its tile on that Depot is greyed out as researched, and the Depot's details line says how much it stores.
- **The energy ceiling:** a Depot set to no energy ceiling (the slider at its storage) stays at no ceiling. The slider's range grows with the storage.
- **If the Depot changes hands:** the room stays with the Depot.
- **The narrator** gives its research-complete line for your Depots.

## Code and checks

- **Data:**
  - `assets/research/depot_storage.tres` holds the name, cost, time and tooltip line;
  - `DepotRules.storage_research` points to it, and `DepotRules.storage_upgrade` is the room it adds (1,000).
- **`scripts/gameplay/depot.gd`:**
  - `STORAGE_JOB` is the queue job;
  - `request_storage_research()` and `storage_research_blocker()` queue it or say why not;
  - `_complete_storage()` adds the room;
  - `storage_researched` marks a Depot that has it.
- **`scripts/gameplay/skirmish_hud.gd`:**
  - `_storage_tile()` draws the tile;
  - `research_storage()` picks the Depot for a click;
  - `hub_job_name()` names it in the queue.
- **The tile:** `DepotStorage` in `scenes/ui/skirmish_hud.tscn`, slot 4, action `research_depot_storage`.
- **The card art:** `sl_research_depot_storage.png`, rendered from the Depot's far side by `render_hud_images.gd -- depot_storage`.
- **`tests/depot_storage_test.gd`** (headless, First Contact) checks:
  - the tile, its key, art and price;
  - payment by this Depot only, and no second queueing;
  - the queue's name for it, and the refund on Cancel;
  - the 45 s and the 1,000 more storage on the paying Depot only;
  - an energy ceiling of none staying at none;
  - stock past the old storage;
  - once per Depot;
  - the order going to the Depot that can take it when two are selected.

## Not done

- **Enemy AI:** the enemy AI does not research it yet.
- **More levels:** there is only one. More upgrades of this kind can be added in the same way, as more jobs on a Depot's card.
