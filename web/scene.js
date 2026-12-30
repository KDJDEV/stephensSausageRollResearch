import * as T from './three.js'
import {RoundedBoxGeometry} from './rounded.js'

const vector=(x,y,z)=>new T.Vector3(x,z,y), origin=new T.Vector3(), tau=2*Math.PI
const dirs={N:[0,-1],E:[1,0],S:[0,1],W:[-1,0]}
const opposite={N:'S',E:'W',S:'N',W:'E'},stepMs=150,pickupContact=.6
const yaw=d=>-Math.atan2(dirs[d][1],dirs[d][0])
const angle=(a,b)=>Math.atan2(Math.sin(b-a),Math.cos(b-a))
const scene=new T.Scene(), camera=new T.OrthographicCamera(-6,6,5,-5,.1,300)
const renderer=new T.WebGLRenderer({antialias:true})
renderer.setPixelRatio(Math.min(2,devicePixelRatio))
renderer.shadowMap.enabled=true
renderer.shadowMap.type=T.PCFSoftShadowMap
const el=renderer.domElement, view=document.getElementById('view')
view.append(el)
scene.background=new T.Color(0x70cdd0)
scene.add(new T.HemisphereLight(0xfff9e8,0xc1ddff,1.95))
const sun=new T.DirectionalLight(0xffedcb,2.25)
sun.castShadow=true
sun.shadow.mapSize.set(2048,2048)
sun.shadow.normalBias=.018
sun.shadow.bias=-.00025
scene.add(sun,sun.target)
const board=new T.Group(), actors=new T.Group(), overlays=new T.Group(), waves=new T.Group()
scene.add(board,actors,overlays,waves)
const mats=new Map(),geos=new Map()
function mesh(group,geo,c,x,y,z,shadow=true){
 if(!mats.has(c))mats.set(c,new T.MeshStandardMaterial({color:c,roughness:.75}))
 let m=new T.Mesh(geo,mats.get(c));m.position.set(x,y,z);m.castShadow=shadow;m.receiveShadow=true;group.add(m);return m
}
function box(g,c,x,y,z,w,h,l,r=0,cast=true){
 let key=[w,h,l,r].join()
 if(!geos.has(key))geos.set(key,r?new RoundedBoxGeometry(w,h,l,2,r):new T.BoxGeometry(w,h,l))
 return mesh(g,geos.get(key),c,x,y,z,cast)
}
const sphere=new T.SphereGeometry(1,20,14)
function oval(g,c,x,y,z,w,h,l){let m=mesh(g,sphere,c,x,y,z);m.scale.set(w,h,l);return m}
function group(parent,x=0,y=0,z=0){let g=new T.Group();g.position.set(x,y,z);parent.add(g);return g}
const ocean=mesh(scene,new T.PlaneGeometry(500,500),0x4daab6,0,-.55,0,false)
ocean.rotation.x=-Math.PI/2
let seed=1
function rnd(){seed=seed*16807%2147483647;return seed/2147483647}
for(let i=0;i<260;i++){
 let x=rnd()*32-16,z=rnd()*28-14
 box(waves,[0x6ec3c8,0x84d1ce,0x56b5bd][i%3],x,-.54,z,[.17,.27,.5,.38][i%4],.008,.035,0,false)
 if(i%5===0)box(waves,0x98d9d4,x+.14,-.54,z+.08,.15,.008,.028,0,false)
}
const colors={
 1:[0x9ec74f,0x9ac54f,0xabcd59,0xa1c954,0xb9d968,0x91b746],
 2:[0xc0bb53,0xc6c158,0xb0b650,0xb6b958,0xdad178,0xa7ac44],
 3:[0xdbf2fa,0xcce6f4,0xe5f6fa,0xd2ecf4,0xf7fcff,0xbad7e8],
 4:[0x94b84c,0x88ac49,0x89b25a,0x9cb455,0xc3cf5f,0x7da143],
 5:[0xd6a563,0xd2a260,0xd9ab69,0xd1a96d,0xe7bf81,0xc49259],
 6:[0x91a669,0x9aab6c,0x91a561,0x859d65,0xbbc780,0x7a985c],
 7:[0xc1b796,0xcbbd96,0xc4bb99,0xc6b695,0xe4cea6,0xb7aa85]
}
function tile([x,y,z],grill){
 const palette=colors[level.world]||colors[1]
 let g=group(board,x,z,y)
 g.userData.editorCell=[x,y]
 const here=p=>p[0]===x&&p[1]===y&&p[2]===z
 if(!grill&&level.planks?.some(here)){
  box(g,0x76463b,0,-.42,0,.41,.73,.41,.055)
  for(let i of [-1,0,1])box(g,i?0xab6951:0xb77655,0,-.11,i*.33,.99,.22,.326,.024)
  return
 }
 if(grill&&level.crossBars?.some(here))g.rotation.y=Math.PI/2
 box(g,0x8d6047,0,-(z+.63)/2-.09,0,.995,z+.6,.995,.05)
 box(g,0xc68b5b,0,-.265,0,.998,.18,.998,.032)
 if(grill){
  box(g,0x443645,0,-.11,0,1,.22,1,.045)
  box(g,0xff6e17,0,-.016,0,.92,.06,.92).material.emissive.setHex(0xff5500)
  for(let i=-3;i<=3;i++)
   box(g,0x363343,i*.137,.012,0,.076,.08,.966,.016)
  for(let i of [-1,1])box(g,0x524450,0,.012,i*.463,.99,.08,.065,.012)
 }else{
  let green=palette[Math.floor(4*rnd())]
  const flowerBed=level.flowers?.some(here)
  box(g,flowerBed?0x76a44e:green,0,-.1,0,1,.20,1,.048)
  if(flowerBed){
   // Surface decorations are independent of the height and collision map.
   for(const [a,b] of [[-.26,-.06],[.18,-.26],[.2,.22]]){
    box(g,0x366933,a,.078,b,.041,.16,.041)
    oval(g,0xf32d26,a,.167,b,.119,.094,.119)
    oval(g,0xffc845,a,.25,b,.048,.025,.048)
   }
  }
  for(let i=0;i<(span>14?1:5);i++)box(g,palette[4+i%2],rnd()*.78-.39,.002,rnd()*.78-.39,.075,.008,.051,0,false)
 }
}
function label(value,x,y,z,size=.34){
 let c=document.createElement('canvas');c.width=256;c.height=86
 let ctx=c.getContext('2d');ctx.fillStyle='#173842df';ctx.beginPath();ctx.roundRect(4,4,248,78,24);ctx.fill()
 ctx.fillStyle='#fff';ctx.font='bold 46px monospace';ctx.textAlign='center';ctx.fillText(value,128,59)
 let m=new T.Sprite(new T.SpriteMaterial({map:new T.CanvasTexture(c),depthTest:false}))
 m.renderOrder=20;m.position.set(x,y,z);m.scale.set(size*2.9,size,1);overlays.add(m)
}
let level,target=new T.Vector3(),base,span,az,alt,zoom,state,chef,food=[],anim=null
let editing=false,showGrid=false,showCoords=false,planeZ=0
function home(){
 target.copy(base);az=.32;alt=.90;zoom=1;update()
}
function update(){
 const w=view.clientWidth,h=view.clientHeight
 const side=!document.getElementById('side').hidden&&w>840?Math.min(420,w*.44):0
 const gap=w>840?200:0
 const units=Math.max((span+2.9)*h/Math.max(240,w-gap-side),(span+2.1)*h/Math.max(240,h-85))*(editing?1.24:1)/zoom
 camera.top=units/2;camera.bottom=-units/2;camera.right=units*w/h/2;camera.left=-camera.right
 let shift=(side-gap)/2*units/h
 let aim=target.clone().add(new T.Vector3(Math.cos(az)*shift,0,-Math.sin(az)*shift))
 camera.position.copy(aim).add(new T.Vector3(Math.sin(az)*Math.cos(alt),Math.sin(alt),Math.cos(az)*Math.cos(alt)).multiplyScalar(70))
 camera.lookAt(aim);camera.updateProjectionMatrix();camera.updateMatrixWorld()
 dirty=true
}
export function resize(){renderer.setSize(view.clientWidth,view.clientHeight);if(base)update()}
window.addEventListener('resize',resize);resize()
function overlay(){
 for(let o of overlays.children)if(o.isSprite){o.material.map.dispose();o.material.dispose()}
 overlays.clear()
 if(showGrid||editing){
  for(let [x,y,z] of [...level.terrain,...level.grills]){
   for(let i of [-.495,.495]){
    box(overlays,0x557452,x+i,z+.061,y,.015,.009,1,0,false)
    box(overlays,0x557452,x,z+.061,y+i,1,.009,.015,0,false)
   }
  }
 }
 if(editing){
  let n=Math.ceil(span/2)+5, x=Math.round(base.x),y=Math.round(base.z)
  for(let i=-n;i<=n+1;i++){
   box(overlays,0x55979b,x+i-.5,planeZ-.051,y,.013,.01,2*n+1,0,false)
   box(overlays,0x55979b,x,planeZ-.051,y+i-.5,2*n+1,.01,.013,0,false)
  }
 }
 if(showCoords)for(let [x,y,z] of [...level.terrain,...level.grills])label([x,y,z].join(','),x,z+.19,y,.25)
 dirty=true
}
function layout(l,edit,reset=true){
 level=l;editing=edit;board.clear();seed=42
 let cells=[...l.terrain,...l.grills,...l.walls,l.player.pos,...l.sausages.flatMap(({pos:[x,y,z],axis})=>[[x,y,z],[x+(axis==="X"),y+(axis==="Y"),z]]),...(l.platforms||[]).flatMap(deck=>deck.cells.concat(deck.blocks||[]))]
 if(!cells.length)cells=[[0,0,0]]
 let dims=[0,1,2].map(i=>cells.map(p=>p[i]))
 let bounds=dims.map(a=>[Math.min(...a),Math.max(...a)])
 base=vector(...bounds.map(([a,b])=>(a+b)/2));base.y+=.17
 span=Math.max(...bounds.map(([a,b])=>b-a+1),3)
 waves.position.set(base.x,0,base.z)
 sun.target.position.copy(base);sun.position.copy(base).add(new T.Vector3(-6,13,6))
 let radius=span+3;Object.assign(sun.shadow.camera,{left:-radius,right:radius,bottom:-radius,top:radius});sun.shadow.camera.updateProjectionMatrix()
 l.terrain.forEach(p=>tile(p,false));l.grills.forEach(p=>tile(p,true))
 // A center rail is a full-cell wall in the simulator. Edge fences below
 // allow occupation on either side. Keep the two collision types distinct.
 const rails=new Map((l.railWalls||[]).map(o=>[o.pos.join(),o.axis]))
 const stone=new Set((l.stoneWalls||[]).map(p=>p.join()))
 for(let p of l.walls){
  const [x,y,z]=p,axis=rails.get(p.join())
  if(l.shelfWalls?.some(q=>q.join()===p.join())){
   box(board,0x8d6047,x,z+.31,y,.995,.62,.995,.04)
   box(board,0xc68b5b,x,z+.71,y,.998,.18,.998,.032)
   box(board,colors[l.world]?.[0]??0xdbf2fa,x,z+.9,y,1,.20,1,.048)
  }else if(stone.has(p.join())){
   // Keep each segment inside its solid cell, including above walkable gaps.
   const g=group(board,x,z,y)
   const joined=(dx,dy,dz)=>stone.has([x+dx,y+dy,z+dz].join())
   const above=joined(0,0,1),below=joined(0,0,-1)
   const rock=0x3b5966,slate=0x56788a
   box(g,rock,0,.46,0,.78,.85,.79,.10)
   if(above)box(g,slate,0,.9,0,.69,.2,.7,.04)
   if(below||above)box(g,slate,0,.095,0,.82,.19,.82,.05)
   for(const [dx,dy] of Object.values(dirs)){
    if(joined(dx,dy,0))box(g,rock,dx*.4,.48,dy*.4,dx ? .2 : .7,.73,dy ? .2 : .7,.04)
   }
   if(!above)box(g,0xb9dee8,0,.9,0,.86,.17,.86,.07)
   box(g,0x81a6af,-.14,.34,.397,.36,.09,.034,.014)
   box(g,slate,.22,.63,.397,.26,.12,.034,.014)
  }else if(axis){
   let g=group(board,x,z,y)
   if(axis==='Y')g.rotation.y=Math.PI/2
   // The darker foundation fills the entire blocked cell, even at an angle.
   box(g,0x955938,0,.034,0,.993,.068,.993,.017)
   for(let i of [-1,1])box(g,0xc2854f,0,.073,i*.409,.98,.021,.104,.01)
   for(let i of [-1,1])box(g,0x683c2e,i*.435,.47,0,.115,.94,.14,.028)
   for(let h of [.24,.51,.78])box(g,0x995134,0,h,0,1,.14,.11,.015)
  }else{
   const pier=z===0&&!l.terrain.some(q=>x===q[0]&&y===q[1])
   if(pier)box(board,0x766252,x,-.32,y,.89,.72,.89,.055)
   box(board,l.world===2?0x98563d:0x8f8b81,x,z+.5,y,.99,1,.99,.08)
  }
 }
 for(let {pos:[x,y,z],dir} of l.fences||[]){
  let g=group(board,x,z,y);g.rotation.y=yaw(dir)
  for(let i of [-1,1])box(g,0x673e2c,.5,.38,i*.43,.11,.80,.12,.025)
  for(let h of [.27,.59])box(g,0xc88750,.50,h,0,.08,.12,.95,.012)
 }
 for(let {pos:[x,y,z],dir,rise=1} of l.ladders){
  let g=group(board,x,z,y);g.rotation.y=yaw(dir)
  for(let i of [-1,1])box(g,0x814123,.42,rise/2+.05,i*.28,.09,rise+.15,.08,.015)
  for(let i=0;i<5*rise;i++)box(g,0xf2be63,.38,.13+i*.2,0,.085,.065,.56,.01)
 }
 if(l.player&&l.goal?.returnHome!==false){
  let {pos:[x,y,z],facing}=l.goal?.dock||l.player,g=group(board,x,z+.024,y);g.rotation.y=yaw(facing)
  if(!l.goal?.requireFacing){
   for(let i of [-1,1]){
    box(g,0xfffbd1,0,0,i*.43,.90,.022,.048,0,false)
    box(g,0xfffbd1,i*.43,0,0,.048,.022,.90,0,false)
   }
  }else for(let i of [-1,1]){
   box(g,0xfffbd1,.5,0,i*.427,1.87,.022,.048,0,false)
   box(g,0xfffbd1,.5+i*.91,0,0,.048,.022,.85,0,false)
   box(g,0xfffbd1,1.13,0,i*.12,.37,.023,.055,0,false).rotation.y=i*.73
  }
 }
 let used=new Set(cells.map(([x,y])=>x+','+y))
 for(let [x,y,z] of l.terrain){
  if([l.planks,l.flowers].some(cells=>cells?.some(p=>p[0]===x&&p[1]===y)))continue
  if(rnd()<.45||l.world===3||l.world===7)continue
  let d=Object.values(dirs).find(([a,b])=>!used.has([x+a,y+b].join()))
  if(!d)continue
  let g=group(board,x+d[0]*.39,z,y+d[1]*.39)
  for(let i of [-1,0,1])box(g,0x528a44,i*.05,.09,0,.047,.18,.05).rotation.z=-.39*i
  if(rnd()<.52)oval(g,0xffe595,0,.21,0,.068,.068,.068)
 }
 overlay();if(reset)home();else update()
}
function makeChef(){
 const player=group(actors)
 const g=group(player)
 // Uniform scale from feet to hat. The fork retains its one-cell reach.
 g.scale.setScalar(1/(1.17+.22))
 for(let i of [-1,1]){
  box(g,0x342d38,.04,.105,i*.16,.42,.2,.23,.07)
  oval(g,0xffad19,.08,.47,i*.265,.14,.21,.13)
  oval(g,0x593426,.245,.42,i*.27,.105,.112,.115)
 }
 box(g,0xf5a31c,0,.4,0,.5,.49,.55,.12)
 box(g,0xf44c2e,0,.62,0,.56,.135,.57,.06)
 box(g,0xd63b31,-.32,.58,.08,.3,.105,.15,.035).rotation.z=.37
 box(g,0xf7ad6b,.03,.82,0,.51,.44,.54,.13)
 box(g,0x5c3528,-.116,.86,0,.31,.39,.56,.11)
 for(let i of [-1,1])oval(g,0x261d20,.284,.832,i*.12,.026,.054,.036)
 oval(g,0xd7754f,.30,.775,0,.063,.055,.065)
 box(g,0xfff4da,0,1.057,0,.58,.2,.6,.063)
 for(let i of [-1,0,1])oval(g,0xfff9e8,-.045,1.17,i*.2,.315,i?.18:.22,.20)
 if(!state.looseFork)makeFork(player,false)
 return player
}
function makeFork(parent,loose){
 let g=group(parent,loose?-.86:0,loose?-.3:0,0)
 box(g,0x663a27,.525,.45,0,.73,.105,.115,.028)
 box(g,0x354250,.92,.45,0,.16,.14,.6,.025)
 for(let i of [-1,0,1]){
  box(g,0x394756,1.185,.45,i*.255,.555,.096,.095,.019)
  box(g,0xb7c9ce,1.408,.46,i*.255,.13,.081,.088,.022)
 }
 return g
}
const linkGeos=[]
for(let j=0;j<=1;j++)for(let f=0;f<=1;f++){
 // Two half-capsules split along the horizontal plane in local space.
 let points=[new T.Vector2(.411,0),new T.Vector2(.408,.53)]
 for(let k=1;k<=10;k++)points.push(new T.Vector2(.408*Math.cos(k*Math.PI/20),.53+.408*Math.sin(k*Math.PI/20)))
 let geo=new T.LatheGeometry(points,24,f*Math.PI,Math.PI)
 geo.rotateZ(j?-Math.PI/2:Math.PI/2)
 if(!j)geo.rotateX(Math.PI)
 linkGeos.push(geo)
}
function makeLink(b){
 let g=group(actors),roll=group(g)
 if(b.axis==='Y')g.rotation.y=-Math.PI/2
 for(let j=0;j<2;j++)for(let f=0;f<2;f++){
  let h=b.heat[f*2+j]
  mesh(roll,linkGeos[j*2+f],[0xd64c30,0x75301d,0x241d22][h],0,0,0)
  for(let i=0;i<3;i++){
   let x=(j?1:-1)*(.17+i*.171)
   box(roll,h?0x3b211b:0xf98456,x,(f?1:-1)*.400,0,.049,.021,.206,.01).rotation.y=.37
  }
 }
 for(let i of [-1,1])oval(roll,0x973b24,i*.94,0,0,.044,.085,.085)
 return g
}
let forkMesh,deckMeshes
function* deckLadders(deck){
 const attachments=deck.rung?[[deck.rung,deck.direction]]:[]
 for(const face of deck.ladderFaces||[]){
  const [dx,dy]=dirs[face]
  for(const high of deck.cells){
   const [x,y,z]=high
   const hasCell=(a,b)=>deck.cells.some(([u,v,w])=>u===x+a&&v===y+b&&w===z)
   if(!hasCell(dx,dy)&&(!hasCell(dy,-dx)||!hasCell(-dy,dx)))
    attachments.push([high,face])
  }
 }
 for(const [high,face] of attachments){
  const [dx,dy]=dirs[face], [x,y,z]=high
  let bottom=z-1
  while(deck.blocks?.some(([u,v,w])=>u===x&&v===y&&w===bottom-1))bottom--
  yield {high,face,low:[x+dx,y+dy,bottom]}
 }
}
function makeDeck(deck){
 let g=group(actors),wood={floating:0xc67d41,fragile:0xab503b,suspended:0x8b694c}[deck.kind]
 if(!deck.rigid&&level.structures==='tables'&&deck.cells.length>1){
  const xs=deck.cells.map(p=>p[0]),ys=deck.cells.map(p=>p[1])
  for(let x of [Math.min(...xs)+.08,Math.max(...xs)-.08])
   for(let y of [Math.min(...ys)+.08,Math.max(...ys)-.08])
    box(g,0x71482f,x,deck.cells[0][2]-.56,y,.18,.88,.18,.023)
 }
 if(deck.rigid){
  const table=level.structures==='tables'
  wood=table?0xbf7540:level.liftHeight?0xe7e1ef:0x379799
  for(let [x,y,z] of deck.blocks){
   if(table){
    const leg=z===deck.cells[0][2]-2, w=leg?.62:.985
    box(g,leg?0x79412d:0x945330,x,z+.47,y,w,.97,w,.055)
    for(let h of [.12,.8])box(g,0xbd7343,x,z+h,y,w+.015,.082,w+.015,.01)
    continue
   }
   box(g,level.liftHeight?0xaba5bf:0x28556a,x,z+.453,y,.95,.96,.95,.063)
   box(g,level.liftHeight?0xf7f3ff:0x79d3c8,x,z+.91,y,.98,.12,.98,.034)
   box(g,level.liftHeight?0xd4cde3:0x509fa0,x,z+.31,y,.969,.105,.97,.022)
  }
 }
 for(let [x,y,z] of deck.cells){
  if(deck.hot?.some(p=>p[0]===x&&p[1]===y&&p[2]===z)){
   box(g,0x352f32,x,z-.09,y,1,.21,1,.034)
   for(let j=-2;j<=2;j++)box(g,0xff8e29,x+.18*j,z+.03,y,.087,.063,.92,.02)
   continue
  }
  box(g,0x483b34,x,z-.166,y,.99,.22,.99,.048)
  for(let j of [-1,0,1]){
   box(g,wood,x,z-.032,y+j*.322,.985,.13,.303,.022)
   if(span<=14)for(let i of [-1,1])oval(g,0x614535,x+i*.385,z+.035,y+j*.322,.028,.01,.028)
  }
 }
 for(const {high,face,low} of deckLadders(deck)){
  const [x,y,z]=high,r=group(g,x,low[2],y),rise=z-low[2]
  r.rotation.y=yaw(face)
  for(let i of [-1,1])box(r,0x783921,.54,rise/2,i*.28,.09,rise,.08,.015)
  for(let i=0;i<5*rise;i++)box(r,0xf2be63,.58,.1+i*.2,0,.085,.065,.56,.01)
 }
 return g
}
// During a fall every actor finishes the push, roll or turn on the
// departure plane before any height changes. Undo runs the same path back.
function dropsBetween(a,b){
 const descends=(x,y)=>x&&y&&(y.pos[2]<x.pos[2]||(!x.lost&&y.lost))
 return (!a.playerLost&&b.playerLost)||descends(a,b)||
  b.sausages.some((link,i)=>descends(a.sausages[i],link))||
  b.platforms?.some((k,i)=>k.sunk&&!a.platforms[i].sunk)||
  descends(a.looseFork||a,b.looseFork)
}
function motionPhase(progress){
 const {slide,length,reverse}=anim
 const elapsed=(reverse?1-progress:progress)*length
 const u=slide?Math.min(1,elapsed/slide):1
 const across=u*u*(3-2*u)
 const down=length>slide?Math.max(0,(elapsed-slide)/(length-slide))**2:across
 return reverse?[1-across,1-down]:[across,down]
}
function ladderMove(from,to,key,platforms){
 const same=(a,b)=>a.every((v,i)=>v===b[i])
 // Any upward player displacement is a ladder ascent; trust the actual state delta.
 if(to[2]>from[2])return {rise:to[2]-from[2],ascending:true}
 const match=(low,high,upKey)=>{
  if(same(from,low)&&same(to,high)&&(!key||key===upKey))
   return {rise:high[2]-low[2],ascending:true}
  if(same(from,high)&&same(to,low)&&(!key||key===opposite[upKey]))
   return {rise:high[2]-low[2],ascending:false}
 }
 for(const rung of level.ladders||[]){
  const [dx,dy]=dirs[rung.dir],low=rung.pos
  const high=[low[0]+dx,low[1]+dy,low[2]+(rung.rise||1)]
  const result=match(low,high,rung.dir)
  if(result)return result
 }
 for(const deck of platforms||[]){
  if(deck.sunk)continue
  for(const {high,low,face} of deckLadders(deck)){
   const result=match(low,high,opposite[face])
   if(result)return result
  }
 }
}
function ladderPoint(from,to,climb,progress){
 const elapsed=Math.max(0,Math.min(anim.length,progress*anim.length))
 const ease=t=>t*t*(3-2*t)
 const blocks=climb.rise
 if(climb.ascending){
  const vertical=blocks*stepMs
  if(elapsed<=vertical){
   const whole=Math.min(blocks,Math.floor(elapsed/stepMs))
   const fraction=elapsed>=vertical?0:(elapsed%stepMs)/stepMs
   return [from[0],from[1],from[2]+Math.min(blocks,whole+ease(fraction))]
  }
  const side=ease((elapsed-vertical)/stepMs)
  return [from[0]+(to[0]-from[0])*side,from[1]+(to[1]-from[1])*side,to[2]]
 }
 if(elapsed<=stepMs){
  const side=ease(elapsed/stepMs)
  return [from[0]+(to[0]-from[0])*side,from[1]+(to[1]-from[1])*side,from[2]]
 }
 const vertical=elapsed-stepMs
 const whole=Math.min(blocks,Math.floor(vertical/stepMs))
 const fraction=vertical>=blocks*stepMs?0:(vertical%stepMs)/stepMs
 return [to[0],to[1],from[2]-Math.min(blocks,whole+ease(fraction))]
}
function travel(obj,from,to,across,down){
 obj.position.lerpVectors(from,to,across)
 obj.position.y=from.y+(to.y-from.y)*down
}
function show(s,smooth=false,move=null){
 const prev=smooth&&state?state:s
 state=s;actors.clear()
 deckMeshes=(s.platforms||[]).map(makeDeck)
 forkMesh=null
 if(s.looseFork&&(!s.looseFork.lost||!prev.looseFork?.lost)){
  forkMesh=group(actors)
  makeFork(forkMesh,true)
  forkMesh.rotation.y=yaw(s.looseFork.facing)
 }
 chef=makeChef();food=s.sausages.map(makeLink)
 const pickup=move&&prev.skewered==null&&s.skewered!=null
 // An accepted perpendicular input that leaves the heading unchanged
 // after a corner push is a short sweep. The body stays on its square.
 const rebound=move&&prev.facing===s.facing&&prev.pos.every((v,i)=>v===s.pos[i])&&
  Math.abs(Math.cos(yaw(move)-yaw(prev.facing)))<.01
 const reverse=smooth&&!move
 const climb=smooth?ladderMove(prev.pos,s.pos,move,prev.platforms):null
 const falling=smooth&&!climb&&(reverse?dropsBetween(s,prev):dropsBetween(prev,s))
 const sinking=falling&&s.platforms?.some((deck,i)=>deck.sunk!==prev.platforms[i].sunk)
 const slide=smooth?(climb?(climb.rise+1)*stepMs:rebound?255:pickup?340:sinking?205:stepMs):0
 const length=slide+(falling&&!climb?(sinking?215:190):0)
 anim={move,pickup,rebound,prev,reverse,falling,climb,start:performance.now(),slide,length}
 dirty=true
 return length
}
function drawPose(progress){
 const [t,down]=motionPhase(progress)
 const {prev}=anim
 let old=prev.pos,newP=state.pos
 chef.visible=!!newP
 if(old&&newP){
  if(anim.climb)chef.position.copy(vector(...ladderPoint(old,newP,anim.climb,progress)))
  else travel(chef,vector(...old),vector(...newP),t,down)
  chef.position.y-=.145*((prev.riding!=null)*(1-down)+(state.riding!=null)*down)
  // A sausage can be lost while the player remains safely on the bank.
  if(state.playerLost||prev.playerLost){
   const depth=1.65+(state.playerLost?newP:old)[2]
   chef.position.y-=depth*(state.playerLost?(prev.playerLost?1:down):1-down)
  }
  if(anim.move&&!anim.rebound&&old.every((x,i)=>x===newP[i])&&prev.facing===state.facing){
   let [dx,dy]=dirs[anim.move],reach=(anim.pickup?1:.83)*Math.sin(Math.PI*t)
   chef.position.x+=reach*dx;chef.position.z+=reach*dy
  }
  const loaded=(prev.head!=null)*(1-down)+(state.head!=null)*down
  if(!anim.falling)chef.position.y+=.075*(1-loaded)*Math.sin(Math.PI*t)
  chef.rotation.y=yaw(prev.facing)+angle(yaw(prev.facing),yaw(state.facing))*t
  if(anim.rebound)chef.rotation.y+=angle(yaw(prev.facing),yaw(anim.move))*.5*Math.sin(Math.PI*t)
 }
 if(forkMesh){
  const end=state.looseFork.pos
  let start=prev.looseFork?.pos||[old[0]+dirs[prev.facing][0],old[1]+dirs[prev.facing][1],old[2]]
  if(prev.looseFork&&prev.head!=null&&prev.head===state.head&&
     state.looseFork.pinned===state.head&&prev.looseFork.facing!==state.looseFork.facing){
   const turn=angle(yaw(prev.looseFork.facing),yaw(state.looseFork.facing))*(t-1)
   const pivot=vector(...newP)
   forkMesh.rotation.y=yaw(state.looseFork.facing)+turn
   forkMesh.position.copy(vector(...end)).sub(pivot).applyAxisAngle(new T.Vector3(0,1,0),turn).add(pivot)
  }else if(anim.climb&&end.every((v,k)=>v-start[k]===newP[k]-old[k])){
   forkMesh.position.copy(vector(...ladderPoint(start,end,anim.climb,progress)))
  }else travel(forkMesh,vector(...start),vector(...end),t,down)
  if(anim.falling&&!prev.looseFork){
   // The fork leaves Stephen's hands at the lip, then settles independently.
   const [dx,dy]=dirs[prev.facing]
   forkMesh.position.x-=.14*dx*(1-down)
   forkMesh.position.z-=.14*dy*(1-down)
   forkMesh.position.y+=(prev.riding!=null?.155:.3)*(1-down)
  }
  if(state.looseFork.lost)forkMesh.position.y-=1.6*down
  else if(prev.looseFork?.lost)forkMesh.position.y-=1.6*(1-down)
  forkMesh.visible=!state.looseFork.lost||down<1
 }
 deckMeshes.forEach((g,i)=>{
  let b=state.platforms[i],a=prev.platforms?.[i]||b
  if(anim.climb&&a.cells[0][2]!==b.cells[0][2]){
   const point=ladderPoint(a.cells[0],b.cells[0],anim.climb,progress)
   g.position.copy(vector(...point)).sub(vector(...b.cells[0]))
  }else g.position.copy(vector(...a.cells[0])).sub(vector(...b.cells[0])).multiplyScalar(1-t)
  if(a.sunk||b.sunk){
   const depth=1.35+Math.max(...b.cells.concat(b.blocks||[]).map(p=>p[2]))
   const fall=a.sunk?(b.sunk?1:1-down):down
   g.position.y-=depth*fall
  }
  g.visible=!b.sunk||(!a.sunk&&down<1)
 })
 food.forEach((g,i)=>{
  let b=state.sausages[i],a=prev.sausages[i]||b
  const center=q=>[q.pos[0]+(q.axis==='X'?.5:0),q.pos[1]+(q.axis==='Y'?.5:0),q.pos[2]]
  const start=center(a),end=center(b)
  const pickupProgress=Math.max(0,Math.min(1,(t-pickupContact)/(1-pickupContact)))
  const pickupPhase=pickupProgress*pickupProgress*(3-2*pickupProgress)
  const phase=anim.rebound?Math.min(1,2*t):anim.pickup&&i===state.skewered?pickupPhase:t
  const delta=old&&newP?newP.map((v,k)=>v-old[k]):[]
  const carried=anim.climb&&a.axis===b.axis&&delta.length===3&&
   b.pos.every((v,k)=>v-a.pos[k]===delta[k])
  if(carried)g.position.copy(vector(...ladderPoint(start,end,anim.climb,progress)))
  else travel(g,vector(...start),vector(...end),phase,down)
  if(a.axis!==b.axis&&prev.head===i&&state.head===i){
   let turn=angle(yaw(prev.facing),yaw(state.facing))*(t-1)
   g.rotation.y=(b.axis==='Y'?-Math.PI/2:0)+turn
   let pivot=vector(...newP)
   // Rotate the final offset around the head once. The interpolated
   // center would cut across the player and jump at the start of a turn.
   g.position.copy(vector(...center(b))).sub(pivot).applyAxisAngle(new T.Vector3(0,1,0),turn).add(pivot)
  }
  const lift=(s,i)=>s.head===i?.025:0
  g.position.y+=lift(prev,i)*(1-down)+lift(state,i)*down
  g.position.y+=.44-1.6*(b.lost?(a.lost?1:down):a.lost?1-down:0)
  let sign=b.axis==='X'?Math.sign(b.pos[1]-a.pos[1]):-Math.sign(b.pos[0]-a.pos[0])
  if(a.pos[2]&&prev.sausages.some(q=>q.pos[2]===a.pos[2]-1&&q.axis===a.axis&&q.pos[0]===a.pos[0]&&q.pos[1]===a.pos[1]))sign*=-1
  g.children[0].rotation.x=b.down*Math.PI-(a.down===b.down?0:sign*Math.PI*(1-phase))
  g.visible=!b.lost||(!a.lost&&down<1)
 })
}
let dirty=true
function tick(now){
 requestAnimationFrame(tick)
 if(anim){
  let t=anim.length?T.MathUtils.clamp((now-anim.start)/anim.length,0,1):1
  drawPose(t);dirty=true
  if(t>=1)anim=null
 }
 if(dirty){renderer.render(scene,camera);dirty=false}
}
requestAnimationFrame(tick)
let drag,paint,hover,pickObjects=false
const ray=new T.Raycaster(),cursor=box(scene,0xffd352,0,0,0,.96,.065,.96,.026,false)
cursor.visible=false
function point(e){
 let r=el.getBoundingClientRect()
 ray.setFromCamera({x:2*(e.clientX-r.left)/r.width-1,y:1-2*(e.clientY-r.top)/r.height},camera)
 if(pickObjects){
  const hit=ray.intersectObjects([board,actors],true)[0]
  if(hit){
   for(let object=hit.object;object;object=object.parent){
    if(object.userData.editorCell)return [...object.userData.editorCell,planeZ]
   }
   return [Math.round(hit.point.x),Math.round(hit.point.z),planeZ]
  }
 }
 const p=ray.ray.intersectPlane(new T.Plane(new T.Vector3(0,1,0),-planeZ),new T.Vector3())
 return p?[Math.round(p.x),Math.round(p.z),planeZ]:null
}
el.oncontextmenu=e=>e.preventDefault()
el.onpointerdown=e=>{drag={x:e.clientX,y:e.clientY,pan:e.shiftKey||e.button!==0,moved:false};el.setPointerCapture(e.pointerId)}
el.onpointermove=e=>{
 if(drag){
  let dx=e.clientX-drag.x,dy=e.clientY-drag.y
  if(!drag.moved&&Math.hypot(dx,dy)<4)return
  drag.moved=true;drag.x=e.clientX;drag.y=e.clientY
  if(drag.pan){
   let scale=camera.top*2/el.clientHeight
   target.x-=scale*(Math.cos(az)*dx+Math.sin(az)*dy/Math.sin(alt))
   target.z-=scale*(-Math.sin(az)*dx+Math.cos(az)*dy/Math.sin(alt))
  }else{az-=dx*.009;alt=T.MathUtils.clamp(alt+dy*.007,.19,1.55)}
  cursor.visible=false;update()
 }else if(editing){
  let p=point(e);if(!p)return
  cursor.position.copy(vector(...p));cursor.position.y+=.09;cursor.visible=true;dirty=true;hover(p)
 }
}
el.onpointerleave=()=>{cursor.visible=false;dirty=true}
el.onpointerup=e=>{if(editing&&drag&&!drag.moved&&!drag.pan)paint(point(e));drag=null}
el.onpointercancel=()=>drag=null
function magnify(f){zoom=T.MathUtils.clamp(zoom*f,.22,5);update()}
el.onwheel=e=>{e.preventDefault();magnify(Math.exp(-e.deltaY*.0012))}
export {layout,show,home,magnify}
export function controls(opts){
 paint=opts.paint;hover=opts.hover;showGrid=opts.grid;showCoords=opts.coords;planeZ=opts.z;pickObjects=opts.pickObjects
 cursor.visible=false;if(level)overlay()
}
