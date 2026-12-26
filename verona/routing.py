"""Compile disjoint Verona build lanes into checked, non-executable CC routes.

The world model is local to Verona. Every target is placed from above in
nondecreasing Y order. Each batch starts and ends at the same dock. No path
ever enters another lane, even when the other turtle works at another height.
"""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from itertools import groupby
import json
from pathlib import Path
import re
from string import ascii_uppercase, ascii_lowercase, digits
import zlib

HEADS = "nesw"
KEYS = ascii_uppercase + ascii_lowercase + digits + "_+"
BASES = """end_stone end_stone_bricks cobblestone mossy_cobblestone stone
stone_bricks mossy_stone_bricks smooth_stone chiseled_stone_bricks mud
packed_mud mud_bricks bricks clay terracotta glass iron_bars quartz_block
chiseled_quartz_block quartz_bricks smooth_quartz purpur_block polished_diorite
diorite andesite polished_andesite granite polished_granite sea_lantern
glowstone shroomlight ochre_froglight calcite sandstone smooth_sandstone
cut_sandstone glass_pane torch soul_torch""".split()
WOODS = "spruce mangrove bamboo oak birch dark_oak acacia cherry jungle".split()
STONES = """stone stone_brick mossy_stone_brick cobblestone mossy_cobblestone
end_stone_brick mud_brick brick sandstone smooth_sandstone quartz smooth_quartz
purpur andesite polished_andesite diorite polished_diorite granite
polished_granite bamboo_mosaic""".split()
WALLS = """stone_brick mossy_stone_brick cobblestone mossy_cobblestone
end_stone_brick mud_brick brick sandstone diorite andesite granite""".split()
DYES = """white orange magenta light_blue yellow lime pink gray light_gray
cyan purple blue brown green red black""".split()
ALLOWED = (
    set(BASES) | {"bamboo_mosaic", "bamboo_block", "stripped_bamboo_block",
                  "purpur_pillar", "quartz_pillar", "smooth_stone_slab"}
    | {x + s for x in WOODS for s in ("_planks", "_fence")}
    | {p + x + "_log" for x in WOODS if x != "bamboo" for p in ("", "stripped_")}
    | {x + s for x in WOODS + STONES for s in ("_slab", "_stairs")}
    | {x + "_wall" for x in WALLS}
    | {x + s for x in DYES for s in ("_stained_glass", "_stained_glass_pane",
                                     "_terracotta", "_concrete")}
)
AXIAL = {"bamboo_block", "stripped_bamboo_block", "purpur_pillar",
         "quartz_pillar", "ochre_froglight"}


@dataclass(frozen=True)
class Lane:
    name: str
    lo: int
    hi: int
    dock: tuple[int, int, int]


@dataclass(frozen=True)
class Target:
    x: int
    y: int
    z: int
    block: str
    variant: str

    @property
    def stand(self):
        return self.x, self.y + 1, self.z

    @property
    def face(self):
        return self.variant.lower() if self.variant.lower() in HEADS else None


def coord(values):
    a = tuple(values)
    if any(type(v) is not int for v in a):
        raise ValueError(f"Expected integer coordinates, got {a}")
    return a


def bare(name):
    return str(name).removeprefix("minecraft:")


def read_terrain(source, origin, *, cleared=None):
    """Convert a field snapshot to local {(x,z): feet_y}. All heights are
    preserved by default. Set cleared=0 only after clearing raised features.
    """
    if isinstance(source, (str, Path)):
        source = json.loads(Path(source).read_text())
    x0, y0, z0 = coord(origin)
    return {(x-x0, z-z0): y-y0 if cleared is None else min(cleared, y-y0)
            for x, z, y, *_ in source if abs(x-x0) <= 37 and abs(z-z0) <= 18}


