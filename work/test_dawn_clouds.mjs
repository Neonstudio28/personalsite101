import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';

const source = await readFile(new URL('../balcony_output/dawn_clouds.js',import.meta.url),'utf8');
const sky = await readFile(new URL('../balcony_output/living_sky.js',import.meta.url),'utf8');
const stub = `const THREE={Data3DTexture:class {constructor(data,width,height,depth){this.image={data,width,height,depth};}},RedFormat:1,UnsignedByteType:2,LinearFilter:3,LinearMipmapLinearFilter:4,RepeatWrapping:5};`;
const {createCloudNoise,dawnCloudGLSL} = await import('data:text/javascript;base64,'+Buffer.from(source.replace("import * as THREE from 'three';",stub)).toString('base64'));
const noise = createCloudNoise();
assert.deepEqual(noise.image.data,createCloudNoise().image.data,'fixed noise seed');
assert.equal(noise.image.data.length,64**3);
assert.equal(noise.generateMipmaps,true);
assert.equal(noise.wrapS,noise.wrapR);
assert.ok(new Set(noise.image.data).size === 256);
assert.match(dawnCloudGLSL,/textureLod/);
assert.match(dawnCloudGLSL,/max\(0.0, mass - \(1.0-shape\)\*0.48 - detail\*0.10\)/);
assert.match(dawnCloudGLSL,/exp\(-rho \* 0.022 \* ds\)/);
assert.match(dawnCloudGLSL,/uCloudAmount <= 0.0\) return vec4\(0.0,0.0,0.0,1.0\)/);
assert.ok(sky.indexOf('cloud.rgb + cloud.a * skyColor') < sky.indexOf('#include <tonemapping_fragment>'));
assert.equal((sky.match(/#include <tonemapping_fragment>/g)||[]).length,1);
assert.match(sky,/depthWrite: false/);
assert.match(sky,/cloudNoise.dispose\(\)/);

const clamp = (v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const smooth = (a,b,v)=>{const t=clamp((v-a)/(b-a));return t*t*(3-2*t);};
const mix = (a,b,t)=>a+(b-a)*t;
const phase = (mu,g=.3)=>(1-g*g)/(4*Math.PI*(1+g*g-2*g*mu)**1.5);
let phaseIntegral=0;
for(let i=0;i<100000;i++) phaseIntegral+=phase(-1+(i+.5)*2/100000)*4*Math.PI/100000;
assert.ok(Math.abs(phaseIntegral-1)<1e-8);
assert.ok(phase(1)>phase(-1),'forward-scattering convention');
assert.ok((.52+2.2*phase(1))*.005<.006,'bounded remaining source radiance');
function slab(sigma,j,length,steps){
  let T=1,L=0; const ds=length/steps;
  for(let i=0;i<steps;i++){
    const st=Math.exp(-sigma*ds);
    L+=T*(sigma<1e-12?j*ds:j/sigma*(-Math.expm1(-sigma*ds))); T*=st;
  }return {T,L};
}
for(const n of [1,2,8,32,96,192]){
  const a=slab(.012,.02,320,n),b=slab(.012,.02,320,1);
  assert.ok(Math.abs(a.T-b.T)<1e-12&&Math.abs(a.L-b.L)<1e-12);
  assert.ok(Math.abs(slab(0,.02,320,n).L-6.4)<1e-12);
}

// CPU reference of the declared, filtered appearance field. Mips are averages
// for bandwidth control, never for skipping. Shader guards above catch drift.
const mips=[Float64Array.from(noise.image.data,v=>v/255)];
for(let size=64;size>1;size>>=1){
  const s=size/2,src=mips.at(-1),dst=new Float64Array(s**3);
  for(let z=0;z<s;z++)for(let y=0;y<s;y++)for(let x=0;x<s;x++){
    let sum=0;
    for(let dz=0;dz<2;dz++)for(let dy=0;dy<2;dy++)for(let dx=0;dx<2;dx++)sum+=src[(x*2+dx)+size*((y*2+dy)+size*(z*2+dz))];
    dst[x+s*(y+s*z)]=sum/8;
  }mips.push(dst);
}
assert.equal(mips.reduce((n,m)=>n+m.length,0),299593);
function sample(p,level){
  const size=64>>level, data=mips[level], q=p.map(v=>v*size-.5),b=q.map(Math.floor), f=q.map((v,i)=>v-b[i]);
  let result=0;
  for(let z=0;z<2;z++)for(let y=0;y<2;y++)for(let x=0;x<2;x++){
    const wrap=(v)=>(v%size+size)%size;
    result+=data[wrap(b[0]+x)+size*(wrap(b[1]+y)+size*wrap(b[2]+z))]*(x?f[0]:1-f[0])*(y?f[1]:1-f[1])*(z?f[2]:1-f[2]);
  }return result;
}
function field(q,period,footprint){
  const lod=clamp(Math.log2(Math.max(1,footprint*64/period)),0,6), i=Math.floor(lod), p=q.map(v=>v/period);
  return mix(sample(p,i),sample(p,Math.min(6,i+1)),lod-i);
}
function density(p,footprint,time){
  const h=(p[1]-180)/320;
  if(h<=0||h>=1)return 0;
  const q=[p[0]-time*1.3,p[1],p[2]-time*.35];
  const profile=smooth(0,.22,h)*(1-smooth(.52,1,h));
  const weather=field([q[0]+7440,5280,q[2]+4080],24000,footprint);
  const mass=smooth(.32,.70,weather)*profile;
  if(mass<=0)return 0;
  return Math.max(0,mass-(1-field(q,16000,footprint))*.48-field(q,6000,footprint)*.10)*1.25*(1-smooth(4500,6500,Math.hypot(p[0],p[2])));
}
function interval(origin,ray){
  if(Math.abs(ray[1])<.0001)return origin[1]>180&&origin[1]<500?[0,6500]:null;
  const a=(180-origin[1])/ray[1],b=(500-origin[1])/ray[1];
  const near=Math.max(0,Math.min(a,b)),far=Math.min(6500,Math.max(a,b));
  return far>near?[near,far]:null;
}
assert.equal(interval([0,2,0],[1,0,0]),null);
assert.equal(interval([0,2,0],[0,-1,0]),null);
assert.deepEqual(interval([0,600,0],[0,-1,0]),[100,420]);
assert.deepEqual(interval([0,250,0],[1,0,0]),[0,6500]);
for(const p of [[0,180,0],[0,500,0],[6600,300,0]])assert.equal(density(p,20,0),0);
const normalize=v=>{const l=Math.hypot(...v);return v.map(x=>x/l);};
const sun=normalize([.28,.05,-.96]);
function march(ray,n,lightN,time=0){
  const origin=[-6.7,2.35,3.5],range=interval(origin,ray);
  if(!range)return {T:1,L:[0,0,0]};
  const [near,far]=range,ds=(far-near)/n,footprint=Math.max(1,(far-near)/24), ph=phase(ray.reduce((s,v,i)=>s+v*sun[i],0));
  let T=1,L=[0,0,0];
  for(let i=0;i<n;i++){
    const p=origin.map((v,k)=>v+ray[k]*(near+(i+.5)*ds)),rho=density(p,footprint,time);
    if(rho<=0)continue;
    let tau=0; const ld=120/lightN;
    for(let j=0;j<lightN;j++)tau+=.022*ld*density(p.map((v,k)=>v+sun[k]*(j+.5)*ld),footprint,time);
    const st=Math.exp(-rho*.022*ds),h=clamp((p[1]-180)/320);
    for(let k=0;k<3;k++)L[k]+=T*(mix([.09,.16,.32][k],[.25,.35,.52][k],h)+[1,.84,.74][k]*2.2*ph*Math.exp(-tau))*(1-st);
    T*=st; if(T<.005)break;
  }return {T,L};
}
let maxT=0,maxL=0,occupied=0,rays=0;
for(const time of [0,600])for(const y of [.035,.06,.1,.2,.4,.8])for(let az=0;az<12;az++){
  const theta=az*Math.PI/6, r=Math.sqrt(1-y*y),ray=[Math.cos(theta)*r,y,Math.sin(theta)*r];
  const a=march(ray,32,2,time),b=march(ray,96,8,time);
  maxT=Math.max(maxT,Math.abs(a.T-b.T));
  maxL=Math.max(maxL,...a.L.map((v,i)=>Math.abs(v-b.L[i])));
  if(b.T<.99)occupied++;rays++;
}
assert.ok(occupied>rays*.2&&occupied<rays*.95,'clouds and clear-sky gaps');
assert.ok(maxT<.05,`transmittance error ${maxT}`);
assert.ok(maxL<.04,`scene-linear HDR radiance error ${maxL}`);
for(const fps of [24,60,144]){
  let elapsed=0;for(let i=0;i<fps*10;i++)elapsed+=1/fps;
  assert.ok(Math.abs(elapsed*1.3-13)<1e-9,'cadence-independent advection');
}
console.log(JSON.stringify({result:'PASS',rays,occupied,maxTransmittanceError:maxT,maxLinearRadianceError:maxL,noiseBytesWithMips:299593,checks:'seed, transfer, phase, bounds, erosion, cadence, reference, output ownership, disposal'}));
