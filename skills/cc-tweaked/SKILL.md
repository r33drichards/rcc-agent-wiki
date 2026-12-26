---
name: cc-tweaked
description: "Write, test or review CC:Tweaked Lua for ComputerCraft turtles, pocket computers, peripherals, Rednet, monitors and event-driven controllers. Includes an offline API reference."
---

# CC:Tweaked field reference

Start with the installed device and its actual capabilities. Record the computer type, label and role, attached equipment, peripheral names and sides, fuel, inventory and any existing journal. Keep pairing data private. For a disconnected project use supplied source and offline fixtures. A reference library does not start or authorize any job.

## Pick the reference by operation

| Operation | Local file |
| --- | --- |
| Movement, inspection, fuel, mining, placement and inventory | [Turtle](references/modules/turtle.md) |
| Find or wrap a peripheral, handle attach and detach | [Peripheral](references/modules/peripheral.md) |
| Transfer by slot across an inventory network | [Generic peripherals](references/peripherals/generic-peripherals.md) |
| Modems, Rednet and protocol selection | [Modem](references/peripherals/modem.md) and [Rednet](references/modules/rednet.md) |
| Monitor screens, terminal coordinates and redirection | [Terminal](references/modules/term.md) and [other peripherals](references/peripherals/other-peripherals.md) |
| Pressure plate, timer, touch, network and termination events | [Redstone](references/modules/redstone.md), [OS](references/modules/os.md) and [events](references/events.md) |
| State files, serialized payloads and startup | [Filesystem](references/modules/fs.md), [text utilities](references/modules/textutils.md) and [shell](references/modules/shell.md) |
| HTTP and sound peripherals | [HTTP](references/modules/http.md) and [speaker](references/peripherals/speaker.md) |
| GPS, windows, colors, commands and remaining APIs | [Other globals](references/modules/other-modules.md), [libraries](references/libraries/libraries.md) and [guides](references/guides/guides.md) |
| Block and item fields, startup and version differences | [Reference topics](references/reference/reference-topics.md) |

The notes summarize earlier CC versions and link to the relevant upstream pages. Verify nonstandard APIs and installed mod extensions separately. Functions supplied by a simulator or a private runtime may be absent on a real device.

## Design one bounded job

1. Keep the controller, route data and persistent journal separate. Identify each physical machine by its measured ID, role, facing and dock. Do not infer pose from an old job name.
2. Confirm ordered input slots and compatible output space. Turtle slots are 1–16. Use actual moved counts for networked inventory transfers. Item identity can include components. An absent detail field does not mean the component is empty.
3. Count outbound, detour, return and recovery movement. Handle `turtle.getFuelLevel() == "unlimited"` separately. A positive result from `turtle.refuel(0)` is a fuel probe on the selected slot.
4. Write the proposed action and precondition before changing the world. Check the action's return and verify its physical postcondition before committing the new pose, inventory or cursor. On ambiguity, stop and compare both possible states.
5. Use one event owner or a deliberate cooperative event dispatcher. Preserve timer IDs, channel, sender and job ID. A blocking pull with a restrictive filter can discard events that another part of the controller needs. Give idle loops a yield and a local stop path.
6. Keep control messages separate from material transport. Rednet labels help route messages. Use the owner's existing pairing and authentication before accepting any command. Ignore duplicates, unexpected roles, unrelated packets and stale job generations. Favor a short, fixed set of job names.
7. Verify the final physical dock, heading, empty transfer path, materials, fuel reserve and receipt. A radio acknowledgment is one observation, never the entire acceptance test.

## Useful checks

A client can discover inventory peripherals without changing them using `peripheral.getNames()` and `peripheral.hasType(name, "inventory")` when available. A normal adjacent chest may still work with directional turtle calls even if the peripheral interface is absent. For displays, derive layout from the current `getSize()` and check the monitor name on each touch. For an edge-triggered pressure plate, store the previous input and count only rising edges, with a release between them.

Test missing peripherals, a full chest, a wrong-facing turtle, lost power immediately around a movement, a duplicate order and a failed return in a private simulator before a future field trial.
