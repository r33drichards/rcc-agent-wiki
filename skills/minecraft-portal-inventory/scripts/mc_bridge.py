"""Read the active Minecraft client through a loopback Lua bridge."""

from collections import deque
import json
import math
from pathlib import Path
import re
import time
from urllib.request import Request, urlopen


OVERWORLD = "minecraft:overworld"
_bridge = None


class Bridge:
    def __init__(self, config):
        settings = json.loads(Path(config).read_text())
        port = int(settings["port"])
        if not 1 <= port <= 65535:
            raise ValueError("Bridge config has an invalid port")
        self.base = f"http://127.0.0.1:{port}"
        self.headers = {"Content-Type": "application/json"}
        if settings.get("token"):
            self.headers["Authorization"] = "Bearer " + settings["token"]

    def rpc(self, method, params):
        body = json.dumps({"method": method, "params": params}).encode()
        request = Request(self.base + "/rpc", data=body, headers=self.headers, method="POST")
        with urlopen(request, timeout=12) as response:
            result = json.load(response)
        if not result.get("ok"):
            raise RuntimeError(result.get("error", "Minecraft bridge request failed"))
        return result["result"]


def configure(config):
    global _bridge
    _bridge = Bridge(config)


def get_bridge():
    if _bridge is None:
        raise RuntimeError("Provide a Minecraft Lua bridge config file")
    return _bridge


def rpc(method, **params):
    return get_bridge().rpc(method, params)


def lua(code, ms=3000):
    result = rpc("debug.eval", code=code, timeout_ms=ms)
    if not result.get("ok"):
        raise RuntimeError(result.get("error", "Minecraft Lua evaluation failed"))
    return result.get("result")


def state():
    result = rpc("player.state")
    if not result.get("inWorld"):
        raise RuntimeError("The Minecraft client is loading or outside a world")
    return result


def xyz(player):
    return tuple(player["pos"][axis] for axis in "xyz")


def arr(rows):
    return "{" + ",".join("{" + ",".join(json.dumps(v) for v in row) + "}" for row in rows) + "}"


PRE = """local L=luajava.bindClass('java.lang.Thread'):currentThread():getContextClassLoader()
local B=L:loadClass('net.minecraft.core.BlockPos')
local D=L:loadClass('net.minecraft.core.Direction')
local Reg=L:loadClass('net.minecraft.core.registries.BuiltInRegistries')
"""


def blocks(points, include_states=False, loaded_only=False):
    out = {}
    points = list(dict.fromkeys(points))
    prelude = PRE
    checks = "out[i]=api:blockAt(x,y,z)"
    if include_states:
        checks = """local p=B:containing(x,y,z);local s=world:getBlockState(p)
        local shape=s:getCollisionShape(world,p)
        out[i]={tostring(Reg.BLOCK:getKey(s:getBlock())),tostring(s),
                s:isFaceSturdy(world,p,D.UP),shape:isEmpty()}"""
    if loaded_only:
        prelude += """local S=L:loadClass('net.minecraft.world.level.chunk.status.ChunkStatus')
local cache=world:getChunkSource()
"""
        checks = (
            "if cache:getChunk(math.floor(x/16),math.floor(z/16),S.FULL,false) then "
            + checks + " else out[i]=false end"
        )
    for start in range(0, len(points), 500):
        batch = points[start:start + 500]
        code = (
            prelude + "local out={};for i,p in ipairs(" + arr(batch) + ") do "
            "local x,y,z=table.unpack(p);" + checks + " end;return out"
        )
        out.update(zip(batch, lua(code), strict=True))
    return out


def group(rows):
    axis_by_pos = {(x, y, z): axis for x, y, z, axis in rows}
    unvisited = set(axis_by_pos)
    frames = []
    while unvisited:
        start = min(unvisited)
        axis = axis_by_pos[start]
        cells = {start}
        unvisited.remove(start)
        queue = deque([start])
        while queue:
            x, y, z = queue.popleft()
            horizontal = ((x-1,y,z),(x+1,y,z)) if axis == "x" else ((x,y,z-1),(x,y,z+1))
            for nearby in ((x,y-1,z),(x,y+1,z),*horizontal):
                if nearby in unvisited and axis_by_pos[nearby] == axis:
                    unvisited.remove(nearby)
                    cells.add(nearby)
                    queue.append(nearby)
        frames.append((min(cells), axis, sorted(cells)))
    return sorted(frames)


def server(command):
    return lua("player.connection:sendCommand(" + json.dumps(command) + ");return true")


def tp(coords, dim=None, rotation=None):
    values = tuple(coords) + tuple(rotation or ())
    if not all(math.isfinite(value) for value in values):
        raise ValueError("Teleport requires finite coordinates and rotation")
    if dim and not re.fullmatch(r"[a-z0-9_.-]+:[a-z0-9_./-]+", dim):
        raise ValueError("Invalid dimension ID")
    target = " ".join(f"{value:.8f}" for value in values)
    prefix = f"execute in {dim} run " if dim else ""
    server(f"{prefix}tp @s {target}")
    time.sleep(.4)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Check the active client and its Lua bridge")
    parser.add_argument("--bridge-config", type=Path, required=True)
    config = parser.parse_args().bridge_config
    configure(config)
    player = state()
    print(json.dumps({key: player[key] for key in ("dim", "pos", "blockPos", "health")}))
