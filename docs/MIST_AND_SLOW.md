# Mist and Slow

Item 14 of the balance handoff (`docs/BALANCE_IMPLEMENTATION_HANDOFF.md` on the balance branch), 2026-11-25. The owner chose the Grail Sentinel as the caster, paying from its healing reserve. Every number is a play-test starting point, in `assets/combat/spell_rules.tres` (`SpellRules`).

## Built on

This branch stacks on two Stage 2 branches:
- the upgrades branch (the Forge), and
- the Sentinel heal branch: the 200-point reserve, refilled only at Keeps.

It needs both merged first.

## Casting

Both spells go on the Grail Sentinel's card:
1. Press **Mist** (Q) or **Slow** (W), then click a point. Shift keeps the command armed.
2. One selected Sentinel that can cast walks to within **24 m** of the point (`cast_range`; 20 m until Round 3) and casts at once.
3. **Afterwards** (Gemini's Round 3 audit, 2026-11-30): a Sentinel that was attack-moving goes back to its attack-move, as it does after healing by itself, rather than standing idle behind the army. So does one healing by itself in the middle of an attack-move. This holds for Stimulus too, and when it can't reach the spot or no longer has the reserve. Cast from idle, or from any other order, it stays idle afterwards. `unit_agent._spell_done`; `tests/sunder_stimulus_camo_test.gd` checks it.

Round 3 added a third spell, Stimulus (E), and Forge research that costs coal: see `docs/ROUND3_SPELLS_AND_RESEARCH.md`.

**Cost:** the points come out of the healing reserve (`med_reserve`). So every cast means less healing.

**Greyed out:** a tile is greyed out with the reason when the Sentinel can't cast: not enough reserve, or Slow not yet researched.

## Mist

**Cost:** 40 points.

**Effect:**
- For 8 s, any unit inside an 8 m circle can be seen and targeted only from within 8 m of it, by either side.
- It works through sight, not pathing. Units walk in and out freely.
- **Where it applies** (`MistCloud.hides`):
  - `unit_agent.team_sees`, which every unit uses to pick targets, so it works on maps without fog too;
  - the fog of war's drawing of the other side's units for the viewer (`fog_of_war.gd`).
- Buildings are not hidden.

**Scene:** `scenes/gameplay/mist_cloud.tscn`, a low rolling holy mist (see Art).

## Slow

**Research:** at the Forge (Research.SLOW, `assets/research/slow.tres`): 100 F / 125 I / 75 C, 60 s (Round 3, `docs/ROUND3_KNIGHTS_COAL.md`; it was 100 F / 100 I). It is the Forge card's third tile, after Arms and Mail.

**Cost:** 25 points.

**Effect:** enemy units within 5 m of the point when it's cast move at 60% of their speed for 5 s (`unit_agent.apply_slow`, `speed_scale`).
- A second Slow on the same unit keeps the stronger factor and the longer time.
- Vehicles are slowed too. Trains, which move along track, aren't.

**Scene:** `scenes/gameplay/slow_field.tscn` shows a ground sigil for the 5 s (see Art).

## Decided here

- **Mist hides everyone:** it hides units of both sides inside it, not only the caster's. A Mist is cover, not a cloak.
- **One caster per click:** only one selected Sentinel casts, so a group doesn't spend all their reserves on one click.
- **Slow research price:** 100 F / 100 I and 60 s. The handoff gave no price.
- **Cast range:** 20 m. The handoff gave none. Round 3 set it to 24 m.

## AI

The Knights AI researches Slow and its Sentinels cast both spells. See `docs/KNIGHTS_AI.md` and `tests/ai_spells_test.gd`.

## Check

`tests/mist_slow_test.gd` (headless) covers:
- the Forge's Slow research;
- Mist's cost, and the hiding at 14 m and seeing at 7 m;
- the Mist's end after 8 s;
- Slow needing the research, its cost, and 60% on an enemy 3 m off but not on one 8 m off or a friend;
- the time rings following affected units outside the cast area, matching vehicle footprints, and disappearing on expiry or death;
- the reserve check;
- the card tiles.

## Art

Added on 2026-11-25. Gameplay scripts only set numbers; the looks are authored scenes that read them.

- **Grail Sentinel.** The gold grail follows the right hand. The pivoting blue hourglass sits on the original shield. The editable rig and actions are in `Blender/Characters/GrailSentinel/GrailSentinel.blend`.
- **Heal.** The golden stream runs from the cup to the patient's torso for as long as the Sentinel is healing. The wrist follows the patient using the rim center (`GrailLip`) and its outward direction (`GrailAxis`). A gold ripple on the patient marks each transfer of HP.
- **Mist.** The right-hand grail pours a pearl-white ribbon and gold sparks toward the cast point. A silver-gold ring outlines the 8 m concealment area as the low mist banks billow in. The translucent plumes and wisps leave the squad visible to its owner and thin during the final second.
- **Slow.** The Sentinel braces its left shield, flips the hourglass and sends a cyan-and-gold bolt into the turning ground sigil. A holographic hourglass rises and dissolves in the first 1.65 s. The sigil then dims. Every enemy caught in the initial burst carries two counter-rotating rings and falling blue sand for the duration of its Slow, even after it leaves the circle.
- Both spells take effect as soon as the cast succeeds. The delivery and impact scenes animate independently of the gameplay timer.
- **Cards** (`Blender/UI/SpellCards/render_spell_cards.py`, framed by `render_hud_images.gd -- spell_cards`):
  - `sl_mist.png`: a gold grail over a swirl of mist with gold motes.
  - `sl_slow.png`: the sigil with an hourglass standing in it.
  - `sl_research_slow.png`: the hourglass rising from an open book over a ring of the sigil. `show_upgrade_building` shows plain research as `research_<id>`.
- **Rendered check.** `tests/mist_slow_runtime_check.gd` captures delivery, full and thinning Mist, the hourglass impact, a slowed enemy leaving the circle, and continuous healing.
