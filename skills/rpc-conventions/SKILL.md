---
name: rpc-conventions
description: "Check a Minecraft MCA bridge's RPC responses, nested Lua errors, timeouts, control ownership and version compatibility. Use before depending on observed state or replaying a failed action."
---

# MCA bridge RPC conventions

This is a portable adaptation of an older client guide. The active profile determines available methods and response shapes. Work from saved responses for an offline task.

## Decode a response

The common request envelope has a method name and a parameter object. A normal result has one success flag. A Lua evaluation can have two. Check exact booleans, distinguish a missing field from a legitimate false or zero value and label failures by layer. For example, these are **synthetic** replies.

```json
{"ok":true,"result":{"ok":true,"result":0}}
```

```json
{"ok":true,"result":{"ok":false,"error":"world unavailable"}}
```

The second reply is a failed evaluation. A caller that only checks the outer flag will act on bad data. Parse values from JSON-returning API methods once more only if their declared type is a string. Treat `api` as userdata and use the Lua colon syntax.

## Before a future authorized action

1. Select the correct, authenticated local profile. Never hardcode an old port or expose its local credentials. Use capability discovery when available. Confirm the intended player, world, dimension and control ownership.
2. Compare several read-only samples for latency and freshness. Keep a single movement or inventory writer. Attach a generation identifier to pending work, invalidate it on disconnect, manual input or focus change, and release only the controls the agent asserted.
3. Use timeouts and short cancellable waits. A slow connection is not evidence of failure. Re-read the action's postcondition before any retry. A stale loop can consume items, hold keys or double traffic.
4. For mining, verify the resulting block and collected item. For a container, verify the active screen, synchronization ID and inventory deltas. For movement, measure the final pose after release. Confirm server response separately from client intent.
5. Stop on unknown state, unexpected menus or stale generation. Log operation, timestamp, status and measured result without contact details, tokens, private coordinates or raw chat.

Use `python3 -B check_reply.py` for a local fixture test of the two supported envelopes. Its `unwrap` helper consumes already-decoded replies and performs no I/O.
