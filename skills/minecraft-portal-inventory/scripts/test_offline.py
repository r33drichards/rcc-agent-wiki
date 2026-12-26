"""Exercise the survey pipeline on invented records. No client or network."""
import sys
import unittest
from pathlib import Path
import sqlite3
import tempfile
from contextlib import closing

def local_only(event, args):
    if event.startswith("socket."):
        raise AssertionError("No network in fixture tests")
if __name__=="__main__":
    sys.addaudithook(local_only)

from scan_inventory import init_db, record_scan, store_result, finish_portal
from complete_chest_pairs import save_pairs, begin_pairs
from server_chest_reads import parse_chest
from init_dashboard import init_dashboard

class InventoryChecks(unittest.TestCase):
    def test_snbt(self):
        p=(0,1,2)
        c='{id:"minecraft:chest",x:0,y:1,z:2,'
        self.assertEqual(parse_chest(p,c+'Items:[]}')["status"],"empty")
        self.assertEqual(parse_chest(p,c+'LootTable:"example:loot"}')["status"],"loot_pending")
        self.assertRaises(ValueError,parse_chest,(1,1,2),c+'Items:[]}')
        item='{Slot:2b,id:"minecraft:mud",count:3}'
        self.assertRaises(ValueError,parse_chest,p,c+'Items:['+item+','+item+']}')
    def test_bad_slots(self):
        import nbtlib
        from scan_inventory import item_rows
        prefix='{id:"minecraft:chest",'
        self.assertRaises(ValueError,parse_chest,(0,0,0),'{id:"minecraft:chest"}')
        for slot,count in [(27,1),(38,-3),(-1,1),(4,0),(4,-3)]:
            items='[{Slot:%d,id:"minecraft:mud",count:%d}]' % (slot,count)
            self.assertRaises(ValueError,parse_chest,(0,0,0),prefix+'Items:'+items+'}')
            self.assertRaises(ValueError,item_rows,nbtlib.parse_nbt(items))
    def test_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            base=Path(tmp)
            way=base/"points.md"
            way.write_text("|Waypoint|Dimension|Coordinates|\n|---|---|---|\n|demo|minecraft:the_end|4, 8, 4|\n")
            file=base/"fixture.db"
            with closing(init_db(file,3,False,way)) as db:
                self.assertRaises(ValueError,init_dashboard,file,base/"partial","demo","inventory")
                portal=db.execute("SELECT * FROM portals").fetchone()
                chunks={(0,0)}
                halves={i:(4+i,8,4,"minecraft:chest",side,"north") for i,side in enumerate(["left","right"])}
                record_scan(db,portal,(4.5,8,4.5),"waypoint",(0,255),chunks,chunks,halves,False)
                finish_portal(db,portal,chunks,chunks)
                self.assertEqual(db.execute("SELECT scan_status FROM portals").fetchone()[0],"partial")
                group={}
                with db:
                    for c in db.execute("SELECT * FROM chests ORDER BY id").fetchall():
                        pos=(c["x"],c["y"],c["z"])
                        group[pos]=c
                        raw='{id:"minecraft:chest",Items:[{Slot:2b,id:"minecraft:mud",count:3}]}'
                        store_result(db,c["id"],parse_chest(pos,raw))
                self.assertEqual(save_pairs(db,{"minecraft:the_end":group},True),1)
                finish_portal(db,portal,chunks,chunks)
                self.assertEqual(db.execute("SELECT scan_status FROM portals").fetchone()[0],"complete")
                self.assertRaisesRegex(ValueError,"pairing",init_dashboard,file,base/"unverified","demo","inventory")
                # Regression test a failed boundary pass in the real entrypoint with fake observations.
                from unittest.mock import patch
                import complete_chest_pairs as cli
                args=["complete_chest_pairs.py","--database",str(file),"--bridge-config","unused"]
                with patch.object(sys,"argv",args),patch.object(cli,"pending_visits",return_value=([],{(7,8,4)})):
                    with self.assertRaises(SystemExit) as exit_error:
                        cli.main()
                self.assertEqual(exit_error.exception.code,1)
                self.assertRaisesRegex(ValueError,"pairing",init_dashboard,file,base/"unresolved","demo","inventory")
                with patch.object(sys,"argv",args),patch.object(cli,"pending_visits",return_value=([],set())):
                    cli.main()
                self.assertEqual(db.execute("SELECT value FROM metadata WHERE key='chest_pair_check'").fetchone()[0],"full")
                begin_pairs(db)
                self.assertRaisesRegex(ValueError,"pairing",init_dashboard,file,base/"interrupted","demo","inventory")
                save_pairs(db,{"minecraft:the_end":group},True,verified=True)
                with db:db.execute("UPDATE portal_scan_chunks SET scanned_at=NULL")
                self.assertRaisesRegex(ValueError,"coverage",init_dashboard,file,base/"missing","demo","inventory")
                with db:db.execute("UPDATE portal_scan_chunks SET scanned_at='fixture'")
            self.assertRaises(ValueError,init_db,file,5,True,way)
            with closing(init_db(file,3,True,way)) as db:
                self.assertEqual(db.execute("SELECT COUNT(*) FROM chests").fetchone()[0],2)
            init_dashboard(file,base/"dashboard","demo","inventory")
            with closing(sqlite3.connect(base/"dashboard/data/inventory.db")) as db:
                self.assertEqual(db.execute("PRAGMA integrity_check").fetchone()[0],"ok")
                self.assertIsNone(db.execute("PRAGMA foreign_key_check").fetchone())
                n=db.execute("SELECT COUNT(DISTINCT container_id) FROM portal_full_chest_inventory").fetchone()[0]
                self.assertEqual(n,1)
                import ast
                db.row_factory=sqlite3.Row
                plugin=base/"dashboard/plugins/inventory_dashboard.py"
                queries={node.targets[0].id:node.value.value for node in ast.parse(plugin.read_text()).body
                         if isinstance(node,ast.Assign) and isinstance(node.value,ast.Constant) and isinstance(node.targets[0],ast.Name)}
                locations=db.execute(queries["LOCATIONS"],{"item":"minecraft:mud","portal":""}).fetchall()
                self.assertEqual([r["dimension"] for r in locations],["minecraft:the_end"]*2)
                summary=db.execute(queries["STORAGE"],{"status":"all","portal":""}).fetchone()
                self.assertEqual((summary["dimension"],summary["blocks"],summary["free_slots"]),("minecraft:the_end",2,52))
if __name__=="__main__":
    unittest.main(verbosity=2)
