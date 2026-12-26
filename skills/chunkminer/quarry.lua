-- A bounded planning module. The caller passes the contents of quarry.pi
-- and a Picat adapter with the query method. This module never touches a turtle.
local function plan(adapter,program,cfg,cursor)
  assert(type(adapter)=="table" and type(adapter.query)=="function","Missing Picat adapter")
  assert(type(program)=="string" and #program>0,"Supply the reviewed Picat source")
  assert(type(cfg)=="table" and #cfg==7,"Need x, top, z, width, depth, bottom, limit")
  for i=1,7 do
    local v=cfg[i]
    assert(type(v)=="number" and v%1==0 and math.abs(v)<=30000000,"Invalid integer")
  end
  local x,top,z,w,d,bottom,limit=table.unpack(cfg)
  assert(w>=1 and d>=1 and w<=16 and d<=16 and top>bottom and top-bottom<=1024)
  local total=w*d*(top-bottom)
  assert(limit>=1 and limit<=1024)
  assert(type(cursor)=="number" and cursor%1==0 and cursor>=0 and cursor<=total)
  if cursor==total then return {},cursor end
  local ok,solutions=adapter.query(program,"plan_cycle(Cfg,Cursor,Plan,Next)",{"Plan","Next"},
      {bind={Cfg=cfg,Cursor=cursor},timeout=10})
  assert(ok and type(solutions)=="table" and #solutions==1,"Planner unavailable or ambiguous")
  local p,n=solutions[1].Plan,solutions[1].Next
  assert(n==math.min(total,cursor+limit) and type(p)=="table" and #p==n-cursor+1,"Unexpected plan length")
  for j=1,n-cursor do
    local i=cursor+j-1
    local layer=math.floor(i/(w*d))
    local col=math.floor((i%(w*d))/d)
    local row=i%d
    if col%2==1 then row=d-1-row end
    local a=p[j]
    assert(type(a)=="table" and a.f=="mine" and type(a.args)=="table" and #a.args==1,"Wrong action")
    local pos=a.args[1]
    assert(type(pos)=="table" and #pos==3 and pos[1]==x+col and pos[2]==top-layer-1 and pos[3]==z-row,
      "Unexpected target")
  end
  local last=p[#p]
  assert(last=="dump" or (type(last)=="table" and last.f=="dump"),"Missing deposit marker")
  return p,n
end
return {plan=plan}
