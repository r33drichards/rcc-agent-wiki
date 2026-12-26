---
name: picat
description: "Write and check Picat models for inventory packing, route planning and other finite constraints. Covers CLI execution, pattern matching, tabling and bounded integration with turtle planning."
---

# Picat for planning

Use a local Picat interpreter where available. The included [language reference](references/language-reference.md) covers data types, rule forms, built-ins, solvers, planning, tabling and debugging. Check extensions against the selected host. A sandbox helper or Minecraft mod is a separate dependency.

## Run a fixture first

Run `picat loads.pi` with Picat 3.9 to exercise the included packing example. Three distinct materials in quantities 140, 73 and 32 require three, two and one 64-item slots. A 27-slot box has 21 free slots. Require the printed PASS line in addition to checking exit status.

## Choose the simplest model

- A fixed serpentine path has a direct index-to-position formula. Compute the layer, column and row using integer division and `mod`. Reverse alternate rows. Keep planner calls to a small bounded batch.
- For an actual choice between assignments, constrain finite-domain variables. Import `cp`, define bounds with `::`, use `#=` and related constraint operators, and call `solve`. Keep units explicit and verify the result with direct arithmetic.
- For repeated subproblems with canonical finite keys, use tabled predicates. Avoid keys containing timestamps or unbounded traces. Include all fields that affect the answer.
- A deterministic rule uses `=>`. Use `?=>` only when alternative solutions are intentional. Separate structural matching from arithmetic constraints. Keep symbolic action terms as data, such as `$mine(Target)`.

## Connect to a consumer

Specify the configuration, cursor, bounds, result fields and a terminal no-work state. Cover a one-cell case, a boundary change, a partial final load, a completed cursor and a missing result. Compare the ordered targets to an independent enumeration. Reject out-of-range, duplicate and skipped coordinates before any job is accepted. Treat an unavailable runtime or timeout as an uncomputed result. Preserve the last confirmed cursor.

Material packing requires actual maximum stack sizes and compatible components. Round per material and per independently loaded recipe. A valid aggregate bill may still exceed the number of usable slots in one physical chest.
