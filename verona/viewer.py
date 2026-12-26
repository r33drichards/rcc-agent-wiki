"""Make the layer and load explorer. Everything it reads is part of the rebuild."""
import csv
import json

def render(root, summary, check, jobs):
    palette=[]
    cells=[]
    with (root/"Layers.csv").open(encoding="utf-8",newline="") as f:
        for r in csv.DictReader(f):
            part=(r["block"],r["states"],r["assignment"],int(r["ticket"] or 0),r["historical_check"])
            if part not in palette:palette.append(part)
            cells.append([int(r[k]) for k in "xyz"]+[palette.index(part)])
    data={"cells":cells,"palette":palette,"next":check["next_load"],
          "observed":check["staged_zero_based"],"covers":check["temporary_covers"],
          "summary":summary,"shipments":{lane:[
          {k:a[k] for k in ["first","last","blocks","feed","ticket_by_slot"]} for a in j["loads"]]
          for lane,j in jobs["lanes"].items()}}
    text=json.dumps(data,separators=(",",":")).replace("<",r"\u003c")
    (root/"Verona.html").write_text(PAGE.replace("/*PLAN*/",text),encoding="utf-8")

PAGE=r"""<!doctype html>
<html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'">
<title>Verona · Field book</title>
<style>
*{box-sizing:border-box}body{background:#f3f1e7;color:#202e2a;margin:0;font:15px/1.5 system-ui,sans-serif}
main{width:min(1280px,95%);margin:0 auto 4rem}header,.tools,.spread{display:flex;flex-wrap:wrap;align-items:center;gap:12px}
header{justify-content:space-between;padding:24px 0 15px;border-bottom:2px solid #223832}
h1,h2{font-family:Georgia,serif;font-weight:400;margin:0;line-height:1.2}h1{font-size:clamp(34px,5vw,58px)}
h2{font-size:28px}small,.eyebrow{font-size:12px}.eyebrow{font-weight:680;text-transform:uppercase;letter-spacing:.13em;color:#425952}
p{margin:.5rem 0}.muted{color:#535e54}strong,output{font-variant-numeric:tabular-nums}output{font-weight:bold}
progress{display:block;width:100%;height:9px;accent-color:#176f5e;margin-top:6px}
section{padding:20px 0;border-bottom:1px solid #bdbdad}.spread{justify-content:space-between}
select,button{font:inherit;color:inherit;border-radius:4px;background:#fffdf6;border:1px solid #c2c4b6;padding:7px}
input,button,select{cursor:pointer}input[type=range]{accent-color:#1e675b;min-width:120px;max-width:420px;flex:1;min-height:28px}
:focus-visible{outline:3px solid #d9792d;outline-offset:3px}label{display:flex;align-items:center;gap:7px;white-space:nowrap}
#diagram{display:block;aspect-ratio:79/41;width:100%;background:#182d2c;border-radius:5px;cursor:crosshair;margin:12px 0 8px}
#summary{font-size:13px}#hint{min-height:1.7em;font-weight:600}#key{display:flex;gap:6px 16px;flex-wrap:wrap;font-size:13px;margin-top:10px}
i{display:inline-block;border-radius:2px;width:.8rem;height:.8rem;margin-right:5px;vertical-align:middle;box-shadow:inset 0 0 0 1px #0002}
#chest{display:grid;grid-template-columns:repeat(9,1fr);gap:4px;margin:8px 0}
#chest button{position:relative;display:grid;gap:3px;justify-items:center;padding:6px 2px;line-height:1.25;min-width:0;font-size:13px}
#chest button span{color:#4c564e;font-size:11px}#chest button[data-s="full"]{background:#d2e6d8;border-color:#9eb6a7}
#chest button[data-s="gap"]{background:#ffe7cd;border-color:#d1ab7d}#chest button[data-s="empty"]{opacity:.45}
#chest button[aria-pressed=true]{box-shadow:inset 0 0 0 2px #206253}
#slotinfo{font-weight:550}.box{padding:12px 16px;background:#e7e6d9;border-radius:5px;margin-top:8px}
a{color:#1a6459}footer{margin:1rem 0}.scroll{overflow:auto}.wrap{min-width:600px}
@media(max-width:680px){.tools{gap:9px}select,button{padding:6px 4px;font-size:14px}header{padding-top:12px}
#diagram{width:750px}.box{padding:9px}#hint{min-height:3rem}}
</style>
<main>
<header><div><div class="eyebrow">The End &nbsp; / &nbsp; Construction register</div><h1>Verona</h1></div>
<div><div class="eyebrow">Historical survey · Offline</div><strong id="progress"></strong>
<progress aria-label="Matched routed blocks" id="meter"></progress><small id="stamp"></small></div></header>
<section>
<div class="spread"><h2>Plan &amp; section</h2><div class="tools">
<label>Display <select id="mode"><option value="material">Materials</option><option value="check">Last survey</option><option value="lane">Work lanes</option></select></label>
<label>Lane <select id="lane"><option value="">All</option><option>west</option><option>mid</option><option>east</option><option>pad</option><option>native</option></select></label>
<label>Ticket <select id="ticket"></select></label><button id="reset">Reset</button>
</div></div>
<div class="tools" style="margin-top:14px"><label for="layer">Local Y <output id="level"></output></label>
<button id="down" aria-label="Lower layer">−</button><input type="range" id="layer" min="-5" max="24" value="-1">
<button id="up" aria-label="Raise layer">+</button><label><input type="checkbox" id="cut" checked>Exact slice</label>
<span id="summary"></span></div>
<div class="scroll"><canvas id="diagram" width="1580" height="820" tabindex="0" aria-label="Floor plan. Use arrow keys to inspect local cells. North is at the top."></canvas></div>
<div id="hint" aria-live="polite"></div><div id="key"></div>
<p class="muted">North is up. The facade faces south. Move the pointer, tap or use the arrow keys to inspect a block. Turn off Exact slice for the highest visible block through the chosen level. Machine icons are omitted. Crosses mark ladder gaps and outlined boxes mark temporary covers at Y −1.</p>
</section>
<section><div class="spread"><h2>Double chest</h2><div class="tools">
<label>Station <select id="station"><option>west</option><option>mid</option><option>east</option></select></label>
<label>Load <select id="load"><option>1</option><option>2</option><option selected>3</option></select></label>
</div></div><p id="cargo"></p>
<div class="scroll"><div class="wrap"><div id="chest"></div></div></div>
<div class="box"><div id="slotinfo" aria-live="polite"></div><div id="need"></div></div>
<p class="muted">Each tile shows its one-based slot, ticket and target quantity. Green means fully staged at the old check. Orange means more was needed. An uncolored load has no current staging observation here. Check all 54 slots afresh before filling.</p></section>
<footer>Static field copy · <a href="Layers.csv">All modeled blocks</a> · <a href="To%20fill.csv">Historical gaps</a> · <a href="Movement.csv">Corrected fuel</a> · <a href="remaining.json">Remaining inputs</a></footer>
</main>
<script>
"use strict";
const d=/*PLAN*/;
const $=id=>document.getElementById(id), nice=x=>x.replaceAll('_',' '), fmt=n=>n.toLocaleString('en-US');
const paint={cobblestone:'#a5acae',cobblestone_stairs:'#7b959c',bamboo_planks:'#fac770',end_stone:'#dfdeb3',
end_stone_bricks:'#eddfbd',end_stone_brick_slab:'#c3ad86',end_stone_brick_stairs:'#fdeda2',mangrove_fence:'#d6877a',
mangrove_log:'#785758',mangrove_planks:'#bf6359',mangrove_slab:'#db8273',mangrove_stairs:'#9f493f',
mud:'#857e91',mud_bricks:'#bd946b',torch:'#fff351',ladder:'#ffba4d'};
const statuses={matched:'#69d2ae','pad confirmed':'#c0e782',unverified:'#708785',retained:'#e0d3b8',ladder:'#ffba4d'};
const lanes={west:'#61bcbd',mid:'#f2c466',east:'#df8d7b',native:'#d6d7bc',pad:'#abc186',ladder:'#ffba4d'};
const abbrev={mangrove_log:'logs',end_stone:'end',cobblestone:'cobble',bamboo:'bamboo',charcoal:'charcoal',mud:'mud',wheat:'wheat'};
const p=d.summary;
$('progress').textContent=fmt(p.matched)+' of '+fmt(p.routed)+' routed blocks · '+(100*p.matched/p.routed).toFixed(1)+'%';
$('meter').max=p.routed;$('meter').value=p.matched;$('stamp').textContent=p.survey_utc.replace('T',' ').replace('Z',' UTC');
const ctx=$('diagram').getContext('2d');
let cx=0,cz=0,visible=new Map();
function tickets(){
 let lane=$('lane').value,sel=$('ticket');sel.replaceChildren(new Option('All',''));
 const n={west:10,mid:10,east:9}[lane]||0;
 for(let i=1;i<=n;i++)sel.add(new Option(i,i));sel.disabled=!n;
}
function view(){
 const y=+$('layer').value,l=$('lane').value,t=+$('ticket').value,mode=$('mode').value;
 const pal=mode==='check'?statuses:mode==='lane'?lanes:paint;
 $('level').textContent=y;
 visible.clear();let total=0;
 for(const [x,h,z,k]of d.cells){
  if(h>y||($('cut').checked&&h!==y))continue;
  const [name,props,lane,ticket,status]=d.palette[k];
  if((l&&lane!==l)||(t&&ticket!==t))continue;
  let label=status==='ladder'?'ladder':(mode==='check'?status:mode==='lane'?lane:name);
  visible.set(x+','+z,{name,props,lane,ticket,status,h,label,x,z});total++;
 }
 let used=new Set();
 for(const b of visible.values())used.add(b.label);
 $('key').replaceChildren();
 for(const k of [...used].sort()){
  const row=document.createElement('span'),icon=document.createElement('i');
  icon.style.background=pal[k];row.append(icon,document.createTextNode(nice(k)));$('key').append(row);
 }
 $('summary').textContent=fmt(total)+' model cells · '+fmt(visible.size)+' visible';
 draw();
}
function draw(){
 const mode=$('mode').value,pal=mode==='check'?statuses:mode==='lane'?lanes:paint;
 ctx.fillStyle='#182d2c';ctx.fillRect(0,0,1580,820);ctx.font='17px system-ui';ctx.textAlign='center';ctx.fillStyle='#b2c6c0';
 for(let x=-35;x<=35;x+=5){ctx.fillText(x,790+20*x,32);ctx.fillText(x,790+20*x,802)}
 for(let z=-15;z<=15;z+=5){ctx.fillText(z,22,416+20*z);ctx.fillText(z,1556,416+20*z)}
 ctx.fillStyle='#243938';
 for(let z=-17;z<=17;z++)for(let x=-37;x<=37;x++)ctx.fillRect(780+x*20,400+z*20,19,19);
 for(const b of visible.values()){
  const x=780+b.x*20,z=400+b.z*20;
  ctx.fillStyle=pal[b.label]||'#f1f0d1';
  if(b.status==='ladder'){ctx.font='bold 24px system-ui';ctx.fillText('×',x+10,z+18)}
  else ctx.fillRect(x,z,19,19);
  if(Object.values(d.covers).some(c=>b.x===c[0]&&b.h===c[1]&&b.z===c[2])){
    ctx.strokeStyle='#1f2021';ctx.lineWidth=3;ctx.strokeRect(x+3,z+3,13,13);
  }
 }
 ctx.strokeStyle='#101c1b';ctx.lineWidth=6;ctx.strokeRect(780+20*cx,400+20*cz,20,20);
 ctx.strokeStyle='white';ctx.lineWidth=3;ctx.strokeRect(780+20*cx,400+20*cz,20,20);
 const b=visible.get(cx+','+cz);
 let s='('+[cx,b?b.h:$('layer').value,cz].join(', ')+')';
 if(!b)s+=' · No visible model cell';
 else if(b.status==='ladder')s+=' · Keep open for ladder';
 else{
  s+=' · '+nice(b.name)+(b.props!=='{}'?' '+b.props:'')+' · '+b.lane+(b.ticket?' ticket '+b.ticket:'')+' · '+b.status;
  if(Object.values(d.covers).some(c=>b.x===c[0]&&b.h===c[1]&&b.z===c[2]))s+=' · Temporary cover';
 }
 $('hint').textContent=s;
}
function pick(e){
 const b=$('diagram').getBoundingClientRect(),x=Math.floor((e.clientX-b.left)*79/b.width)-39,z=Math.floor((e.clientY-b.top)*41/b.height)-20;
 if(Math.abs(x)>37||Math.abs(z)>17)return;
 if(x!==cx||z!==cz){cx=x;cz=z;draw()}
}
$('diagram').onpointermove=pick;$('diagram').onclick=pick;
$('diagram').onkeydown=e=>{
 const v={ArrowDown:[0,1],ArrowUp:[0,-1],ArrowLeft:[-1,0],ArrowRight:[1,0]}[e.key];if(!v)return;e.preventDefault();
 cx=Math.max(-37,Math.min(37,cx+v[0]));cz=Math.max(-17,Math.min(17,cz+v[1]));draw();
};
function cargo(){
 const l=$('station').value,n=+$('load').value,a=d.shipments[l][n-1],known=n===d.next[l];
 $('cargo').textContent='Tickets '+a.first+'–'+a.last+' · '+fmt(a.blocks)+' blocks · '+a.feed.length+' raw slots';
 $('chest').replaceChildren();let gap={},first;
 for(let i=0;i<54;i++){
  const b=document.createElement('button'),f=a.feed[i],t=a.ticket_by_slot[i];
  const q=known?(d.observed[l][String(i)]||[null,0])[1]:null;
  let text='Slot '+(i+1)+' · ',tile='—',top=String(i+1);
  if(f){
   const [name,want]=f;
   text+='ticket '+t+' · '+nice(name)+' × '+want;
   tile=(abbrev[name]||nice(name))+' '+want;top+=' / T'+t;
   if(known){
    text+=' · '+q+' staged · '+(want-q)+' missing';
    b.dataset.s=q===want?'full':'gap';
    if(want>q){gap[name]=(gap[name]||0)+want-q;if(!first)first=b}
   }else text+=' · planned only';
  }else{b.dataset.s='empty';text+='leave empty'}
  const span=document.createElement('span');span.textContent=top;
  b.append(span,document.createTextNode(tile));b.title=text;b.setAttribute('aria-label',text);
  b.setAttribute('aria-pressed','false');b.onclick=()=>{
   for(const x of $('chest').children)x.setAttribute('aria-pressed',String(b===x));
   $('slotinfo').textContent=text;
  };
  $('chest').append(b);
 }
 $('need').textContent=known?'Missing at survey · '+Object.entries(gap).map(([k,v])=>fmt(v)+' '+nice(k)).join('  ·  '):'Plan only · No fresh contents recorded for this load.';
 (first||$('chest').firstChild).click();
}
$('lane').onchange=()=>{tickets();view();if(d.shipments[$('lane').value]){$('station').value=$('lane').value;$('station').onchange()}};
$('ticket').onchange=()=>{
 const l=$('lane').value,t=+$('ticket').value;
 if(t){$('station').value=l;$('load').value=1+d.shipments[l].findIndex(a=>a.first<=t&&t<=a.last);cargo()}
 view();
};
$('station').onchange=()=>{$('load').value=d.next[$('station').value];cargo()};$('load').onchange=cargo;
$('mode').onchange=$('cut').onchange=$('layer').oninput=view;
$('up').onclick=()=>{$('layer').stepUp();view()};$('down').onclick=()=>{$('layer').stepDown();view()};
$('reset').onclick=()=>{$('lane').value='';$('mode').value='material';$('layer').value=-1;$('cut').checked=true;cx=cz=0;tickets();view();$('station').value='west';$('station').onchange()};
tickets();view();cargo();
</script></html>"""
