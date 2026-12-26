"""Compile finite crafting orders matching each mason batch and feed slot.

Only the checked, fixed recipe vocabulary in mill.lua is accepted. Each
operation starts with a known multiset of materials. Uneven ingredient
stacks in a valid recipe permit genuine CC crafting without scratch storage.
"""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
import re
import zlib

# Compact wire IDs are shared with the turtle program. A recipe has its
# output's ID except v, the coal variant of V (charcoal torches).
NAMES = dict(zip("ABCDEFGHIJKLMNOPQRSTUV", """
cobblestone cobblestone_stairs end_stone end_stone_bricks end_stone_brick_slab
end_stone_brick_stairs mud wheat packed_mud mud_bricks mangrove_log
mangrove_planks mangrove_stairs mangrove_slab stick mangrove_fence bamboo
bamboo_block bamboo_planks charcoal coal torch
""".split()))
KEY = {v:k for k,v in NAMES.items()}
RECIPES = {   # output units per craft, consumed grid cells
    "B": (4, "AAAAAA"), "D": (4, "CCCC"), "E": (6, "DDD"), "F": (4, "DDDDDD"),
    "I": (1, "GH"), "J": (4, "IIII"), "L": (4, "K"), "M": (4, "LLLLLL"),
    "N": (6, "LLL"), "O": (4, "LL"), "P": (3, "LOLLOL"), "R": (1, "Q"*9),
    "S": (2, "R"), "V": (4, "TO"), "v": (4, "UO"),
}
BUILD = set("ABCDEF GJ KLMNP SV".replace(" ",""))
INTERMEDIATE = set("DILOR")


def keyed(stock):
    result = Counter()
    for name, n in stock.items():
        if name not in KEY or type(n) is not int or n < 0:
            raise ValueError(f"Invalid mill stock {name!r} {n!r}")
        if n:
            result[KEY[name]] += n
    return result


def named(stock):
    return dict(sorted((NAMES[k],v) for k,v in stock.items() if v))


def append_stack(feed, k, n):
    name = NAMES[k]
    while n:
        if not feed or feed[-1][0] != name or feed[-1][1] == 64:
            feed.append([name, 0])
        q = min(64-feed[-1][1], n)
        feed[-1][1] += q
        n -= q


def stacks(stock):
    feed = []
    for k in sorted(stock, key=NAMES.get):
        append_stack(feed, k, stock[k])
    return feed


def up(q, k):
    return (q+k-1)//k


class Ticket:
    def __init__(self, index, wanted, inputs, fuel):
        self.index = index
        self.wanted = wanted
        self.inputs = inputs
        self.torch = "V" if fuel == "charcoal" else "v"
        self.hand, self.raw, self.sent, self.spare = (Counter() for _ in range(4))
        self.feed, self.output, self.code = [], [], []
        self.crafts, self.calls = 0, 0

    def step(self, op, k, n):
        if not 1 <= n <= 960:
            raise ValueError(f"Invalid amount {op}{k}{n}")
        if op == "r":
            self.hand[k] += n
            self.raw[k] += n
            append_stack(self.feed, k, n)
        elif op == "c":
            rate, grid = RECIPES[k]
            cells = Counter(grid)
            if n > 64 or set(cells) != set(self.hand):
                raise ValueError(f"Unrelated grid stock {k} {self.hand}")
            for a, slots in cells.items():
                if not n*slots <= self.hand[a] <= 64*slots:
                    raise ValueError(f"Invalid grid balance {k} {self.hand}")
                self.hand[a] -= n*slots
            self.hand[k.upper()] += n*rate
            self.crafts += n
            self.calls += 1
        elif op in ("o", "s"):
            if self.hand[k] < n:
                raise ValueError(f"Short product {k}")
            self.hand[k] -= n
            if op == "o":
                self.sent[k] += n
                append_stack(self.output, k, n)
            else:
                self.spare[k] += n
        else:
            raise ValueError(op)
        self.hand = +self.hand
        if sum(up(q,64) for q in self.hand.values()) > 15:
            raise ValueError("Turtle capacity")
        self.code.append(f"{op}{k}{n}")

    def supply(self, k, n):
        """Make one immediate ingredient within a single grid."""
        if k in self.inputs or k not in RECIPES:
            self.step("r", k, n)
        elif k == "D":
            self.step("r", "C", 4*up(n,4))
            self.step("c", "D", up(n,4))
        elif k == "L":
            self.step("r", "K", up(n,4))
            self.step("c", "L", up(n,4))
        elif k == "R":
            self.step("r", "Q", n*9)
            self.step("c", "R", n)
        elif k == "I":
            self.step("r", "G", n)
            self.step("r", "H", n)
            self.step("c", "I", n)
        else:
            raise ValueError(f"Unknown subrecipe {k}")

    def produce(self, k, n):
        if k in self.inputs or k not in RECIPES:
            self.step("r", k, n)
            self.step("o", k, n)
            return
        # The count limit is in recipe applications, not output items.
        rate, ingredients = RECIPES[k]
        limit = {"F":40, "M":40, "P":24, "J":16}.get(k,64)
        while n:
            cycles = min(limit, up(n, rate))
            if k == "P":
                # Keep extra planks in the two valid stick slots, then
                # distribute both items across the six fence cells.
                if "O" in self.inputs:
                    self.supply("L", 4*cycles)
                    self.step("r", "O", 2*cycles)
                else:
                    sets = up(cycles, 2)
                    self.supply("L", 4*cycles+sets*2)
                    self.step("c", "O", sets)
            elif k == "V":
                if "O" in self.inputs:
                    self.step("r", "O", cycles)
                else:
                    sets = up(cycles, 4) if "L" in self.inputs else 2*up(cycles, 8)
                    self.supply("L", sets*2)
                    self.step("c", "O", sets)
                self.step("r", "T" if self.torch=="V" else "U", cycles)
            else:
                self.supply(ingredients[0], cycles*len(ingredients))
            self.step("c", self.torch if k=="V" else k, cycles)
            delivered = min(n, cycles*rate)
            self.step("o", k, delivered)
            n -= delivered
            # Rounding overages must never contaminate the mason's queue.
            for spare, amount in sorted(self.hand.items()):
                self.step("s", spare, amount)

    def build(self, prepared):
        used = Counter()
        for k in sorted(self.wanted, key=NAMES.get):
            n = self.wanted[k]
            ready = min(n, prepared[k])
            if ready:
                self.step("r", k, ready)
                self.step("o", k, ready)
                prepared[k] -= ready
                used[k] += ready
            if ready < n:
                self.produce(k, n-ready)
        if self.hand or self.sent != self.wanted or self.output != stacks(self.wanted):
            raise ValueError("Output does not match mason feed")
        if not 1 <= len(self.code) <= 512:
            raise ValueError("Ticket length")
        summary = dict(index=self.index, items=named(self.wanted), blocks=sum(self.wanted.values()),
                       raw=named(self.raw), supplied=named(used), feed=self.feed,
                       feed_slots=len(self.feed), output=self.output, spare=named(self.spare),
                       spare_slots=len(stacks(self.spare)), calls=self.calls, crafts=self.crafts)
        return f"--{self.index} {summary['blocks']} {''.join(self.code)}", summary


