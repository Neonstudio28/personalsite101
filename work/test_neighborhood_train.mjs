import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const asModule=code=>'data:text/javascript;base64,'+Buffer.from(code).toString('base64');
const architecture=await readFile(new URL('../balcony_output/palm_side_neighborhood.js',import.meta.url),'utf8');
const architectureURL=asModule(architecture);
const {createNeighborhoodPlan}=await import(architectureURL);
const passengerCode=await readFile(new URL('../balcony_output/train_passengers.js',import.meta.url),'utf8');
const passengerURL=asModule(passengerCode);
const {planPassengers,cabinLightLayout}=await import(passengerURL);
const trainCode=(await readFile(new URL('../balcony_output/train_interiors.js',import.meta.url),'utf8'))
  .replace("'./palm_side_neighborhood.js'",JSON.stringify(architectureURL))
  .replace("'./train_passengers.js'",JSON.stringify(passengerURL));
const {connectedBounds,createApertureLookup,createTrainLightPool}=await import(asModule(trainCode));

const plan=createNeighborhoodPlan();
assert.deepEqual(plan,createNeighborhoodPlan());
assert.equal(plan.buildings.length,7);assert.equal(plan.placements.length,60);
assert.equal(new Set(plan.placements.map(p=>p.owner)).size,60);
assert.equal(plan.buildings[0].x-plan.buildings[0].width/2,31.2);
for(let i=0;i<7;i++){
  const b=plan.buildings[i];
  assert.equal(b.height,b.floors*b.floorHeight);
  assert.equal(plan.placements.filter(p=>p.building===i&&p.kind==='balcony').length,b.floors-1);
  assert.ok(b.depth>0&&b.width>0&&b.y<0);
  if(i){const a=plan.buildings[i-1];assert.ok(Math.abs((b.x-b.width/2)-(a.x+a.width/2)-.28)<1e-9);}
  if(i>0&&i<6)assert.deepEqual(b.exposedSides,['front','back']);
}
const attribute=(array,size)=>({array,count:array.length/size,getX:i=>array[i*size],getY:i=>array[i*size+1],getZ:i=>array[i*size+2]});
const positions=new Float32Array([0,0,0,1,0,0,0,1,0, 1,0,0,1,1,0,0,1,0, 10,2,0,11,2,0,10,3,0]);
const original=positions.slice();
const geometry={attributes:{position:attribute(positions,3)}};
const components=connectedBounds(geometry);
assert.deepEqual(components,[{min:[0,0,0],max:[1,1,0]},{min:[10,2,0],max:[11,3,0]}]);
assert.deepEqual(positions,original,'Inspection must not mutate authored geometry');
geometry.index=attribute(new Uint16Array([0,1,2,3,4,5,6,7,8]),1);
assert.deepEqual(connectedBounds(geometry),components);

const openings=[{min:[2,2.1,1.4],max:[4,3.1,1.43]},{min:[7,2.1,-1.43],max:[8,3.1,-1.4]}];
const lookup=createApertureLookup(openings,0,10,128);
function isOpen(x,y,positive){
  const i=((positive?128:0)+Math.min(127,Math.floor(x/10*128)))*4;
  const [a,b,c,d]=lookup.slice(i,i+4);return b>a&&x>a&&x<b&&y>c&&y<d;
}
assert.ok(isOpen(3,2.5,true));assert.ok(isOpen(7.5,2.5,false));
for(const [x,y,side] of [[2.01,2.5,true],[3,3.09,true],[3,2.5,false],[7.5,2.5,true],[0,0,true],[9,2.5,true]])assert.equal(isOpen(x,y,side),false);
assert.throws(()=>createApertureLookup([],1,0),/Invalid/);

const shell={min:[-9.85,.975,-1.41],max:[9.85,3.529,1.41]};
const benchWindows=[-7,-2,2,7].map(x=>({min:[x-1,2.1,1.4],max:[x+1,3.1,1.43]}));
const people=planPassengers([shell],benchWindows,'Green');
assert.equal(people.length,6);assert.equal(people.filter(p=>p.pose==='seated').length,4);
assert.equal(new Set(people.map(p=>p.id)).size,6);
assert.deepEqual(people,planPassengers([shell],benchWindows,'Green'));
for(const p of people){assert.equal(p.position[1],1.24);assert.ok(Math.abs(p.position[2])<=1);assert.ok(Math.abs(p.position[0])<9.5);}
const layout=cabinLightLayout(0,19.44);
assert.equal(layout.length,5);assert.equal(layout[2].x,0);
assert.ok(layout[0].x< -8&&layout[4].x>8);
assert.ok(layout.every(l=>l.intensity===10&&l.distance===9));
// Quantify direct irradiance along the cabin floor for three contiguous cars.
// This checks spacing, not shadowed surfaces or the complete GPU BRDF.
const row=[-20.15,0,20.15].flatMap(x=>cabinLightLayout(x,19.44));
const irradiance=Array.from({length:101},(_,i)=>{
  const x=-9.7+i*.194,dy=3.12-1.24;
  return row.reduce((sum,l)=>{const d=Math.hypot(l.x-x,dy),cut=Math.max(0,1-(d/l.distance)**4)**2;
    return sum+l.intensity/(d*d)*cut*(dy/d);},0);
});
assert.ok(Math.min(...irradiance)>.5,'No unlit cabin-floor sections');
assert.ok(Math.max(...irradiance)/Math.min(...irradiance)<4,'Bound overlapping-light variation');

