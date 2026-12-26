---
name: chest-and-crafting
description: "Plan and verify Minecraft container transfers, player hotbar swaps, deposits and table crafting through a compatible local MCA client. Distinguish ordinary storage from ordered turtle feeds."
---

# Chest transfers and crafting

Use this for player inventories. A turtle's 16-slot inventory has different indexing and crafting semantics. These method names come from a previous MCA client. Discover the capability on the active profile before any authorized operation. During an offline review, use an exported inventory only.

## Identify the inventory

1. Measure dimension, reach, line of sight and the intended container. Record the current screen, hand, cursor stack, number of storage slots and menu synchronization ID. If anyone else is using the station or an unrelated screen is open, pause.
2. For a permitted open operation, wait for the **actual** container screen before clicking. Treat slot IDs as menu indices. Rebuild the mapping after any screen change. A three-row chest, six-row double chest and crafting table all place the player section differently.
3. Compare the exact item ID and relevant components. Keep named, filled or reserved items separate from ordinary cargo. Check count limits and available room in both directions. Include a clear cursor and a free return slot in the plan.

## Transfer method

- For ordinary shared storage, an authorized `QUICK_MOVE` can relocate as much as fits. Record player and container counts before and after. Do not assume a whole stack moved. Confirm both deltas cancel.
- For an ordered mill input, reconcile every slot against the current one-based loading manifest. Convert to the current menu's index convention **once**. Move an exact quantity into the matching slot. Do not sort the chest or compact across tickets. Keep a lane locked while either machine has an open job. Taking output can signal pickup.
- A quick-bar `SWAP` button is a hotbar index in clients with that convention. The other slot is a menu slot. Confirm both the bound screen and the selected stack after swapping. Keep the recovery bucket, pocket, food and protective equipment available.
- Stop on partial transfers, unexpected item changes, close events or a nonempty cursor. Before retrying, re-read all affected slots so a delayed reply cannot duplicate the move.

## Craft

Check learned recipes, table reach, spare output capacity and input totals. For table recipes, wait for the crafting screen. A legacy `craft.open_table` reply could say false on a successful open. The player inventory grid handles only recipes that fit 2 × 2. Make one batch first and compare physical input and output deltas even when `craft.item` returns a success count.

| Example | Input | Output |
| --- | --- | --- |
| Sticks | 2 matching planks | 4 sticks |
| Torches | 1 coal or charcoal and 1 stick | 4 torches |
| Iron pickaxe | 3 iron ingots and 2 sticks at a table | 1 pickaxe |

Verify any custom server recipes separately. Check the cursor and crafting grid before closing. Confirm the resulting inventory, leftovers and selected tool. Leave an uncertain session for inspection with the exact observed counts.

## Sample ordered feed

Suppose ticket A needs 12 logs in slot 1, slot 2 must be empty and ticket B needs five logs in slot 3. Observing 10, 0 and 5 means add two to slot 1. Observing 17, 0 and 0 has the same aggregate as the target but fails the slot check. A blank observation for slot 2 is unknown until measured. Capture the count and item in every physical slot before authorizing a load.