def compile_mill(manifest, out_dir, *, prepared=None, inputs=(), fuel="charcoal", prefix="m"):
    """Compile one checked mill ticket per nonempty mason batch.

    prepared maps existing finished materials to counts. Quantities are
    allocated once, lane-by-lane, and still sent via the dedicated raw box.
    inputs names intermediates to source directly instead of making them.
    fuel selects the ingredient for torches only. The mill need not move.
    """
    if isinstance(manifest, (str, Path)):
        manifest = json.loads(Path(manifest).read_text())
    if fuel not in ("charcoal", "coal"):
        raise ValueError("Torch ingredient must be charcoal or coal")
    prepared = keyed(prepared or {})
    inputs = set(keyed({k:1 for k in inputs}))
    if inputs-INTERMEDIATE or set(prepared)-BUILD:
        raise ValueError("Unknown external supply or finished stock")
    files = {}
    report = dict(version=1, lanes={}, torch_fuel=fuel)
    raw, spare, deliveries = Counter(), Counter(), Counter()
    if manifest.get("omitted"):
        raise ValueError("Resolve manual placements before issuing mill tickets")
    for lane, info in manifest["lanes"].items():
        if not info["batches"]:
            continue
        job = prefix + lane
        if (not re.fullmatch("[a-z][a-z0-9]{0,16}",job) or job in ("mill", "mason")
                or job in manifest["lanes"]):
            raise ValueError(f"Invalid or colliding job name {job}")
        lines = [f"--M1 {job} {len(info['batches'])}"]
        batches = []
        for index, batch in enumerate(info["batches"],1):
            wanted = keyed(batch["items"])
            if set(wanted)-BUILD or not 1 <= len(stacks(wanted)) <= 15:
                raise ValueError(f"Not a Verona batch {lane} {index}: {named(wanted)}")
            ticket = Ticket(index, wanted, inputs, fuel)
            line, summary = ticket.build(prepared)
            if (index != batch["index"] or summary["output"] != batch["feed"]
                    or summary["blocks"] != batch["blocks"]):
                raise ValueError(f"Mason feed mismatch {lane} {index}")
            raw.update(ticket.raw)
            spare.update(ticket.spare)
            deliveries.update(wanted)
            lines.append(line)
            batches.append(summary)
        data = ("\n".join(lines)+"\n").encode("ascii")
        if len(data)>128000 or len(batches)>128:
            raise ValueError("Split a large order into stages")
        files[job+".lua"] = data
        report["lanes"][lane] = dict(job=job, file=job+".lua", checksum=zlib.adler32(data),
                                     mason_checksum=info["checksum"], batches=batches)
    report.update(raw=named(raw), spare=named(spare), items=named(deliveries),
                  blocks=sum(deliveries.values()), unused=named(prepared))
    path = Path(out_dir)
    path.mkdir(parents=True, exist_ok=True)
    for name,data in files.items():
        (path/name).write_bytes(data)
    (path/"mill.json").write_text(json.dumps(report,indent=2)+"\n")
    return report
