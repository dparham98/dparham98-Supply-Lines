# Production queue

Item 6 of the Gemini HUD suggestions, asked for on 2026-12-01. The user's rule: "queued units will be unspent until it is their turn to build to avoid refund problems with full depots". Before this, every queued job was paid for when it was queued. Cancelling one refunded its price into a stockpile that might be full.

## Paying when it starts

This applies to every building with a queue:

- the Barracks, Tank Factory, Academy and Dragon Yard;
- the Depot (truck, Cargo vehicle, train);
- the Keep (Forester, Warhound, train, Sky-Pavilion).

The rules:

- **A job is paid for when it starts.** A job queued into an empty queue starts at once, so it is paid at once, as before. A job queued behind others costs nothing until it reaches the head of the queue. The message line says "Infantry queued at Barracks; paid when it starts."
- **The click still checks the price.** The tile, its hint and its refusal are unchanged ([SHORTFALL_WARNINGS.md](SHORTFALL_WARNINGS.md)): a job is refused when the payer couldn't pay for it now, the queue is full, or a Knights side has no housing for it.
- **Housing is held from the click.** A queued Knights unit counts towards housing from the moment it is queued, as before. So five queued Warhounds can't be followed by a Forester the side has no room for.
- **A head that can't be paid waits.** When the job at the head can't be paid for, it waits:
  - it makes no progress;
  - the building's line says "waiting for 40 more energy", and its panel "Waiting · Infantry" with "40 energy";
  - the alert feed tells the player once, as a refused purchase is told ("Not enough Energy");
  - it starts as soon as the payer can pay.

  A production building pays from whichever covering Depot can, as a click does ([PRODUCTION_BATCH.md](PRODUCTION_BATCH.md)). A Depot or Keep pays from its own stock.
- **Power and the brazier.** These are unchanged ([PRODUCTION_POWER.md](PRODUCTION_POWER.md)). A unit's base cost is paid when it starts. The extra for power above 1x is drawn while it prints.

## The AI and defeat

- **The AI counts queued jobs as spent.** Before, a queued job's price left the stockpile at once, so the AI's next "can I afford it?" saw less. Now queued jobs wait to be paid, so both AIs ask `spare(source, kind)`: the stock less what its own queue and the production buildings it pays for still owe (`unpaid_cost()`). It still leaves the iron its next building needs.
- **Defeat counts only paid jobs.** A side with no units isn't beaten while a paid job is coming. A job waiting to be paid counts only if the side could pay for something, through the same funds checks as before (`skirmish.gd`). Otherwise a stuck queue would keep a beaten side in the game.

## Taking a job out

- **Queued jobs.** A job that hasn't started cancels for nothing: no refund, because nothing was spent. This includes a head that waits to be paid. A queued Knights unit frees its housing. A queued train forgets its chosen line, and a queued Sky-Pavilion its site.
- **The job in progress** is paid for, so it can't be taken out from the strip. A Depot's or Keep's Cancel production still cancels it for a full refund, as before ([DEPOT_MODEL.md](DEPOT_MODEL.md)). Cancel production on a head that is waiting to be paid refunds nothing.
- **Capture** of the paying Depot clears the queue as before. Only the head was paid for, so only it is lost.

## The queue strip

Under the selected building's progress bar, `Production/Queue` in `skirmish_hud.tscn` shows the queue as pictures. The saved node `scripts/ui/queue_strip.gd` draws it:

- **The head:** first, edged gold, with a cyan progress line along its foot. While it waits to be paid it is edged orange and dimmed.
- **Queued jobs:** then each one behind it, dimmed, since they aren't paid for yet.
- **Free places:** a dashed empty slot for each, up to the queue's limit: five for a production building, three for a Depot and Keep.
- **The hint** over a slot names the job and says whether it is paid for: "in progress · paid for", "waiting for 40 more energy", or "queued · not paid for until it starts".
- **A click** on a job that isn't paid for takes it out, and its hint says so. Only your own side's queue answers clicks: not an enemy's, and not while spectating.

The progress line above it reads "62% · 4 s left" (with the brazier's note, where it has one) or, while the head waits, "Waiting · Infantry" with "40 energy", short enough to fit beside the name. It used to read "62% · 1 more queued".

## Code

- **`scripts/production/production_building.gd`:**
  - `head_paid` and `waiting_for`;
  - `request_unit` pays only into an empty queue;
  - `_pay_head` pays when the job starts;
  - `can_cancel_queued` and `cancel_queued`;
  - `seconds_left`.
- **`scripts/gameplay/depot.gd`:**
  - `_queue_job`, `_pay_head` and `job_cost`;
  - `can_cancel_queued` and `cancel_queued`;
  - `_forget_job`, which keeps `train_lines` in step;
  - `_drop_current`, which refunds only a job that was paid for.
- **`scripts/gameplay/keep.gd`:** the same for the Keep's units, trains and Sky-Pavilions; `_forget_job` also drops a pavilion site.
- **`unpaid_cost()`** on production buildings, Depots and Keeps: what their queued jobs still owe.
- **`scripts/ai/enemy_player.gd`:** `spare`, used by both AIs (`knights_player.gd` too) before they queue.
- **`scripts/gameplay/skirmish.gd`:** the defeat check counts a queued job only once it is paid for.
- **`scripts/gameplay/skirmish_hud.gd`:**
  - `show_hub_queue` and `show_queue` fill the strip;
  - the strip's `slot_pressed` calls `cancel_queued`.

## Tests

`tests/production_queue_test.gd` checks:

- **A Cyborg Barracks:**
  - three queued Infantry cost only the first;
  - the strip shows three jobs of five, and its tips;
  - a click on the paid head does nothing, and a click on the third takes it out for free;
  - with no energy the second waits, says what for, is told once in the alert feed, makes no progress, and pays and starts when the energy comes;
  - a click takes out a waiting head for free;
  - an enemy's queue doesn't answer clicks.
- **A Depot:**
  - only the first Cargo vehicle is paid for;
  - a queued one goes for free;
  - Cancel production refunds a job that started and nothing for one that waits.
- **A Keep:**
  - queued Warhounds hold housing, and taking one out frees it;
  - a Warhound waits for food, then pays;
  - taking out a queued train or Sky-Pavilion drops its line or site, and leaves the others in step.
- **What is owed:**
  - two queued Infantry and a Cargo vehicle owe their prices;
  - the AI's `spare` takes them off the stock;
  - with no units and no funds, a paid job keeps the side in the game, and a job waiting to be paid doesn't.

These tests were updated for the new rule: `depot_test`, `skirmish_test`, `arthurian_faction_test`, `production_batch_test`, `production_power_test` and `selection_panels_test`.

## Play-test

1. Queue five Infantry at a Barracks.
   - Only the first is spent.
   - The strip shows five pictures.
   - Clicking the third takes it out, and the stock doesn't change.
2. Let the Depot run low while the queue runs.
   - The next unit waits.
   - The panel says what for, and the alert feed tells you once.
   - It starts when the energy arrives.
3. With a full Depot, queue units and take some out.
   - Nothing is refunded, so nothing is lost to the full Depot.
4. At a Keep, queue Warhounds with little housing left.
   - Taking one out frees its housing.
