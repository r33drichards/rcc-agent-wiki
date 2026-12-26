"""Compare explicitly sampled local block and chest CSVs with the offline plan.
Has no game connection. Does not modify observations or the reference checkpoint.
"""
from pathlib import Path
from collections import Counter, defaultdict
from argparse import ArgumentParser
import sys, json, csv, re

ROOT=Path(__file__).resolve().parent
OUT=ROOT/"out"
AIR={"air","cave_air"}
BHEAD=["x","y","z","block","states"]
CHEAD=["slot","item","count"]
BAYS=("kiln","crops")

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))

def parse(path,header):
    with path.open(encoding="utf-8-sig",newline="") as f:
        rows=csv.reader(f,strict=True)
        if next(rows,None)!=header:
            raise ValueError(f"{path.name} needs {','.join(header)}")
        for i,line in enumerate(rows,2):
            if len(line)!=len(header):
                raise ValueError(f"{path.name} row {i} has the wrong number of cells")
            yield [s.strip() for s in line]

def ident(s):
    if not re.fullmatch(r"(?:[a-z0-9_.-]+:)?[a-z0-9_./-]+",s):
        raise ValueError("Expected an item or block identifier")
    return s.removeprefix("minecraft:")

def distinct(pairs):
    d={}
    for k,v in pairs:
        if k in d:raise ValueError("Duplicate state property")
        d[k]=v
    return d

def blocks(path):
    result={}
    for x,y,z,b,s in parse(path,BHEAD):
        p=int(x),int(y),int(z)
        if p in result:raise ValueError(f"Duplicate block {p}")
        result[p]=None
        if not b:
            if s:raise ValueError(f"State without block at {p}")
            continue
        obj=json.loads(s or "{}",object_pairs_hook=distinct)
        if type(obj)!=dict or any(type(v)!=str for v in obj.values()):
            raise ValueError("State must be a flat JSON object of string properties")
        result[p]=(ident(b),obj)
    return result

def chest(path):
    result={}
    for slot,name,num in parse(path,CHEAD):
        i=int(slot)
        if not 1<=i<=54 or i in result:raise ValueError(f"Invalid or duplicate slot {i}")
        if not name and not num:
            result[i]=None
            continue
        item=ident(name)
        n=int(num)
        if not 0<=n<=64 or (n==0)!=(item=="empty"):
            raise ValueError(f"Invalid count for slot {i}. Record empty,0 or an item with count 1 to 64.")
        result[i]=(item,n)
    return result

def match(obs,name,props):
    if obs is None:return "unknown"
    k,s=obs
    if k in AIR:return "air"
    if k!=name:return "different"
    if s.get("waterlogged","false")!="false":return "different"
    if any(prop in s and s[prop]!=value for prop,value in props.items()):return "different"
    if not props.keys()<=s.keys():return "unknown"
    if name.endswith(("_slab","_stairs","_fence")) and "waterlogged" not in s:return "unknown"
    return "matched"

def compare_feed(feed,actual):
    slots=[]
    missing=Counter()
    errors=[]
    unknown=[]
    for i in range(1,55):
        target=feed[i-1] if i<=len(feed) else ("empty",0)
        if actual.get(i) is None:
            unknown.append(i)
            continue
        held,have=actual[i]
        need,want=target
        if held not in ("empty",need) or have>want:
            errors.append([i,held,have,need,want])
        elif have<want:
            slots.append([i,need,have,want,want-have])
            missing[need]+=want-have
    return dict(unknown_slots=unknown,conflicts=errors,known_missing=dict(missing),add_by_slot=slots,
                exact_54=not (unknown or errors or slots))

def service_cells(check):
    for name,mouth,lane in zip(BAYS,check["ladder_mouths"],("mid","east")):
        cover=check["temporary_covers"][lane]
        yield name,tuple(mouth),tuple(cover[:3])

def receipt(obs,mouth,cover):
    for (x,_,z),base in ((mouth,"ladder"),(cover,"end_stone")):
        for h,want in ((-2,base),(-1,"air"),(0,"air")):
            v=obs.get((x,h,z))
            if not v or v[0]!=want or v[1].get("waterlogged","false")!="false":return False
    return True

