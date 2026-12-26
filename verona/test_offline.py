"""Regression checks for generated plans and private observation formats. No network or game."""
import unittest, csv, json
from tempfile import TemporaryDirectory
from pathlib import Path
import reconcile as r

class Reproduction(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (r.OUT/"remaining.json").is_file():
            raise RuntimeError("Run rebuild.py first")
        cls.c=r.read_json(r.ROOT/"checkpoint.json")
        cls.rows=r.read_json(r.OUT/"placement.json")
        cls.jobs=r.read_json(r.OUT/"loads.json")["lanes"]
        cls.matched=set(r.read_json(r.OUT/"verified-indices.json"))

    def test_saved_slots_and_future_loads(self):
        for lane,j in self.jobs.items():
            n=self.c["next_load"][lane]
            for order in j["loads"]:
                feed=order["feed"]
                d={i:feed[i-1] if i<=len(feed) else ("empty",0) for i in range(1,55)}
                self.assertTrue(r.compare_feed(feed,d)["exact_54"])
                self.assertFalse(r.compare_feed(feed,{})["exact_54"])
                d[54]=("stone",1)
                result=r.compare_feed(feed,d)
                self.assertEqual(result["conflicts"][0][0],54)
                self.assertFalse(result["exact_54"])
            feed=j["loads"][n-1]["feed"]
            hist=self.c["staged_zero_based"][lane]
            d={i:hist.get(str(i-1),("empty",0)) for i in range(1,55)}
            self.assertEqual(r.compare_feed(feed,d)["known_missing"],self.c["verified_feed_gaps"][lane])
            d[1]=("wrong",1)
            self.assertTrue(r.compare_feed(feed,d)["conflicts"])

    def test_target_states(self):
        self.assertEqual(r.match(None,"mud",{}),"unknown")
        self.assertEqual(r.match(("air",{}),"mud",{}),"air")
        self.assertEqual(r.match(("mangrove_log",{}),"mangrove_log",{"axis":"y"}),"unknown")
        for typ,wet,expected in (("top","false","different"),("bottom","true","different"),
                                  ("bottom","false","matched"),("bottom",None,"unknown")):
            props={"type":typ}
            if wet is not None:props["waterlogged"]=wet
            self.assertEqual(r.match(("mangrove_slab",props),"mangrove_slab",{"type":"bottom"}),expected)

    def test_historical_projection_and_final_bays(self):
        obs={}
        def add(p):
            x,y,z,b,s=p
            obs[x,y,z]=(b,dict(s,waterlogged="false"))
        for i in self.matched:add(self.rows[i])
        m=r.measure(obs,self.rows,self.c,set())
        self.assertEqual(m["counts"],{"matched":3886,"unknown":14685})
        self.assertEqual(set(m["indices"]["matched"]),self.matched)
        for p in self.rows:add(p)
        for x,y,z,b in self.c["verified_pads"]:obs[x,y,z]=(b,{})
        self.assertRaises(ValueError,r.measure,obs,self.rows,self.c,{"kiln"})
        for _,mouth,cover in r.service_cells(self.c):
            for (x,_,z),base in ((mouth,"ladder"),(cover,"end_stone")):
                for h in (-2,-1,0):obs[x,h,z]=(base if h==-2 else "air",{})
        self.assertEqual(r.measure(obs,self.rows,self.c,set())["counts"]["air"],2)
        final=r.measure(obs,self.rows,self.c,set(r.BAYS))
        self.assertEqual(final["counts"],{"matched":18569,"removed_after_route":2})
        self.assertEqual(final["pad_counts"],{"matched":9})
        del obs[(13,-2,-3)]
        self.assertRaises(ValueError,r.measure,obs,self.rows,self.c,set(r.BAYS))

    def test_paths_and_unknowns(self):
        import verify_routes as vr
        all_cells=set()
        for lane,n in self.c["next_load"].items():
            order=self.jobs[lane]["loads"][n-1]
            needed=set(vr.required(lane,order["first"],order["count"]))
            for name,t,_,x,y,z,_ in self.c["pending_slab_approaches"]:
                if name==lane and order["first"]<=t<=order["last"]:
                    needed.update(((x,y,z+1),(x,y+1,z+1)))
            with (r.OUT/(lane+"-preflight.csv")).open() as f:
                actual={(int(row["x"]),int(row["y"]),int(row["z"]))for row in csv.DictReader(f)}
            self.assertEqual(actual,needed)
            self.assertFalse(needed&all_cells)
            all_cells.update(needed)
            obs={p:("air",{})for p in needed}
            self.assertTrue(r.clearance(obs,needed)["all_explicit_air"])
            a,b=sorted(needed)[:2]
            del obs[a]
            obs[b]=("stone",{})
            check=r.clearance(obs,needed)
            self.assertFalse(check["all_explicit_air"])
            self.assertEqual((check["unknown"],check["occupied"]),(1,1))

    def test_invalid_csv(self):
        with TemporaryDirectory() as d:
            f=Path(d)/"sample.csv"
            for vals in ("1,mud,64\n1,mud,2","55,empty,0","2,stone,65","1,mud,-1","1,empty,2","1,stone,0"):
                f.write_text("slot,item,count\n"+vals+"\n")
                self.assertRaises(ValueError,r.chest,f)
            f.write_text("slot,item,count\n1,empty,0\n2,,\n3,minecraft:mud,16\n")
            self.assertEqual(r.chest(f),{1:("empty",0),2:None,3:("mud",16)})
            for vals in ('0,0,0,air,\n0,0,0,stone,','1,2,3,air,[]','1,2,3,,{}'):
                f.write_text("x,y,z,block,states\n"+vals+"\n")
                self.assertRaises(ValueError,r.blocks,f)
            f.write_text("x,y,z,block,states\n-1,0,2,minecraft:air,\n0,0,0,,\n")
            self.assertEqual(r.blocks(f),{(-1,0,2):("air",{}),(0,0,0):None})

    def test_reference_lists(self):
        for saved,built in (("05-Fill.csv","To fill.csv"),("06-Movement.csv","Movement.csv")):
            self.assertEqual((r.ROOT/saved).read_text(),(r.OUT/built).read_text())

if __name__=="__main__":unittest.main(verbosity=2)