def _variant(name, props, below, below_props):
    # CC uses the block below when one exists, otherwise its own underside.
    if name not in ALLOWED:
        raise ValueError("manual material or orientation")
    if props.pop("waterlogged", "false") not in ("false", "0"):
        raise ValueError("waterlogged")
    if name.endswith(("_fence", "_wall", "_pane")) or name == "iron_bars":
        for key in ("north", "east", "south", "west", "up"):
            props.pop(key, None)   # local connections settle as neighbours arrive
    result = "0"
    if name.endswith(("_slab", "_stairs")):
        slab = name.endswith("_slab")
        half = props.pop("type" if slab else "half", "bottom")
        if half not in ("top", "bottom"):
            raise ValueError("only single slabs and stairs")
        if (half == "bottom") != bool(below):
            raise ValueError("needs support" if not below else "top needs air below")
        if slab:
            if below == name and below_props.get("type", "bottom") == "bottom":
                raise ValueError("may combine with lower slab")
            result = "t" if half == "top" else "b"
        else:
            face = props.pop("facing", "")
            if face not in ("north", "east", "south", "west", "n", "e", "s", "w"):
                raise ValueError("stairs need a facing")
            props.pop("shape", None)   # Minecraft derives corners
            result = face[0].upper() if half == "bottom" else face[0]
    elif name.endswith("_log") or name in AXIAL:
        if props.pop("axis", "y") != "y":
            raise ValueError("vertical axis only")
        result = "y"
    elif name in ("torch", "soul_torch"):
        if (not below or below in ("torch", "soul_torch", "iron_bars")
                or below.endswith("_pane")
                or (below.endswith("_slab") and below_props.get("type") != "top")
                or (below.endswith("_stairs") and below_props.get("half") != "top")):
            raise ValueError("torch needs top support")
    if props:
        raise ValueError("unsupported properties " + ",".join(sorted(props)))
    return result


def _validate_lanes(lanes):
    occupied = {}
    for lane in lanes:
        if not re.fullmatch("[a-z][a-z0-9]{0,15}", lane.name) or lane.name == "mason":
            raise ValueError("Use a short lower-case lane name, distinct from mason")
        x, y, z = coord(lane.dock)
        lo, hi = coord((lane.lo, lane.hi))
        if not (-37 <= lo <= x <= hi <= 37 and abs(z) == 18 and -16 <= y <= 32):
            raise ValueError(f"Bad lane or dock {lane}")
        if lane.name in occupied.values():
            raise ValueError(f"Duplicate lane {lane.name}")
        for k in range(lo, hi+1):
            if k in occupied:
                raise ValueError(f"Lanes overlap at x={k}")
            occupied[k] = lane.name
    return occupied


@dataclass
class _Sweep:
    """Travel and turn estimates for one floor in a growing X interval."""
    x0: int
    x1: int
    z0: int = 18
    z1: int = -18
    x_span: int = 0
    z_span: int = 0
    n_columns: int = 0
    cells: int = 0
    runs: int = 0
    last_x: dict = field(default_factory=dict)

    def extend(self, x, zs):
        bottom, top = min(zs), max(zs)
        self.x1 = x
        self.z0 = min(self.z0, bottom)
        self.z1 = max(self.z1, top)
        self.z_span += top-bottom
        self.n_columns += 1
        self.cells += len(zs)
        self.runs += len(zs)
        level = set(zs)
        for z in zs:
            if z-1 in level or self.last_x.get(z) == x-1:
                self.runs -= 1
            self.x_span += x-self.last_x.get(z, x)
            self.last_x[z] = x

    def cost(self):
        return min(self.x_span + self.z1-self.z0 + 2*len(self.last_x),
                   self.z_span + self.x1-self.x0 + 2*self.n_columns,
                   self.cells + 5*self.runs + 2*(self.x1-self.x0 + self.z1-self.z0))


