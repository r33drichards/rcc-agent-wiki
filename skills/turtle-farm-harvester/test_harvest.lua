-- Run with standard Lua from this directory. First argument is a trusted local fake-world engine.
assert(not turtle,"Run with an isolated desktop Lua interpreter")
local engine=dofile(assert(arg[1],"Supply the local simulation engine file"))
local runner=dofile("harvester.lua")
local function run(w,d,hide)
  local world={start={x=0,y=1,z=0,facing="south",fuel=1000},chests={["0,2,0"]={}},blocks={}}
  for x=0,w-1 do for z=0,d-1 do world.blocks[x..",0,"..z]="minecraft:melon" end end
  world.blocks["0,0,0"]="minecraft:melon_stem"
  local _,state=engine.install(world)
  if hide then _G.sim=nil end
  local harvest,n=runner.run(w,d)
  assert(harvest==w*d-1)
  assert(state.pos().x==0 and state.pos().y==1 and state.pos().z==0 and state.facing()=="south")
  assert(state.block(0,0,0)=="minecraft:melon_stem")
  assert(turtle.getFuelLevel()==1000-n)
  local received=0
  for _,item in pairs(state.chest(0,2,0)) do received=received+item.count end
  assert(received==harvest)
  assert(runner.run(w,d)==0)
end
for _,hide in ipairs({true,false}) do
  for _,shape in ipairs({{1,1},{3,4},{4,3},{1,7},{5,1}}) do run(shape[1],shape[2],hide) end
end
local function refuse(fuel,blocks,chest,reason)
  engine.install({start={x=0,y=1,z=0,facing="south",fuel=fuel},
    blocks=blocks,chests={["0,2,0"]=chest}})
  local ok,e=pcall(runner.run,1,2)
  assert(not ok and tostring(e):find(reason,1,true),tostring(e))
end
refuse(1,{},{},"Insufficient trip reserve")
refuse(60,{["0,1,1"]="minecraft:stone"},{},"Path blocked")
refuse(60,{["0,0,0"]="minecraft:melon"},{items={{name="minecraft:stone",count=64}},capacity=1},"full output")
assert(turtle.getItemCount(1)>0)
print("PASS farm geometry, repeat, low fuel, blocked path, retained cargo")
