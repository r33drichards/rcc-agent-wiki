---
name: poll-ccraft-lua
description: "Stage versioned CC:Tweaked Lua updates for an owned computer, handle stale HTTP responses and compare candidate releases without running code fetched from a mutable URL."
---

# Polling and reviewing CC:Tweaked releases

The original workflow used HTTP to deliver program changes to an owned computer. The portable example keeps delivery separate from execution. It needs no external service, network address or credential. Use locally saved responses for offline checks.

## Release protocol

1. The owner selects a permitted source, destination and revision. Prefer immutable revision URLs. If a mutable endpoint is required, verify the release ID independently. HTTP caches can return earlier content. A fresh query parameter may change caching but does not authenticate a release.
2. Record the current installed revision and all pending work. If a machine is mid-job, do not change its controller. Preserve startup and alternating journals.
3. Fetch one candidate in an authorized environment with a byte limit, finite timeout and response-status checks. Close every handle on success and on errors. Never send owner tokens, program output or coordinates to a public paste.
4. Compare the revision and exact bytes to an independently trusted, reviewed release. Treat an unavailable source, wrong revision, mismatch, extra data or oversized body as a failed fetch. Retain the last known-good copy. Never pass the response directly to `load`, `shell.run` or a boot script.
5. Stage to a separate file. Validate syntax and expected behavior in the local simulator. Only switch the program when deployment is authorized and the device is verifiably idle. Keep a rollback copy and a bounded health check. A failed update must not start a retry loop that repeats physical work.

## Included example

[stage.lua](stage.lua) is a pure decision helper. Supply a trusted expected record, the current record, the received candidate and an idle flag. Records have a revision string and an exact text body. The helper returns a decision and never reads a URL, writes a file or runs a candidate. If the same revision has different contents it refuses the update.

Run `lua test_stage.lua` from the restored folder using Lua 5.2 or newer. Test fixtures cover a stale response, changed bytes at the same revision, an oversized response, a pending job and an idempotent retry. The actual trusted source and transport remain private to the installation.

The earlier console-capture pattern used a wrapped Lua environment. Inheriting the full globals still exposes device functions, and a cooperative timer cannot interrupt non-yielding code reliably. Keep unreviewed code off the real machine.
