# Starting a Verona session

Read [the last verified state](wiki/Status.md) first. The current handoff is offline. Do not reconnect to Minecraft, start a client, contact a local game bridge, control the player, send Rednet orders, publish private data, deploy dashboards or spend KRO unless the owner later authorizes that work. A request for status can be answered from the dated survey with this limitation stated.

- Prefer [the operating guide](wiki/Construction.md) and [base dependencies](wiki/Systems.md) for Verona. The [skill library](wiki/Skills.md) also contains optional guides from other clients. Check their prerequisites. An old capability, a receipt or a command example cannot establish the current state.
- Work from a fresh local build in [verona](verona/). Use Python 3.11+ with assertions enabled. Run `python3 -B rebuild.py` followed by `python3 -B test_offline.py` there. For the whole repository, run `python3 -B check_wiki.py` from the root. Use Nix for Rust dependencies and Cargo if Rust work is introduced.
- Keep the dated checkpoint and ordered indices reproducible. If building a new checkpoint, keep the previous one identifiable and verify coordinate frame, survey time, ticket-to-block mapping, observations and project digests together. An unknown sample stays unknown.
- Keep live exports, identity maps, credentials, actual world coordinates, private server configuration and raw responses outside Git. [The field record](wiki/Field-record.md) is a blank form for a private location. Never commit a completed copy.
- Distinguish what was physically verified, what passed only in simulation and what remains uncertain. Record provenance and release gates for any later operator.