def balance_lanes(rows, docks=None, names=None, *, count=3, dock_y=1, dock_z=18):
    """Partition the claim into nonempty, disjoint strips for 1–5 turtles.

    Supply actual station positions sorted west to east, or get suggested
    positions. Dynamic programming minimizes the busiest lane's estimated
    placement, sweep and refill work. Compile the resulting list of Lane
    objects to obtain exact route costs. Material availability is independent.
    """
    if docks is not None:
        docks = [coord(p) for p in docks]
        count = len(docks)
        if any(a[0] >= b[0] for a, b in zip(docks, docks[1:])):
            raise ValueError("Docks must be ordered by increasing X")
    coord((count, dock_y, dock_z))
    if not 1 <= count <= 5:
        raise ValueError("One to five lanes")
    names = list(names) if names is not None else [f"m{i+1}" for i in range(count)]
    if len(names) != count:
        raise ValueError("Supply one name per dock")
    columns = defaultdict(lambda: defaultdict(list))
    stairs = Counter()
    for x, y, z, material, _ in rows:
        coord((x, y, z))
        if abs(x) > 37 or abs(z) > 17:
            raise ValueError(f"Target outside claim {x,y,z}")
        columns[x][y].append(z)
        stairs[x] += material.endswith("_stairs")
    if len(columns) < count:
        raise ValueError("Less active columns than turtles")
    estimates = {}
    for lo in range(-37, 38):
        layers = {}
        n = turns = sx = sy = sz = 0
        for hi in range(lo, 38):
            for y, zs in columns.get(hi, {}).items():
                layers.setdefault(y, _Sweep(hi, hi)).extend(hi, zs)
                n += len(zs)
                sx += hi*len(zs)
                sy += (y+1)*len(zs)
                sz += sum(zs)
            turns += stairs[hi]
            if n:
                sweep = sum(f.cost() for f in layers.values())
                estimates[lo, hi] = (n+sweep+turns, (n+799)//800, sx/n, sy/n, sz/n)
    # endpoint -> (largest cost, sum of squared costs, chosen lanes)
    best = {-38: (0, 0, [])}
    for i in range(count):
        choices = {}
        for prev, (peak, total, selected) in best.items():
            lo = prev+1
            for hi in ([37] if i == count-1 else range(lo, 38-(count-1-i))):
                if (lo, hi) not in estimates:
                    continue
                work, trips, x, y, z = estimates[lo, hi]
                dock = docks[i] if docks is not None else (round(x), dock_y, dock_z)
                if not lo <= dock[0] <= hi:
                    continue
                # Symmetric return paths cancel the half-block rounding of
                # a suggested central dock. Only charge fixed dock offsets.
                offset = abs(x-dock[0]) if docks is not None else 0
                shuttles = 2*trips*(offset+abs(y-dock[1])+abs(z-dock[2]))
                cost = work + shuttles
                score = max(peak, cost), total+cost*cost
                if hi not in choices or score < choices[hi][:2]:
                    choices[hi] = (*score, [*selected, Lane(names[i], lo, hi, dock)])
        best = choices
    if 37 not in best:
        raise ValueError("Docks cannot cover independent nonempty lanes")
    lanes = best[37][2]
    _validate_lanes(lanes)
    return lanes


def _targets(rows, lanes, terrain, existing):
    owned = _validate_lanes(lanes)
    assigned = {v.name: [] for v in lanes}
    omitted, raw, fixed = [], {}, {}
    highest = dict(terrain)
    for p, value in existing.items():
        name, props = value if isinstance(value, (tuple, list)) else (value, {})
        x,y,z = coord(p)
        fixed[x,y,z] = (bare(name), dict(props))
        highest[x,z] = max(highest.get((x,z), -99), y+1)
    for lane in lanes:
        x,y,z = lane.dock
        if highest.get((x,z), -99) > y:
            raise ValueError(f"Obstructed station column {lane.name}")
    for x, y, z, name, props in rows:
        key = coord((x, y, z))
        if key in raw:
            raise ValueError(f"Duplicate target {key}")
        if x not in owned or abs(z) > 17 or not -16 <= y < 32:
            raise ValueError(f"Outside lane or build volume {key}")
        if key in fixed and fixed[key][0] != bare(name):
            raise ValueError(f"Existing {fixed[key][0]} occupies {key}")
        if highest.get((x, z), -99) > y+1:
            raise ValueError(f"Terrain or structure hides {key}")
        raw[key] = bare(name), {k: str(v).lower() for k, v in (props or {}).items()}
    # Validate supports in sequence, so a withheld manual block cannot become
    # the supposed support of an upper slab, stair or lamp.
    for (x, y, z), (name, props) in sorted(raw.items(), key=lambda row: row[0][1]):
        below, bprops = fixed.get((x, y-1, z), ("", {}))
        if not below and terrain.get((x, z), -99) >= y:
            below = "terrain"
        try:
            variant = _variant(name, props.copy(), below, bprops)
        except ValueError as e:
            omitted.append([x, y, z, name, props, str(e)])
            continue
        assigned[owned[x]].append(Target(x, y, z, name, variant))
        fixed[x, y, z] = name, props
    return assigned, omitted


def _turns(a, b):
    d = abs(HEADS.index(a) - HEADS.index(b))
    return min(d, 4-d)


def _segment(start, end, face, desired, heights, cruise):
    """Cheapest of two simple Manhattan paths, flying above intervening
    columns. Vertical motion occurs only at a segment's two endpoints.
    """
    x, y, z = start
    u, v, w = end
    east = ("e" if u >= x else "w", abs(u-x))
    south = ("s" if w >= z else "n", abs(w-z))
    best = None
    for directions in ((east, south), (south, east)):
        h = max(y, v)
        ax, az = x, z
        turns, head = 0, face
        for d, n in directions:
            if not n:
                continue
            turns += _turns(head, d)
            head = d
            if heights and h < cruise:
                for _ in range(n):
                    ax += (d == "e") - (d == "w")
                    az += (d == "s") - (d == "n")
                    h = max(h, heights.get((ax, az), cruise))
            else:
                h = max(h, cruise)
        if desired is not None:
            turns += _turns(head, desired)
            head = desired
        moves = abs(u-x)+abs(w-z)+(h-y)+(h-v)
        if best is None or moves+turns < best[0]+best[1]:
            best = (moves, turns, head, (("u", h-y), *directions, ("d", h-v)))
        if not east[1] or not south[1]:
            break
    return best


def _trace(targets, start, heading, turn):
    # Facades and roof ridges are often thin connected loops. A rectangular
    # sweep would repeatedly cross empty courtyards. Follow runs to their ends
    # and only bridge a gap when all neighbours have been visited.
    cells = {(p.x,p.z): p for p in targets}
    x,z = start
    offsets = ((0,-1), (1,0), (0,1), (-1,0))
    out = []
    while cells:
        out.append(cells.pop((x,z)))
        if not cells:
            break
        for h in (heading, heading+turn, heading-turn, heading+2):
            dx,dz = offsets[h % 4]
            if (x+dx,z+dz) in cells:
                x,z,heading = x+dx,z+dz,h % 4
                break
        else:
            u,v = min(cells, key=lambda p: (abs(p[0]-x)+abs(p[1]-z),
                                            p[0]!=x and p[1]!=z, p))
            heading = (1 if u>x else 3) if abs(u-x)>=abs(v-z) else (2 if v>z else 0)
            x,z = u,v
    return out


def _orders(targets):
    # Four comb sweeps and their reverses. Sparse bands can skip long gaps by
    # starting a row at the endpoint nearest to where the last row finished.
    if len(targets) <= 2:
        yield targets
        if len(targets) > 1:
            yield targets[::-1]
        return
    for key, cross in ((lambda p: p.x, lambda p: p.z),
                       (lambda p: p.z, lambda p: p.x)):
        rows = [sorted(group, key=cross)
                for _, group in groupby(sorted(targets, key=key), key)]
        for parity in range(2):
            snake = []
            for i, row in enumerate(rows):
                snake.extend(row[::-1] if (i+parity) % 2 else row)
            yield snake
            yield snake[::-1]
        for bands in (rows, rows[::-1]):
            for flip in (False, True):
                near = []
                for row in bands:
                    if near:
                        last = cross(near[-1])
                        flip = abs(last-cross(row[-1])) < abs(last-cross(row[0]))
                    near.extend(row[::-1] if flip else row)
                yield near
    coords = [(p.x,p.z) for p in targets]
    left,right = min(coords),max(coords)
    top,bottom = min(z for x,z in coords),max(z for x,z in coords)
    if len(targets)*4 < (right[0]-left[0]+1)*(bottom-top+1)*3:
        for start, h in ((left,1),(left,2),(right,3),(right,0)):
            path = _trace(targets, start, h, 1 if h%2 else -1)
            yield path
            yield path[::-1]


def _stacks(items):
    return sum((n+63)//64 for n in items.values())


def _feed(items):
    return [[k, min(64, n-j)] for k, n in sorted(items.items()) for j in range(0, n, 64)]


def shifts(batches, capacity=54, *, fuel_limit=20000):
    """Group consecutive outings that fit one chest and one fuel tank.

    Only adjacent matching stacks can merge. The first accessible item matters
    for suckDown, so do not regroup the resulting list by item or sort it.
    """
    if capacity < 1 or fuel_limit < 1:
        raise ValueError("Invalid chest size or fuel tank")
    def groups():
        group, feed, moves, reserve = [], [], 0, 0
        for batch in batches:
            stacks = [q[:] for q in feed]
            for item, count in batch["feed"]:
                if stacks and stacks[-1][0] == item and stacks[-1][1] < 64:
                    taken = min(count, 64-stacks[-1][1])
                    stacks[-1][1] += taken
                    count -= taken
                if count:
                    stacks.append([item, count])
            required = batch["fuel"]-batch["moves"]
            if len(batch["feed"]) > capacity or batch["fuel"] > fuel_limit:
                raise ValueError(f"Batch {batch['index']} cannot fit one shift")
            if len(stacks) > capacity or moves+batch["moves"]+max(required,reserve) > fuel_limit:
                yield group, feed, moves+reserve
                group, moves, reserve = [], 0, 0
                stacks = [q[:] for q in batch["feed"]]
            group.append(batch)
            feed = stacks
            moves += batch["moves"]
            reserve = max(required, reserve)
        if group:
            yield group, feed, moves+reserve
    return [dict(first=group[0]["index"], count=len(group), last=group[-1]["index"],
                 slots=len(feed), feed=feed, blocks=sum(b["blocks"] for b in group),
                 fuel=fuel, coal=(fuel+79)//80, coal_blocks=(fuel+799)//800)
            for group, feed, fuel in groups()]


def _route(lane, targets, terrain, cruise, slots, limit, reserve):
    palette = sorted({(p.block, p.variant) for p in targets})
    if len(palette) > len(KEYS):
        raise ValueError(f"More than {len(KEYS)} variants in {lane.name}")
    encode = {k: c for k, c in zip(palette, KEYS)}
    post = tuple(lane.dock)
    facing = "n" if post[2] == 18 else "s"
    batches, lines = [], []
    # Use full terrain to spot additions above the default cruise plane.
    cap = max(cruise, max(terrain.values(), default=cruise))
    heights = terrain if cap == cruise else defaultdict(lambda: cruise, {
        (x, z): terrain.get((x, z), cruise)
        for x in range(lane.lo, lane.hi+1) for z in range(-18, 19)
    })

    def edge(a, b, h, desired=None):
        return _segment(a, b, h, desired, heights, cap)

    def score(seq):
        pos, head, n = cursor, face, 0
        for cell in seq:
            steps, turns, head, _ = edge(pos, cell.stand, head, cell.face)
            pos = cell.stand
            n += steps + turns
        return n, abs(post[0]-pos[0])+abs(post[2]-pos[2])

    def write(path):
        codes.extend(d+(str(n) if n != 1 else "") for d, n in path if n)

    def finish():
        nonlocal cursor, face, count, codes, travel, yaw, y0, y1
        if count:
            m, t, _, path = edge(cursor, post, face, facing)
            write(path)
            moves = travel+m
            items = dict(sorted(count.items()))
            j = len(batches)+1
            total = sum(count.values())
            batches.append(dict(index=j, items=items, moves=moves, fuel=moves+reserve,
                                slots=_stacks(items), feed=_feed(items), blocks=total,
                                turns=yaw+t, y0=y0, y1=y1))
            lines.append(f"--{j} {moves} {total} {''.join(codes)}")
        cursor, face, count, codes = post, facing, Counter(), []
        travel, yaw, y0, y1 = 0, 0, None, None

    cursor, face, count, codes = post, facing, Counter(), []
    travel, yaw, y0, y1 = 0, 0, None, None
    for _, group in groupby(targets, key=lambda p: p.y):
        seq = min(_orders(list(group)), key=score)
        for p in seq:
            if count and (sum(count.values()) >= limit or
                          (count[p.block] % 64 == 0 and _stacks(count) == slots)):
                finish()
            m, t, h, path = edge(cursor, p.stand, face, p.face)
            if travel+m+edge(p.stand, post, h)[0]+reserve > 9800:
                finish()
                m, t, h, path = edge(cursor, p.stand, face, p.face)
            write(path)
            codes.append("p"+encode[p.block, p.variant])
            count[p.block] += 1
            travel += m
            yaw += t
            cursor, face, y1 = p.stand, h, p.y
            if y0 is None:
                y0 = y1
    finish()
    header = " ".join(map(str, ["--V1", lane.name, lane.lo, lane.hi, *post,
                                reserve, len(lines), *(k+":"+v for k, v in palette)]))
    data = ("\n".join([header, *lines])+"\n").encode("ascii")
    if len(data) > 192000 or len(batches) > 128:
        raise ValueError("Split large routes into separate stages")
    meta = dict(file=lane.name+".lua", checksum=zlib.adler32(data), bytes=len(data),
                lo=lane.lo, hi=lane.hi, dock=list(post), facing=facing.upper(),
                blocks=len(targets), moves=sum(b["moves"] for b in batches),
                turns=sum(b["turns"] for b in batches),
                fuel=sum(b["moves"] for b in batches)+(reserve if batches else 0),
                single=shifts(batches, 27), double=shifts(batches, 54),
                items=dict(sorted(Counter(p.block for p in targets).items())), batches=batches)
    return data, meta


def compile_jobs(rows, lanes, out_dir, *, terrain=None, existing=None, cruise=0,
                 slots=15, limit=960, reserve=128, strict=False):
    """Write *.lua data files and manifest.json, returning the manifest.
    Pass above-ground heights in terrain as *feet*, e.g. 0 means top y=-1.
    Existing material is optional and can include (name, properties) values.
    Unsupported blocks are omitted and reported, or fail with strict=True.
    """
    lanes = list(lanes)
    terrain, existing = dict(terrain or {}), dict(existing or {})
    coord((cruise, slots, limit, reserve, *terrain.values()))
    if not (-15 <= cruise <= 32 and 1 <= slots <= 15 and 1 <= limit <= 960
            and 64 <= reserve <= 1024 and max(terrain.values(), default=0) <= 32):
        raise ValueError("Invalid operational limits")
    assigned, omitted = _targets(rows, lanes, terrain, existing)
    if strict and omitted:
        raise ValueError(f"{len(omitted)} withheld, first {omitted[0]}")
    for x, y, z in existing:
        terrain[x, z] = max(terrain.get((x, z), cruise), y+1)
    if max(terrain.values(), default=0) > 32:
        raise ValueError("Obstacle above work area")
    result = dict(version=1, lanes={}, omitted=omitted)
    files = {}
    for lane in lanes:
        data, meta = _route(lane, assigned[lane.name], terrain, cruise, slots, limit, reserve)
        if meta["blocks"]:
            files[meta["file"]] = data
        else:
            meta["file"] = None
        result["lanes"][lane.name] = meta
    path = Path(out_dir)
    path.mkdir(parents=True, exist_ok=True)
    for name, data in files.items():
        (path/name).write_bytes(data)
    (path/"manifest.json").write_text(json.dumps(result, indent=2)+"\n")
    return result
