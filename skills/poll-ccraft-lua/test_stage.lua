local check=dofile("stage.lua")
local prior={revision="a",body="old"}
local wanted={revision="b",body="new"}
local other={revision="b",body="other"}
assert(check(wanted,prior,wanted,false)=="hold")
assert(check(wanted,prior,prior,true)=="stale")
assert(check(wanted,prior,other,true)=="mismatch")
assert(check(wanted,other,wanted,true)=="conflict")
assert(check(wanted,wanted,wanted,true)=="unchanged")
assert(check(wanted,prior,{revision="b",body=string.rep("x",65537)},true)=="invalid")
assert(check(wanted,{},wanted,true)=="inspect")
local decision,body=check(wanted,prior,wanted,true)
assert(decision=="stage" and body=="new")
print("PASS staged data only, seven rejection or no-change cases")
