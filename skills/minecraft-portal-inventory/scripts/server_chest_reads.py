import json
import queue
import re
import threading
import time
import urllib.request

import nbtlib
from mc_bridge import get_bridge, lua, rpc, server

BLOCK_DATA=re.compile(r'^(-?\d+), (-?\d+), (-?\d+) has the following block data: ([\s\S]*)$')

class ChestFeedback:
    def __init__(self):
        self.lines=queue.Queue()
        self.ready=threading.Event()
        self.error=None
        self.running=True
        self.last_command=0.0
        self.worker=threading.Thread(target=self.listen,daemon=True)

    def listen(self):
        bridge=get_bridge()
        request=urllib.request.Request(bridge.base+'/events',headers=bridge.headers)
        while self.running:
            try:
                with urllib.request.urlopen(request,timeout=25) as stream:
                    self.ready.set()
                    for raw in stream:
                        if not self.running:
                            return
                        if not raw.startswith(b'data:'):
                            continue
                        event=json.loads(raw[5:])
                        msg=event.get('payload',{}).get('text')
                        if isinstance(msg,str):
                            match=BLOCK_DATA.match(msg)
                            if match:
                                self.lines.put((time.monotonic(),tuple(map(int,match.groups()[:3])),match[4]))
            except (OSError,ValueError,TypeError) as err:
                self.error=str(err)
                if not self.running:
                    return
                self.ready.clear()
                time.sleep(.16)

    def start(self):
        self.worker.start()
        return self.ready.wait(3.0)

    def close(self):
        self.running=False

    def batch(self,points,timeout=1.85):
        requested=set(points)
        if not requested:
            return {}
        while not self.lines.empty():
            try:
                self.lines.get_nowait()
            except queue.Empty:
                break
        if not self.ready.wait(.6):
            return {}
        wait=.45-(time.monotonic()-self.last_command)
        if wait>0:time.sleep(wait)
        begun=time.monotonic()
        commands=[f'data get block {x} {y} {z}' for x,y,z in points]
        q='{'+','.join(json.dumps(c) for c in commands)+'}'
        lua('for _,s in ipairs('+q+') do player.connection:sendCommand(s) end;return true')
        self.last_command=begun
        results={}
        end=begun+timeout
        while requested:
            remain=end-time.monotonic()
            if remain<=0:
                break
            try:
                received,p,payload=self.lines.get(timeout=remain)
            except queue.Empty:
                break
            if received>=begun and p in requested:
                results[p]=payload
                requested.remove(p)
        return results

def feedback_path(point,path='',timeout=1.7):
    x,y,z=point
    before=rpc('chat.recent',n=18)['messages']
    prefix=f'{x}, {y}, {z} has the following block data: '
    command='data get block '+f'{x} {y} {z}'+(' '+path if path else '')
    server(command)
    end=time.monotonic()+timeout
    observed=[]
    while time.monotonic()<end:
        time.sleep(.09)
        after=rpc('chat.recent',n=18)['messages']
        for n in range(min(len(before),len(after)),-1,-1):
            if n==0 or before[-n:]==after[:n]:
                observed=after[n:]
                break
        for message in reversed(observed):
            if message.startswith(prefix):
                return message[len(prefix):],None
        errors=[s for s in observed if any(w in s.lower() for w in (
            'no elements matching', 'found no elements', 'position is not loaded',
            'not a block entity', 'unknown or incomplete command', 'out of world',
        ))]
        if errors:
            return None,errors[-1][:240]
    return None,'No server block-data response'

def parse_chest(pos,raw):
    tag=nbtlib.parse_nbt(raw)
    if not isinstance(tag,nbtlib.Compound):
        raise ValueError('Block NBT response was not a compound')
    if all(k in tag for k in ('x','y','z')) and tuple(int(tag[k]) for k in ('x','y','z'))!=pos:
        raise ValueError('Server NBT coordinate differs from chest location')
    ident=str(tag.get('id',''))
    if ident.removeprefix('minecraft:') not in ('chest','trapped_chest','shulker_box'):
        raise ValueError('Unexpected storage block entity: '+ident)
    loot=tag.get('LootTable',tag.get('loot_table'))
    inventory=tag.get('Items',tag.get('items'))
    if inventory is None and loot:
        inventory=nbtlib.List([])
    if not isinstance(inventory,nbtlib.List):
        raise ValueError("Missing or invalid item list without a loot table")
    items=[]
    for item in inventory:
        slot=int(item['Slot'] if 'Slot' in item else item['slot'])
        itemid=str(item['id'])
        count=int(item.get('count',item.get('Count',1)))
        if not 0 <= slot < 27 or count <= 0 or not itemid.strip():
            raise ValueError("Invalid storage half slot, count or item")
        components=item.get('components',item.get('tag'))
        items.append((slot,itemid,count,components.snbt() if components is not None else None,item.snbt()))
    if len({i[0] for i in items})!=len(items):
        raise ValueError('Chest NBT repeated an inventory slot')
    status='stocked' if items else 'loot_pending' if loot else 'empty'
    custom=tag.get('CustomName')
    if custom is None and 'components' in tag:
        custom=tag['components'].get('minecraft:custom_name')
    return {'status':status,'items':items,'raw_nbt':raw,
            'loot_table':str(loot) if loot else None,'custom_name_snbt':custom.snbt() if custom is not None else None,
            'error':None,'source':'server_block_nbt'}
