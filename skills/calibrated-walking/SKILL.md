---
name: calibrated-walking
description: "Plan short Minecraft player movements inside surveyed corridors, around stairs and at container approaches using measured drift, stop distance and pose checks."
---

# Calibrated walking

Use live controls only when the owner authorizes motion and the environment allows it. Keep manual input in control. Stop when focus is lost, another screen opens, the user intervenes or a player enters the owner's exclusion area. During an offline review, reconstruct the path from recorded positions.

## Calibrate on supported ground

Use the same mode, equipment and surface as the route. Measure several short forward holds on an open, level test strip. Record settled distance, drift after release and measurement latency. Use the smallest repeatable safe step and a conservative upper bound on coast. In the standard Java yaw frame, south is 0°, west 90°, north 180° and east −90°. Verify the actual heading before stepping.

For distance D, speed V and coast C, an initial duration estimate is `max(0, D - C - margin) / V` seconds. Cap each hold at the already verified distance to an obstacle or edge. Re-measure after releasing. If the residual is below the smallest reliable step, stop within the permitted tolerance or choose a safer approach. Avoid oscillating across the target.

## Follow the path

- Require a solid floor, clearance for the player's size, and a known braking area through the entire proposed step. Unknown terrain, flowing water, a void edge and a blocked doorway require another route.
- Center on the travel line before entering a one-block corridor. The center of block X is `floor(X) + 0.5`, including at negative positions. A blocked axis can produce positions near a block's 0.3 or 0.7 fraction. Reinspect the hitbox before trying again.
- At stairs, read the stair facing and half, approach the low side and confirm the new Y. Stop and align before a side turn. Do not extrapolate flat-ground speed onto steps or ice.
- Use a single input owner. Release keys that it asserted on every exit. Check actual sneak state, especially with toggle-sneak. Re-read a stable pose before interacting with storage.

After two consecutive attempts without measured progress, release input, inspect nearby blocks, screen, collision and user controls, then replan. Do not dig an obstruction to solve a movement error. The last useful record is the measured XYZ, heading, support and next safe waypoint.