def measure(obs,rows,check,requested):
    exc=set()
    opened={}
    for name,mouth,cover in service_cells(check):
        valid=receipt(obs,mouth,cover)
        if name in requested:
            if not valid:raise ValueError("Missing or invalid six-cell opening receipt for "+name)
            exc.add(cover)
        opened[name]={"six_cells_observed_open":valid,"deducted_after_route":name in requested}
    results=defaultdict(list)
    for i,(x,y,z,b,s) in enumerate(rows):
        p=(x,y,z)
        kind="removed_after_route" if p in exc else match(obs.get(p),b,s)
        results[kind].append(i)
    pads=Counter(match(obs.get((x,y,z)),name,{}) for x,y,z,name in check["verified_pads"])
    return dict(routed_target=len(rows)-len(exc),counts={k:len(v) for k,v in results.items()},
                pad_counts=dict(pads),openings=opened,indices=dict(results))

def clearance(obs,cells):
    unknown=[]
    blocked=[]
    for p in sorted(cells):
        v=obs.get(p)
        if v is None:unknown.append(p)
        elif v[0] not in AIR:blocked.append([*p,v[0]])
    return dict(needed=len(cells),unknown=len(unknown),occupied=len(blocked),
                unknown_cells=unknown,occupied_cells=blocked,all_explicit_air=not (unknown or blocked))

def template(path,header,rows):
    with path.open("x",encoding="utf-8",newline="") as f:
        w=csv.writer(f)
        w.writerow(header)
        w.writerows(rows)

def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("lane",choices=["west","mid","east"])
    parser.add_argument("--load",type=int,choices=(1,2,3),help="Defaults to the historical next load")
    parser.add_argument("--templates",type=Path,metavar="NEW-DIR",help="Create blank CSVs and stop")
    parser.add_argument("--blocks",type=Path,help="Measured local block CSV")
    parser.add_argument("--chest",type=Path,help="Measured one-based slots for this lane and load")
    parser.add_argument("--opened",choices=BAYS,action="append",default=[],
                        help="Only if the corresponding cover was placed, confirmed and later removed")
    args=parser.parse_args()
    if not __debug__:parser.error("Run with assertions enabled")
    if not (OUT/"remaining.json").is_file():parser.error("Run rebuild.py to PASS first")
    if args.templates and (args.blocks or args.chest or args.opened):parser.error("Use --templates separately")
    if not (args.templates or args.blocks or args.chest):parser.error("Select --templates, --blocks or --chest")
    if args.opened and not args.blocks:parser.error("Opening receipts require a block survey")
    check=read_json(ROOT/"checkpoint.json")
    lane=args.lane
    n=args.load or check["next_load"][lane]
    if n<check["next_load"][lane]:parser.error("This load predates the checkpoint")
    load=read_json(OUT/"loads.json")["lanes"][lane]["loads"][n-1]
    rows=read_json(OUT/"placement.json")
    import verify_routes
    cells=set(verify_routes.required(lane,load["first"],load["count"]))
    for l,t,_,x,y,z,_ in check["pending_slab_approaches"]:
        if l==lane and load["first"]<=t<=load["last"]:
            cells.update(((x,y,z+1),(x,y+1,z+1)))
    if args.templates:
        d=args.templates
        d.mkdir(mode=0o700)
        all_cells={tuple(r[:3])for r in rows+check["verified_pads"]}
        for _,mouth,cover in service_cells(check):
            all_cells.update((x,h,z)for x,_,z in (mouth,cover)for h in (-2,-1,0))
        for file,positions in [("preflight.csv",cells),("survey.csv",all_cells)]:
            template(d/file,BHEAD,((*p,"","") for p in sorted(positions)))
        template(d/"chest.csv",CHEAD,((i,"","") for i in range(1,55)))
        print(f"Blank templates for {lane} load {n} written to {d}. Empty fields are UNKNOWN.")
        return
    report={"lane":lane,"load":n,"first_ticket":load["first"],"last_ticket":load["last"],
            "scope":"Offline comparison only. No dispatch authorization. Unknown samples remain unknown."}
    if args.chest:
        report["feed"]=compare_feed(load["feed"],chest(args.chest))
    if args.blocks:
        observed=blocks(args.blocks)
        report["construction"]=measure(observed,rows,check,set(args.opened))
        report["preflight"]=clearance(observed,cells)
    print(json.dumps(report,separators=(",",":")))

if __name__=="__main__":
    try:main()
    except (ValueError,OSError,csv.Error) as e:
        sys.exit("Input error: "+str(e))
