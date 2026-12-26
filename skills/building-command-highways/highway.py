"""Plan finite local regions. Reads no client and sends no commands."""
import argparse, json
DIR={"east":(1,0),"south":(0,1),"west":(-1,0),"north":(0,-1)}
def plan(length,loaded,margin,direction,limit):
    if min(length,loaded,margin,limit)<0:raise ValueError("Expected nonnegative sizes")
    n=min(length,max(0,loaded-margin),160,limit//4)
    dx,dz=DIR[direction]
    def at(t,h,k):return [t*dx-k*dz,h,t*dz+k*dx]
    groups=[]
    if n:
        for name,h1,h2,k1,k2 in (("blue_ice",0,0,0,1),("wall_a",1,2,-1,-1),("wall_b",1,2,2,2),
                                   ("ceiling",3,3,-1,2),("inspect_air",1,2,0,1)):
            a,b=at(0,h1,k1),at(n-1,h2,k2)
            groups.append(dict(part=name,low=list(map(min,a,b)),high=list(map(max,a,b)),
                               cells=n*(1+h2-h1)*(1+k2-k1)))
    return dict(slices=n,direction=direction,regions=groups)
def test():
    for d in DIR:
        p=plan(48,36,4,d,32768)
        assert p["slices"]==32
        cells=set()
        for g in p["regions"]:
            count=0
            for x in range(g["low"][0],g["high"][0]+1):
                for y in range(g["low"][1],g["high"][1]+1):
                    for z in range(g["low"][2],g["high"][2]+1):
                        assert (x,y,z) not in cells
                        cells.add((x,y,z))
                        count+=1
            assert count==g["cells"]
        assert len(cells)==32*14
        assert plan(10,4,4,d,100)["regions"]==[]
        assert plan(240,260,4,d,40000)["slices"]==160
        assert plan(10,14,3,d,9)["slices"]==2
    print("PASS all directions and size limits")
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name,value in [("length",0),("loaded",0),("margin",4),("limit",32768)]:
        p.add_argument("--"+name,type=int,default=value)
    p.add_argument("--direction",choices=DIR,default="east")
    p.add_argument("--test",action="store_true")
    args=p.parse_args()
    if args.test:test()
    else: print(json.dumps(plan(args.length,args.loaded,args.margin,args.direction,args.limit),indent=2))