// Lightweight API doubles test pool policy, not Three.js's own frustum math.
// The test frustum is the half-space x>=0; exact support touches at x=-radius.
class Vector3{constructor(x=0,y=0,z=0){Object.assign(this,{x,y,z});}copy(v){Object.assign(this,v);return this;}setFromMatrixPosition(m){return this.copy(m.position);}}
class Color{constructor(value){this.value=value;}copy(c){this.value=c.value;return this;}}
class Matrix4{multiplyMatrices(){return this;}}
class Frustum{setFromProjectionMatrix(){}intersectsSphere(s){return s.center.x+s.radius>=0;}}
class Sphere{constructor(){this.center=new Vector3();this.radius=0;}}
class PointLight{
  constructor(color,intensity,distance,decay){Object.assign(this,{color:new Color(color),intensity,distance,decay,position:new Vector3(),layers:{mask:1},castShadow:false});}
  getWorldPosition(v){return v.copy(this.position);}
  updateWorldMatrix(){this.matrixWorld={position:this.position};}
}
const THREE={Vector3,Color,Matrix4,Frustum,Sphere,PointLight};
const nodes=[];const scene={traverse(fn){nodes.forEach(fn);},add(o){nodes.push(o);},remove(o){nodes.splice(nodes.indexOf(o),1);}};
const camera={updateMatrixWorld(){},projectionMatrix:{},matrixWorldInverse:{}};
const lights=Array.from({length:3},(_,i)=>{const l=new PointLight(0xffdfb4,44,15,2);l.position.x=i===0?-16:10+i*20;return l;});
const pool=createTrainLightPool(THREE,scene,lights,{capacity:2});
pool.update(camera);assert.equal(pool.status().mode,'frustum-pool');assert.equal(pool.status().contributingSources,2);
assert.equal(nodes.length,2);assert.equal(nodes[0].position.x,30);assert.equal(nodes[1].position.x,50);
assert.equal(nodes[0].intensity,44);assert.equal(lights.length,3);assert.ok(lights.every(l=>l.layers.mask===0));
// The boundary counts as intersecting; no offscreen source with visible reach is discarded.
lights[0].position.x=-15;pool.update(camera);
assert.equal(pool.status().mode,'all-sources');assert.ok(lights.every(l=>l.layers.mask===1));assert.ok(nodes.every(l=>l.layers.mask===0));
lights[0].position.x=-16;lights[2].intensity=0;pool.update(camera);
assert.equal(pool.status().contributingSources,1);assert.equal(nodes[1].intensity,0);
lights[0].distance=0;pool.update(camera);assert.equal(pool.status().contributingSources,2,'Infinite sources must never be spatially culled');
lights[1].castShadow=true;pool.update(camera);assert.equal(pool.status().mode,'all-sources');
lights[1].castShadow=false;
let compiles=0,draws=0;await pool.prewarm({async compileAsync(){compiles++;},render(){draws++;}},camera);assert.equal(compiles,2);assert.equal(draws,2);
pool.dispose();assert.equal(nodes.length,0);assert.ok(lights.every(l=>l.layers.mask===1));
const disabled=createTrainLightPool(THREE,scene,lights,{enabled:false,capacity:2});disabled.update(camera);assert.equal(disabled.status().mode,'all-sources');disabled.dispose();
const mesh={isMesh:true,frustumCulled:true};nodes.push(mesh);
const failing=createTrainLightPool(THREE,scene,lights,{capacity:2});
await assert.rejects(failing.prewarm({async compileAsync(){assert.equal(mesh.frustumCulled,false);throw new Error('compile failed');},render(){}},camera),/compile failed/);
assert.equal(mesh.frustumCulled,true,'Warmup restores culling even on failure');
failing.dispose();scene.remove(mesh);
const many=Array.from({length:50},(_,i)=>{const l=new PointLight(0xffffff,10,9,2);l.position.x=i<20?30:-30;return l;});
const tiered=createTrainLightPool(THREE,scene,many,{capacity:48});tiered.update(camera);assert.equal(tiered.status().shaderSlots,48);
many.slice(0,40).forEach(l=>l.position.x=30);tiered.update(camera);assert.equal(tiered.status().shaderSlots,48);
many.slice(0,45).forEach(l=>l.position.x=30);tiered.update(camera);assert.equal(tiered.status().shaderSlots,48);
let tierCompiles=0;await tiered.prewarm({async compileAsync(){tierCompiles++;},render(){}},camera);assert.equal(tierCompiles,2);
many.forEach((l,i)=>l.position.x=i<10?30:-30);tiered.update(camera);assert.equal(tiered.status().shaderSlots,48);
let parentUpdates=0;const parent={updateWorldMatrix(){parentUpdates++;}};
many.forEach(l=>l.parent=parent);tiered.update(camera);assert.equal(parentUpdates,1,'Shared ancestor refreshed once per frame');
tiered.update(camera);assert.equal(parentUpdates,2,'Moving ancestors refreshed on every frame');
many.forEach(l=>l.position.x=30);tiered.update(camera);assert.equal(tiered.status().mode,'all-sources');assert.equal(tiered.status().shaderSlots,50);tiered.dispose();
console.log('PASS: seven non-overlapping buildings, 60 owned modules, read-only topology, exact apertures, six supported commuters and five constant lights per carriage, conservative pool/fallback/prewarm/disposal');
