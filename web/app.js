import * as scene from './scene.js'
const $=id=>document.getElementById(id)
const icons={
 fork:'M5 2v7q0 3 3 3h8q3 0 3-3V2M12 2v20',
 play:'M6 3l14 9-14 9Z',edit:'M4 15L16 3l5 5L9 20l-6 1Z M13 6l5 5',
 help:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0 M9 9q0-3 3-3t3 3q0 2-3 3v1m0 4v.2',
 film:'M3 4h18v16H3ZM7 4v16M17 4v16M3 9h4m-4 6h4M17 9h4m-4 6h4',
 code:'M7 6l-6 6 6 6m10-12 6 6-6 6M14 3l-4 18',chevron:'M6 9l6 6 6-6',
 undo:'M9 4L3 10l6 6M4 10h10q7 0 7 7v2',restart:'M3 4v6h6M3 10a9 9 0 1 1 1 7',
 grid:'M3 3h18v18H3ZM3 12h18M12 3v18',home:'M3 11l9-8 9 8M5 10v11h14V10M10 21v-7h4v7'
}
for(let i of document.querySelectorAll('i[data-icon]'))i.innerHTML='<svg fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" viewBox="0 0 24 24"><path d="'+icons[i.dataset.icon]+'"/></svg>'
async function engine(data){
 let result=window.kernel?JSON.parse(window.kernel(JSON.stringify(data))):await (await fetch('/step',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)})).json()
 if(result.error)throw Error(result.error)
 return result
}
const {levels,refs,replays}=window.catalogue||await (await fetch('/catalogue')).json()
let level,initialLevel,state,history=[],actions=[],edits=[],editing=false,busy=false,brush='Ground',index=0,custom=false,queue=[],timer
const clone=structuredClone
const compass={W:'West',E:'East',N:'North',S:'South'}, arrows={W:'←',E:'→',N:'↑',S:'↓'}
function showCarry(){
 let active=!editing&&state.skewered!=null&&state.status==='playing'
 $('carry').hidden=!active
 if(!active)return
 $('holdLabel').textContent='Skewered · Facing '+compass[state.facing].toLowerCase()
 let sides='NS'.includes(state.facing)?['W','E']:['N','S']
 sides.forEach((d,i)=>{
  const b=$(i?'stepB':'stepA')
  b.textContent=arrows[d]+' '+compass[d]
  b.title='Sidestep '+compass[d].toLowerCase()
  b.onclick=()=>move(d)
 })
}
function toast(s){clearTimeout(timer);$('toast').textContent=s;$('toast').hidden=false;timer=setTimeout(()=>$('toast').hidden=true,2900)}
function title(){
 $('name').textContent=level.name
 $('tag').textContent=custom?'CUSTOM PUZZLE':level.partial?'REPLAY EXCERPT':level.order>86?'TEST STAGE':'WORLD '+(level.world||1)+' · '+(level.draft?'DRAFT ':'PUZZLE ')+String(level.order).padStart(2,'0')
 $('levels').value=custom?'':index
}
const groups=new Map()
for(let [i,l] of levels.entries()){
 const group=l.partial||!l.world?'Replay excerpts & labs':'World '+l.world
 if(!groups.has(group)){
  let menu=document.createElement('optgroup')
  menu.label=group;groups.set(group,menu);$('levels').append(menu)
 }
 groups.get(group).append(new Option((l.partial?'Excerpt':l.draft?'Draft '+l.order:l.order>86?'Lab':l.order)+' · '+l.name,i))
}
for(let [i,l] of refs.entries())$('refList').add(new Option(l.order+' · '+l.name,i))
const campaignLength=refs.length
const labCount=levels.filter(l=>!l.world&&!l.partial).length
$('labsHint').hidden=!labCount
if(!refs.some(r=>r.clipSeconds!=null))$('motionHint').textContent='This compact build uses stills. Select a timestamp to compare. The full edition includes video.'
const reviews=replays.filter(r=>!r.partial).map(r=>r.order).sort((a,b)=>a-b)
$('replayInfo').textContent=reviews.length?'Full replay comparisons are available for puzzles '+reviews.join(', ')+'. Other boards have partial or unverified runs. Drafts may be unsolvable. Elevated interactions are experimental.':'These opening layouts have no verified wins. Cold Jag also has a separate mid-puzzle excerpt.'
function refresh(smooth=false,move=null,render=true){
 $('toast').hidden=true;showCarry()
 let pose=[]
 const sunk=state.platforms?.filter(deck=>deck.sunk).length
 if(sunk)pose.push(sunk===1?'1 platform sank':sunk+' platforms sank')
 if(level.partial)pose.push('Mid-puzzle replay · Cold Jag')
 if(state.riding!=null)pose.push('Riding sausage '+(state.riding+1)+' · half '+(state.sausages[state.riding].pos.every((n,i)=>i===2||n===state.pos[i])?'1':'2'))
 if(state.looseFork)pose.push(state.looseFork.lost?'Fork lost':state.looseFork.pinned!=null?'Fork pinned':'Fork detached')
 if(state.head!=null)pose.push('Carrying sausage '+(state.head+1)+' overhead')
 if(level.goal?.returnHome===false)pose.push('Finish by cooking all sides')
 $('pose').hidden=!pose.length;$('pose').textContent=pose.join('\n')
 const duration=render?scene.show(state,smooth,move):0
 $('moves').textContent=history.length
 $('undo').disabled=!history.length
 let heat=state.sausages.flatMap(b=>b.heat)
 $('cooked').textContent=heat.filter(h=>h===1).length+' / '+heat.length
 $('heat').replaceChildren()
 state.sausages.forEach((b,i)=>{
  let div=document.createElement('div');div.title='Sausage '+(i+1)+' · top / bottom'
  for(let face of [1-b.down,b.down])for(let j=0;j<2;j++){
   let el=document.createElement('span');el.className=['','done','burn'][b.heat[face*2+j]];div.append(el)
  }
  $('heat').append(div)
 })
 $('state').textContent=JSON.stringify({state,level,actions:actions.join('')},null,2)
 $('result').hidden=editing||state.status==='playing'
 $('message').textContent=({won:'Puzzle complete',burned:'Burned sausage',lost:state.playerLost?'Stephen fell into the water':'Sausage lost in the water'})[state.status]||''
 $('again').textContent=state.status==='won'&&!custom&&index+1<campaignLength?'Next puzzle':state.status==='won'?'Restart':'Undo'
 return duration
}
function mode(edit){
 stopRun()
 editing=edit;$('edit').classList.toggle('selected',edit);$('play').classList.toggle('selected',!edit)
 $('playing').hidden=$('keys').hidden=edit;$('editing').hidden=!edit
 queue=[];controls()
}
async function start(reset=true){
 if(busy)return
 busy=true
 try{
  let initial=await engine({level});document.activeElement.blur()
  state=initial;history=[];actions=[];mode(false);title();scene.layout(level,false,reset);refresh()
 }catch(e){toast(e.message)}finally{busy=false}
}
async function load(i){
 if(busy){$('levels').value=custom?'':index;return}
 index=+i;custom=false;level=clone(levels[index]);initialLevel=clone(level);edits=[]
 $('refList').value=Math.max(0,refs.findIndex(r=>r.order===level.order));frame(0)
 await start()
}
// Demonstrations use the same transition and undo history as manual inputs.
let watching=false
function stopRun(){
 watching=false
 $('stopRun').hidden=true
}
$('stopRun').onclick=stopRun
async function watch(replay,opening){
 if(busy||watching)return
 side()
 await load(opening)
 if(editing||history.length||index!==opening)return
 watching=true
 $('stopRun').hidden=false
 try{
  for(const action of replay.actions){
   if(!watching)break
   const count=history.length
   await move(action,true)
   if(history.length!==count+1)break
  }
 }finally{stopRun()}
}
addEventListener('replay-step',({detail})=>{
 detail.busy=busy
 if(busy||watching||!['N','E','S','W'].includes(detail.action))return
 detail.done=move(detail.action,true,false)
})
async function move(action,automatic=false,animate=true){
 if(!automatic)stopRun()
 if(editing||!state||state.status!=='playing')return
 if(busy){if(queue.length<8)queue.push(action);return}
 busy=true
 try{
  let {state:next,reason,recoil=[]}=await engine({level,state,action,explain:true})
  if(JSON.stringify(next)!==JSON.stringify(state)||recoil.length){
   history.push(state);actions.push(action);state=next
   if(!animate){
    refresh(false)
   }else if(recoil.length){
    const reverse={N:'S',E:'W',S:'N',W:'E'}[action]
    for(const transient of recoil){
     let duration=scene.show(transient,true,action)
     await new Promise(r=>setTimeout(r,duration+5))
     duration=scene.show(next,true,reverse)
     await new Promise(r=>setTimeout(r,duration+5))
    }
    refresh(false,null,false)
   }else{
    const duration=refresh(true,action)
    await new Promise(r=>setTimeout(r,duration+5))
   }
  }else toast(reason||'Blocked')
 }catch(e){toast(e.message)}finally{busy=false}
 if(queue.length)move(queue.shift())
}
function undo(){
 stopRun()
 queue=[]
 if(history.length){state=history.pop();actions.pop();refresh(true)}
}
$('undo').onclick=undo;$('restart').onclick=()=>start(false)
$('again').onclick=()=>state.status==='won'?(custom||index+1>=campaignLength?start():load(index+1)):undo()
$('levels').onchange=e=>load(e.target.value)
$('play').onclick=()=>{if(editing)start()}
$('edit').onclick=()=>{if(!busy&&!editing){mode(true);drawEdit(true)}}
$('test').onclick=()=>start()
function drawEdit(reset=false){
 $('returnHome').checked=level.goal?.returnHome!==false;$('title').value=level.name;title();$('back').disabled=!edits.length
 scene.layout(level,true,reset)
 let [x,y,z]=level.player.pos
 let i=level.platforms?.some(d=>!d.sunk&&d.cells.some(p=>p.join()===level.player.pos.join()))?-1:level.sausages.findIndex(({pos:[a,b,c],axis})=>c===z-1&&((a===x&&b===y)||(a+(axis==='X')===x&&b+(axis==='Y')===y)))
 state={...level.player,head:level.head??null,riding:i<0?null:i,looseFork:level.looseFork,platforms:level.platforms||[],status:'playing',sausages:level.sausages.map(b=>({heat:[0,0,0,0],down:0,...b}))}
 history=[];actions=[];refresh()
}
function record(){edits.push(clone(level));custom=true}
$('returnHome').onchange=e=>{record();level.goal={...level.goal,returnHome:e.target.checked};drawEdit()}
$('title').onchange=e=>{record();level.name=e.target.value||'Untitled';drawEdit()}
$('back').onclick=()=>{if(edits.length){level=edits.pop();drawEdit()}}
function draft(name='Untitled',order=0){
 if(busy)return
 level={name,order,terrain:[[0,0,0],[1,0,0]],grills:[],ladders:[],walls:[],player:{pos:[0,0,0],facing:'E'},sausages:[],goal:{cookAll:true,returnHome:true}}
 initialLevel=clone(level)
 custom=true;edits=[];mode(true);drawEdit(true)
}
$('new').onclick=()=>draft()
$('trace').onclick=()=>{let l=refs[+$('refList').value];draft(l.name,l.order)}
const tips={Ground:'Replace a column with grass at this height.',Grill:'Place a grill. E/W lays the bars across X, N/S along Y.',Wall:'Place a solid block at this height.',Rail:'Block this whole tile with a rail. E/W runs along X, N/S along Y.',Fence:'Block the edge in the selected direction. Both tiles stay usable.',Ladder:'Face the landing. Set the base at floor height or one tile above it for a hanging ladder.',Sausage:'Anchor the west or north end. E/W runs along X, N/S along Y.',Player:'Place the player facing the selected direction.',Dock:'Place a separate finish tile. Set Facing for the exit arrow. Remove it to finish at the start.',Fork:'Place a detached fork pointing in the selected direction.',Head:'Click to place a sausage above the player, along the selected axis.',Float:'Add a floating platform at this height.',Fragile:'Add a platform that sinks under weight unless braced.',Braced:'Add a suspended platform that needs support.',Remove:'Remove an object at this height. Click either half or a platform cell.',Water:'Clear the entire terrain column.'}
for(let key in tips){
 let b=document.createElement('button');b.textContent=key;b.onclick=()=>{brush=key;$('ladderSettings').hidden=key!=='Ladder';for(let e of $('brushes').children)e.classList.toggle('active',e===b);$('hint').textContent=tips[key];controls()}
 $('brushes').append(b)
}
$('brushes').firstChild.click()
function paint(p){
 if(!p||busy)return
 let [x,y,z]=p,dir=$('dir').value
 const different=q=>q[0]!==x||q[1]!==y,other=q=>different(q)||q[2]!==z
 record()
 if(['Ground','Grill','Water'].includes(brush)){
  for(const k of ['planks','crossBars','flowers'])if(level[k])level[k]=level[k].filter(different)
  if(brush==='Grill'&&'EW'.includes(dir))(level.crossBars??=[]).push(p)
  for(let k of ['terrain','grills'])level[k]=level[k].filter(different)
  if(brush!=='Water')level[brush==='Grill'?'grills':'terrain'].push(p)
 }else if(brush==='Player'){
  if(level.head!=null){
   const load=level.sausages[level.head]
   load.pos=load.pos.map((n,i)=>n+p[i]-level.player.pos[i])
  }
  level.player={pos:p,facing:dir}
 }
 else if(brush==='Dock')level.goal={...level.goal,returnHome:true,requireFacing:true,dock:{pos:p,facing:dir}}
 else if(brush==='Sausage')level.sausages.push({pos:p,axis:'EW'.includes(dir)?'X':'Y'})
 else if(brush==='Fork')level.looseFork={pos:p,facing:dir}
 else if(brush==='Head'){
  level.head??=level.sausages.length
  const [a,b,c]=level.player.pos
  level.sausages[level.head]={pos:[a,b,c+1],axis:'EW'.includes(dir)?'X':'Y'}
 }else if(['Float','Fragile','Braced'].includes(brush)){
  level.platforms??=[]
  level.platforms.push({cells:[p],kind:{Float:'floating',Fragile:'fragile',Braced:'suspended'}[brush]})
 }
 else if(brush==='Wall'||brush==='Rail'){
  level.walls=level.walls.filter(other);level.walls.push(p)
  if(level.railWalls)level.railWalls=level.railWalls.filter(o=>other(o.pos))
  if(level.shelfWalls)level.shelfWalls=level.shelfWalls.filter(other)
  if(level.stoneWalls)level.stoneWalls=level.stoneWalls.filter(other)
  if(brush==='Rail')(level.railWalls??=[]).push({pos:p,axis:'EW'.includes(dir)?'X':'Y'})
 }
 else if(brush==='Ladder')level.ladders.push({pos:p,dir,rise:Math.max(1,Math.min(32,Math.round(+$('rise').value||1)))})
 else if(brush==='Fence'){
  level.fences??=[]
  if(!level.fences.some(o=>!other(o.pos)&&o.dir===dir))level.fences.push({pos:p,dir})
 }
 else{
  for(let key of ['terrain','grills','planks','crossBars','flowers'])if(level[key])level[key]=level[key].filter(other)
  if(level.goal?.dock&&!other(level.goal.dock.pos))delete level.goal.dock
  if(level.railWalls)level.railWalls=level.railWalls.filter(o=>other(o.pos))
  if(level.shelfWalls)level.shelfWalls=level.shelfWalls.filter(other)
  if(level.stoneWalls)level.stoneWalls=level.stoneWalls.filter(other)
  if(level.fences)level.fences=level.fences.filter(o=>other(o.pos))
  level.walls=level.walls.filter(other);level.ladders=level.ladders.filter(o=>other(o.pos))
  if(level.looseFork&&!other(level.looseFork.pos))delete level.looseFork
  if(level.platforms)level.platforms=level.platforms.filter(deck=>deck.cells.concat(deck.blocks||[]).every(other))
  let head=level.sausages[level.head],pinned=level.sausages[level.looseFork?.pinned]
  level.sausages=level.sausages.filter(({pos:[a,b,c],axis})=>other([a,b,c])&&other([a+(axis==='X'),b+(axis==='Y'),c]))
  if(head)level.head=level.sausages.includes(head)?level.sausages.indexOf(head):null
  if(pinned)level.looseFork.pinned=level.sausages.includes(pinned)?level.sausages.indexOf(pinned):null
 }
 drawEdit()
}
function controls(){
 scene.controls({paint,hover:p=>$('hint').textContent=p.join(', ')+' · '+tips[brush],z:Math.max(0,Math.min(32,Math.round(+$('height').value||0))),grid:$('grid').classList.contains('on'),coords:$('coords').classList.contains('on'),pickObjects:brush==='Remove'})
}
$('height').oninput=controls
for(let k of ['grid','coords'])$(k).onclick=()=>{$(k).classList.toggle('on');controls()}
$('home').onclick=scene.home;$('minus').onclick=()=>scene.magnify(.82);$('plus').onclick=()=>scene.magnify(1.22)
for(let b of document.querySelectorAll('[data-d]'))b.onclick=()=>move(b.dataset.d)
onkeydown=e=>{
 if(['INPUT','SELECT','TEXTAREA','VIDEO'].includes(document.activeElement.tagName)&&document.activeElement!==$('levels')||e.ctrlKey||e.metaKey)return
 let k=e.key.toLowerCase(),d=({w:'N',a:'W',s:'S',d:'E',arrowup:'N',arrowleft:'W',arrowdown:'S',arrowright:'E'})[k]
 if(d){e.preventDefault();if(!e.repeat||!busy)move(d)}
 else if(k==='z'||k==='y')editing?$('back').click():undo()
 else if(k==='r'&&!editing)start(false)
 else if(k==='home')scene.home()
 else if(k==='g')$('grid').click()
 else if(k==='c')$('coords').click()
 else if(k==='escape')$('close').click()
}
let wasPressed=false
function pollUndo(){
 const pressed=Array.from(navigator.getGamepads()).some(g=>g?.mapping==='standard'&&g.buttons[3]?.pressed)
 if(pressed&&!wasPressed&&!editing&&document.hasFocus())undo()
 wasPressed=pressed
 requestAnimationFrame(pollUndo)
}
if(navigator.getGamepads)window.addEventListener('gamepadconnected',pollUndo,{once:true})
function side(id){
 stopRun()
 $('movie').pause()
 let close=!id||(!$(id).hidden&&!$('side').hidden)
 $('side').hidden=close;scene.resize()
 for(let [b,p] of Object.entries({debug:'inspector',help:'manual',ref:'reference'})){
  $(p).hidden=p!==id;$(b).classList.toggle('on',!close&&p===id)
 }
}
$('close').onclick=()=>side()
for(let [b,p] of Object.entries({debug:'inspector',help:'manual',ref:'reference'}))$(b).onclick=()=>side(p)
const player=$('movie')
let activeClip=null
const clipJumpButtons=['openingView','laterView','exitView']
function seekRecording(time){
 const ref=activeClip
 if(ref?.clipSeconds==null)return
 player.pause()
 const frame=Math.round(time*30)-Math.round(ref.clipSeconds*30)
 player.currentTime=Math.min(ref.frameCount-1,Math.max(0,frame))/30
}
for(const id of clipJumpButtons){
 $(id).onclick=()=>{
  if(!activeClip)return
  const {clipSeconds,clipDuration,revealSeconds,order}=activeClip
  const opening=levels.find(l=>l.order===order&&!l.partial)
  const when=opening.hdOpening!=null&&activeClip.hdStart!=null
    ? clipSeconds+(opening.hdOpening-activeClip.hdStart)/30 : opening.sourceSeconds
  seekRecording(id==='openingView' ? when : id==='laterView' ? revealSeconds : clipSeconds+clipDuration-2)
  $(id).blur()
 }
}
$('hdPoints').onchange=()=>{
 const select=$('hdPoints')
 if(select.value&&activeClip?.hdStart!=null){
  seekRecording(activeClip.clipSeconds+(+select.value-activeClip.hdStart)/30)
  select.selectedIndex=0
 }
 select.blur()
}
player.onloadedmetadata=()=>{
 $('hdPoints').disabled=false
 for(const id of clipJumpButtons)$(id).disabled=false
}
async function showClip(l){
 if(activeClip===l)return
 activeClip=l
 document.querySelector('label[for=hdPoints]').textContent='World '+l.world+' recording'
 const points=levels.find(b=>b.order===l.order&&!b.partial)?.hdFrames
 $('hdTools').hidden=l.hdStart==null||!points
 $('hdPoints').disabled=true
 $('hdPoints').replaceChildren(new Option('Inspect a recorded view…',''))
 $('hdStamp').textContent=''
 for(const f of points||[]){
  $('hdPoints').add(new Option((f/30).toFixed(2)+' s  ·  frame '+f,String(f)))
 }
 for(const id of clipJumpButtons)$(id).disabled=true
 $('stamp').textContent=''
 $('laterView').title='Jump to '+l.revealSeconds+' seconds in the recording'
 player.pause()
 if(player.src.startsWith('blob:'))URL.revokeObjectURL(player.src)
 player.removeAttribute('src')
 player.load()
 $('motion').hidden=l.clipSeconds==null
 if(l.clipSeconds==null){player.removeAttribute('src');player.load();return}
 const source=window.clips?.[l.order]||await (await fetch('/reference/'+l.order+'.webm')).blob()
 if(l!==activeClip)return
 player.src=typeof source==='string'?source:URL.createObjectURL(source)
 player.defaultPlaybackRate=player.playbackRate=+$('speed').value
}
$('speed').onchange=()=>{player.defaultPlaybackRate=player.playbackRate=+$('speed').value;$('speed').blur()}
player.ontimeupdate=()=>{
 if(activeClip?.clipSeconds==null)return
 const j=Math.min(activeClip.frameCount-1,Math.round(player.currentTime*30))
 $('stamp').textContent=((Math.round(activeClip.clipSeconds*30)+j)/30).toFixed(2)+'s'
 if(activeClip.hdStart!=null){
  const frame=activeClip.hdStart+j
  $('hdStamp').textContent=(frame/30).toFixed(2)+' s · '+frame
 }
}
for(let [id,delta] of [['prevFrame',-1],['nextFrame',1]])$(id).onclick=()=>{
 player.pause()
 if(!Number.isFinite(player.duration))return
 player.currentTime=Math.max(0,Math.min(player.duration-1/60,(Math.floor(player.currentTime*30+.01)+delta)/30))
}
function frame(j){
 let l=refs[+$('refList').value],key=l.order+'-'+j+'.jpg'
 showClip(l)
 const opening=levels.findIndex(lv=>lv.order===l.order&&!lv.partial)
 const board=levels[opening],time=l.titleSeconds
 const status={layout:'Layout reviewed · completion unverified',replay:'Full replay checked',reachable:'Win found in simulator',draft:'Completion unverified'}
 $('timecode').textContent='World '+l.world+' · Title '+Math.floor(time/60)+':'+(time%60).toFixed(2).padStart(5,'0')
 $('evidence').textContent=(status[board.review]||status.draft)+' · '+(board.uncertainty||'Unseen edges and starting poses are inferred.')
 $('playRef').onclick=()=>load(opening)
 $('still').src=window.stills?window.stills[key]:'/reference/'+key
 $('frames').replaceChildren();$('marks').replaceChildren()
 const replay=replays.find(r=>r.order===l.order)
 $('compare').hidden=!replay
 $('watch').hidden=!replay||!!replay.partial
 $('watch').onclick=()=>watch(replay,opening)
 if(replay?.partial)$('evidence').textContent+=typeof replay.level==='object'?' Checkpoints load a reconstructed mid-puzzle position.':' A partial replay is available.'
 if(replay)for(let [step,time] of replay.checkpoints){
  let b=document.createElement('button')
  b.textContent=step+' · '+time+'s'
  b.onclick=async()=>{
   if(busy)return
   let i=levels.findIndex(lv=>lv.order===l.order&&!!lv.partial===!!replay.midPuzzle)
   let original=typeof replay.level==='object'?replay.level:levels[i]
    player.pause()
    if(l.clipSeconds!=null&&time>=l.clipSeconds&&time<l.clipSeconds+l.clipDuration)seekRecording(time)
   busy=true
   try{
    let s=await engine({level:original}),h=[],a=[]
    for(let action of replay.actions.slice(0,step)){
     h.push(s);a.push(action)
     s=await engine({level:original,state:s,action})
    }
    index=i;custom=false;level=clone(original);edits=[];state=s;history=h;actions=a
    mode(false);title();scene.layout(level,false,true);refresh()
    let name=l.order+'-step'+step+'.jpg'
    $('still').src=window.stills?window.stills[name]:'/reference/'+name
    for(let el of [...$('marks').children,...$('frames').children])el.classList.toggle('on',el===b)
    b.blur()
   }catch(e){toast(e.message)}finally{busy=false}
  }
  $('marks').append(b)
 }
 l.frames.forEach((t,i)=>{let b=document.createElement('button');b.textContent=t+'s';b.classList.toggle('on',j===i);b.onclick=()=>frame(i);$('frames').append(b)})
}
$('refList').onchange=()=>{frame(0);$('refList').blur()}
function download(data,suffix,filename=level.name){
 let url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}))
 let a=document.createElement('a');a.href=url;a.download=filename+suffix+'.json';a.style.display='none';document.body.append(a);a.click();setTimeout(()=>{a.remove();URL.revokeObjectURL(url)},5000)
}
$('export').onclick=()=>download(level,'')
$('exportInitial').onclick=()=>download(initialLevel,'-initial',initialLevel.name)
$('save').onclick=()=>download({level,actions:actions.join('')},'-replay')
$('import').onclick=()=>$('file').click()
$('load').onclick=()=>$('replay').click()
for(let id of ['file','replay'])$(id).onchange=async e=>{
 let f=e.target.files[0];e.target.value='';if(!f||busy)return
 busy=true
 try{
  let data=JSON.parse(await f.text()),l=id==='file'?data:data.level
  if(typeof l==='string'){
   const order=parseInt(l,10)
   l=levels.find(lv=>lv.order===order&&!!lv.partial===!!data.midPuzzle)
  }
  if(!l||typeof l.name!=='string')throw Error('Missing level name')
  let s=await engine({level:l}),h=[],a=[]
  l.ladders??=[];l.walls??=[]
  if(id==='replay')for(let action of data.actions){
   let n=await engine({level:l,state:s,action})
   if(JSON.stringify(s)!==JSON.stringify(n)){h.push(s);a.push(action)}s=n
  }
  level=l;initialLevel=clone(l);custom=true;edits=[];mode(id==='file')
  if(editing)drawEdit(true)
  else{title();history=h;actions=a;state=s;scene.layout(level,false);refresh()}
 }catch(err){toast('Import failed · '+err.message)}finally{busy=false}
}
await load(Math.max(0,levels.findIndex(l=>l.order===2)))
