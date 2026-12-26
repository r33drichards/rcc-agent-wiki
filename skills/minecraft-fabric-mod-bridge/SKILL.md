---
name: minecraft-fabric-mod-bridge
description: "Build or diagnose a Fabric client mod used by a Minecraft agent. Covers versioned mappings, client-thread calls, optional Baritone and Meteor integration, local RPC and Lua bridge compatibility."
---

# Minecraft Fabric mod bridge

Use the owner's selected profile and its actual Minecraft, Fabric Loader, Fabric API, Java, mapping and mod versions. For an offline handoff, work entirely from source and fixtures. A missing session configuration while disconnected is expected. Do not launch a game to make it appear.

## Establish the correct interface

In the Verona setup the existing Java 1.21.1 client uses a local MCA bridge. The profile creates `config/btone-bridge.json` for an authorized session. Treat that file as private, transient configuration. Never copy its contents into a Gist, command log or error report. A fixed port from an old client is unreliable. Honor the installed profile's server authorization rules.

When the owner requests live work, inspect `rpc.discover` on the approved local connection before choosing methods. Confirm the correct world, dimension, player and screen with read-only state. Only methods that exist in that build should be used. The older inventory scanner also expects event streaming, server commands and a particular naming scheme. A working health check proves none of those capabilities.

A minimal, read-only request body for a compatible Lua bridge is

```json
{"method":"debug.eval","params":{"code":"return api:health()"}}
```

The envelope may succeed while the nested evaluator result fails. Inspect both `ok` flags and preserve the failure stage. The Lua object is userdata. Use `api:method()`, and decode JSON strings returned by helpers once on the caller side. Prefer fixed, narrowly scoped RPC handlers for frequent reads.

## Diagnose the built artifact

| Symptom | Checks to make |
| --- | --- |
| Development succeeds and the packaged mod fails to resolve game types | Inspect the distribution JAR, loader log, runtime mapping namespace and exact method descriptor. For intermediary builds, source-level Yarn names will differ at runtime. Put mapped calls in a compiled facade. Pass simple values to scripts. |
| A mod is listed but its API class cannot load | Check the actual installed JAR for that class. Baritone standalone builds can omit or obfuscate symbols that the API variant exposes. Match the API dependency to the game and installed artifact. Keep a hard dependency in `depends`. Isolate optional integrations behind a load check and lazy initialization. |
| Meteor modules are missing | Check initialization order before caching any registry lookup. In some builds the module name is a public field, in others an accessor. |
| Client freezes on the second nested call | A handler may have submitted a task to the same thread on which it is waiting. Run inline when already on the client thread. Avoid waits on that thread. |
| Kotlin scripts compile pure language constructs but cannot access player members | Knot visibility and runtime mapping can differ from the scripting compiler's classpath. Wrap player and world access in compiled methods. Keep compilation and classpath discovery out of the tick loop. |
| A local navigation command appears as chat or stalls | Resolve client-only actions through the installed mod's supported API. Keep planning and long scans off the render thread. Dispatch game mutations on the thread required by that API. Avoid sending local commands to server chat. |
| Placement reports success but the world is unchanged | Verify reach, dimension, loaded chunk, screen, held item, protection and server-side block state. A client interaction result alone is insufficient. |

### Thread boundary

The core scheduling pattern for a read is

```text
if already on client thread
    copy the smallest required snapshot and return
else
    submit that snapshot function to the client thread once
    await it on the requesting worker with a timeout
end
```

Return immutable data to the worker. Do heavy parsing and planning there. Before a delayed mutation, confirm the same session, generation, dimension and pose. Invalidate queued work on world change or cancellation. On timeout first determine whether the original operation completed. Blind replay can spend inventory twice.

### Check the local build

Read the selected repository's Gradle wrapper, Loom configuration, dependency pins and `fabric.mod.json`. In the original 1.21.1 checkout the established build command was `nix shell nixpkgs#temurin-bin-21 --command ./gradlew build`. Use the matching JDK for a different project. Verify the remapped JAR and the expected mod metadata before any installation.

Test receiver re-entry, missing optional integrations, null player/world, an unloaded chunk, a delayed reply and a session change with fixtures first. An authorized in-game check should start with read-only discovery, one measured call and a comparison to the visible client state. Preserve session authentication, user controls and server permissions throughout.
