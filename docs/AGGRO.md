# Aggro: how units answer a hit

Asked for on 2026-12-06: "Units should have responses to aggro. If they are shot by a unit they can't see, then they run away. If they can see the unit, then they try to engage. We can make aggro work approximately like starcraft."

Before this, a unit that was hit did nothing about it unless the attacker was already in its range. Only the Forester Maiden reacted: she runs ([ROUND3_PLAYTEST_FIXES.md](ROUND3_PLAYTEST_FIXES.md)), and she still does.

The distances below are a play-test starting point.

## What a hit unit does

- **Standing idle:**
  - **It sees the attacker and can hit it:** it attacks it ("Fighting back"). It chases it, but gives up ("Gave up the chase") once it is 24 m from where it stood with the target out of its range (`UnitStats.aggro_leash`), or as soon as its side loses sight of the target.
  - **It can't see the attacker, or can't hit it:** it runs, as the Maiden does. It heads for the Keep or pitched Hearth-Wain whose range it stands in, else 16 m straight away from the attacker (`flee_distance`). Once nothing has hit it for 5 s (`flee_seconds`) it stands idle where it is.
  - **Hit again while running:** if it now sees the attacker and can hit it, it turns and fights; if not, it runs on.
- **On attack-move:** it turns on an attacker it sees and can hit, even out of range. Once that fight ends, it goes on to where it was sent. It doesn't run from an attacker it can't see.
- **On any other order** (move, gather, build, follow, attack…): it keeps to its order. Workers keep working while the army answers for them (see below).
- **Already firing at something in range:** it keeps firing at it.

## "Sees the attacker"

- **Fog maps** (Two Lakes, the balanced map): the attacker must be in the side's own sight, from its units and buildings.
  - The flash of a shot shows the shooter for 1.2 s ([FOG_OF_WAR.md](FOG_OF_WAR.md)), but that alone doesn't count.
  - So a unit hit by a Bastion or Grenadier firing from beyond its side's sight runs, even though the flash shows where the shot came from.
  - The one exception: if the flash shows an attacker inside the hit unit's own range, it fires back.
- **First Contact** (no fog): everything not hidden is seen. Units run only from what they can't hit, or from attackers hidden by Mist or camouflage.

## Allies join in

- When a unit is hit, idle allies within 12 m of it (`UnitStats.aggro_help_radius`) that see the attacker and can hit it attack it too.
- They follow the same leash.
- This happens whatever the hit unit was doing, so a worker shot while gathering gets help from soldiers idling nearby.
- A hit unit calls for help at most once a second.

## Who doesn't react

- **The Forester Maiden** keeps her own rule: she runs on any order but an attack, and goes back to her work afterwards.
- **Trains** keep to their rails.
- **Air Balloons and Sky-Pavilions** keep flying where they were sent.
- **Cargo vehicles and Hearth-Wains** keep to their work while deployed, packing or unpacking, or on a supply route. Idle, they run.
- **Units out of fuel** don't move.
- **Unarmed units** (Depot trucks, Cargo vehicles, Grail Sentinels) and units that can't hit the attacker run. A Warhound hunts only Maidens, so it runs from anything else.
- **A player's attack order has no leash.** Only a chase a unit began by itself gives up.

## Code and checks

- **`scripts/gameplay/unit_agent.gd`:**
  - `provoked_by(attacker)` is called by every hit, from `CombatResolver.strike` and `strike_at` and from `aux_bullet.gd`;
  - `_answers` decides fight or run;
  - `_engage` starts the fight;
  - `_gives_up_chase` is the leash;
  - `_run_from` is the run (shared with the Maiden);
  - `_call_for_help` and `answer_call` bring in allies;
  - `sees_attacker` is sight without the flash.
- **`reacts_to_aggro()`** says whether hits move a unit at all. Cargo vehicles and Air Balloons override it.
- **`scripts/gameplay/fog_of_war.gd`:** `in_sight(team, point)` reads a copy of the side's sight, taken before the flashes are stamped.
- **`scripts/units/unit_stats.gd`:** `aggro_leash` (24 m) and `aggro_help_radius` (12 m). Units without stats (Depot truck, Cargo vehicle) use the defaults.
- **`tests/aggro_test.gd`** (headless, First Contact and Two Lakes) checks:
  - fighting back, from a direct call and from a real shot;
  - the ally who joins in, and the one too far off;
  - the unit on a move order keeping to it;
  - the 24 m leash, and no leash on an ordered attack;
  - attack-move going on after the fight;
  - the Depot truck running, and the deployed Cargo vehicle staying put;
  - on Two Lakes, the run from a Tank shown only by its flash, the neighbour not going after it, and the turn to fight once a Scout sees the Tank.

## Not done

- **Hold position:** there is no Hold Position command yet. A unit standing guard will chase up to its leash.
- **Going back:** after a chase a unit stays where it gave up; it doesn't walk back to where it stood.
- **Buildings:** a hit building doesn't call for help.
