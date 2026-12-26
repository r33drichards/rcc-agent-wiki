# Verona in the End · last verified state

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)

**Stay disconnected.** The owner's last instruction was to assemble this handoff offline. Nothing here grants permission to reconnect to Minecraft, move the player, issue turtle commands, spend currency or deploy code. Wait for the owner to resume in a later session. The rebuild below works on a clean machine without Minecraft, a login or the previous chat.

## What to finish

Build the approved Della Torre villa on the claimed outer End island in ReconnectedCC. Keep its two open courts usable. Commission a repeatable moss → podzol → dirt farm in the west court. Finish the underground utilities, turtle workshop, network and island lighting. The current obstacle is **material delivery to three partly filled chests**.

The last construction survey was taken at **2026-12-24 04:43:49 UTC**. The last supply run reached Chiswick and disconnected during a search for shells. Later client sessions included a return to Verona, with no newer verified construction survey. Current position, inventory, machine activity, receipts and server state are unknown. Do not assume the player is still at either home.

| Work | Last evidence | What remains |
| --- | --- | --- |
| Site and design | Home saved, site claimed, plan approved. Nine permanent utility pads complete. | Keep two ladder mouths clear. Check the claim and orientation before work. |
| Three construction crews | Three mills and three builders paired and last seen docked. West tickets 1–6 matched all **3,886** targets. No recorded mismatches. | **14,685** placements remain out of 18,571. Next three loads cover 6,170. |
| Logistics | End stone, cobble, recipe fuel and some other raw inputs staged for the next wave. Movement fuel recorded aboard all three. | Recount. Last gap was **1,051 mud, 396 mangrove logs and 673 bamboo**. Two cargo shulkers were requested. No purchase or delivery verified. |
| Power and materials | Six quarry cuts delivered 4,788 End stone. Recorded output includes 2,348 cobblestone. Lava, smelting, kelp and bamboo tested. | Reopen two utility bays after the floor pass, audit both rigs and restart production in measured batches. |
| Dirt | Three pilot conversions delivered 69 dirt. Both west chests placed. | Move the original garden turtle once the west roof and transfer corridor are clear. Test its buffered cycles. |
| Controls | Desk and pocket computer tested with all three pairs. Five CrabCraft nodes passed SQLite and worker checks. Workshop made the construction fleet. | Recheck while loaded. Test repeat workshop production and replenish inputs. |
| Lighting | 316 torches recorded cumulatively. North pass verified. | Remeasure the far boundary, outer rim, ledges, utility areas and completed villa. Island-wide protection is unverified. |

## Reproduce the plan now

Clone the repository or download and extract its ZIP. Use Python 3.11 or newer with assertions enabled. From the repository root run

```sh
cd verona
python3 -B rebuild.py
python3 -B test_offline.py
```

Expect a **PASS** for the historical indices, ordered mill inputs and all six route files. The six tests should end with **OK**. Open `out/Verona.html` locally for a floor-by-floor plan, historical progress and chest loads. Read `out/remaining.json` for exact quantities. Files are local and static. Keep the previous output by renaming `out/` before another build.

| Read next | Use it for |
| --- | --- |
| [01 · Construction](Construction.md) | Cargo, fresh checks, chest order, movement fuel, dispatch, interrupted work and finish criteria |
| [02 · Systems](Systems.md) | Ladders, services, dirt, workshop, CrabCraft and lighting |
| [03 · Reproduction](Rebuild.md) | Design sources, coordinate frame, owner-side file map, recovering evidence from scratch and optional overlay |
| [04 · Reconcile](Reconcile.md) | Compare a new, private block survey and chest counts offline without overwriting the historical baseline |
| [05 · Fill list](../verona/05-Fill.csv) and [06 · Movement](../verona/06-Movement.csv) | Historical one-based slot gaps and corrected fuel estimates, readable without Python |

## First actions only after the owner permits a return

1. Use the owner's existing authenticated profile and approved controls. Check dimension, health, armor, inventory, focus and nearby activity before any motion. Restore pause-on-focus-loss if needed. Preserve the chestplate, carved pumpkin, spare water and pocket computer. Stop for manual input, chat, open screens or nearby players. No sleep loop, elytra shopping, extra cod run or pumpkin overlay.
2. Reconcile carried boxes and purchase history before touching funds. Locate all workers and inspect physical docks and journals before leaving them or authorizing work. Take a **fresh** survey. A stale radio reply, a planned load or a missing sample proves nothing about the blocks.
3. Recompute the slot deficits, secure the missing materials, then inspect again just before dispatch. Prefer finishing West first to free its garden. Separate crew paths allow parallel work only after all checks pass and somebody can keep them loaded.
4. Record the new timestamp, actual receipts, completed tickets, mismatches, chest slots, poses, fuel and tasks left. Keep private observations with the owner.

**Public scope.** All positions are local to the approved building. Account details, absolute coordinates, private identifiers, pairing material, launch secrets, server addresses, raw logs and unrelated players' records are intentionally absent. The repository contains a design compiler, historical evidence and inspection tools. Existing paired devices and private access are needed to operate the real site.

[Home](../README.md) · [Status](Status.md) · [Build](Construction.md) · [Systems](Systems.md) · [Rebuild](Rebuild.md) · [Survey](Reconcile.md) · [Skills](Skills.md)
