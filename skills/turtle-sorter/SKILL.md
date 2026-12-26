---
name: turtle-sorter
description: "Plan or test per-container item sorting in CC:Tweaked with a stationary turtle. Check conservation, stack compatibility, capacity, peripheral identity and ordering."
---

# Sort one owned chest at a time

Use only on ordinary storage selected for sorting. Exclude ordered mill feeds, output barrels, workshop scratch containers, journaled transfers, paid deliveries and gift storage. Stop for open viewers, active hoppers, other writers or a job that depends on a particular slot.

## Capture the baseline

Inspect the inventory peripheral and record its stable identity and size. Two blocks can expose the same double chest. De-duplicate at the inventory level. Skip absent or empty sides explicitly. Snapshot every slot and the turtle's own starting contents. Treat item name plus stacking-relevant components as the identity. Two named, damaged or filled boxes are different cargo even when the base ID matches.

## Plan before extraction

1. Pick a deterministic order such as registry name, component identity and then initial slot. Compute output stacks using each actual maximum stack size. For each compatible class, the theoretical minimum is `ceil(total / max_count)` in an unrestricted container.
2. Check the required destination slots and buffer. A turtle has 16 slots. A 27-slot or 54-slot inventory may need additional exclusive scratch space, or verified slot-to-slot transfers through an inventory peripheral.
3. If the only operations available are directional suck and drop, the container determines the next source and insertion slot. Do not assume arbitrary random access. Without sufficient confirmed buffer or a workable permutation, leave it intact and report the limitation.
4. Journal the original state and intended layout. Execute one bounded transfer. Check the actual moved count, source, destination and remaining capacity before continuing. On ambiguous results, stop and reconcile the chest, turtle and buffer together.
5. Complete this chest and verify the buffer is back at its baseline before considering another. Never use an unowned adjacent chest as spare capacity.

## Success tests

Compare totals by full identity for each original chest independently, check dense stacking and order, and require an unchanged turtle and buffer inventory. A second sort of a sorted fixture should make zero writes. Test missing chests, a double chest visible twice, incompatible components, partial stacks, non-stackable items, a full output and a transfer returning zero. Every loop must show measurable progress or stop.
