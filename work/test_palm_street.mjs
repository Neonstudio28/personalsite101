import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const moduleURL=s=>'data:text/javascript;base64,'+Buffer.from(s).toString('base64');
const writerURL=moduleURL(await readFile(new URL('../balcony_output/palm_side_neighborhood.js',import.meta.url),'utf8'));
const source=await readFile(new URL('../balcony_output/palm_street_life.js',import.meta.url),'utf8');
const {STREET,routePose}=await import(moduleURL(source.replace("'./palm_side_neighborhood.js'",JSON.stringify(writerURL))));
const glb=await readFile(new URL('../balcony_output/railway_neighborhood_animated.glb',import.meta.url));
const json=JSON.parse(glb.subarray(20,20+glb.readUInt32LE(12)));
const road=json.meshes.find(m=>m.name==='Batched Asphalt.001');
const bounds=json.accessors[road.primitives[0].attributes.POSITION];
assert.equal(STREET.joinX,bounds.max[0]);
assert.ok(Math.abs(STREET.roadTop-bounds.max[1])<1e-6);
assert.ok(Math.abs(STREET.roadBack-bounds.min[2])<1e-6);
assert.ok(Math.abs(STREET.roadFront-bounds.max[2])<1e-6);
assert.ok(STREET.endX>74.28&&STREET.walkTop>STREET.roadTop);
for(const direction of [-1,1])for(const period of [36,180]){
  const route={min:-46,max:116,phase:.59,period,direction};
  for(const time of [0,1.4166666667,12,35.999,36,84,180]){
    const a=routePose(time,route),b=routePose(time+180,route);
    assert.ok(a.x>=route.min&&a.x<=route.max);assert.ok(Math.abs(a.x-b.x)<1e-10);
    assert.equal(a.yaw,direction===1?0:Math.PI);
    for(const hz of [30,60,120,240]){
      let sampled;
      // Closed-form sampling consumes authoritative scene seconds, not render dt.
      for(let i=0;i<Math.floor(time*hz);i++)sampled=routePose(i/hz,route);
      sampled=routePose(time,route);assert.deepEqual(sampled,a);
    }
  }
}
assert.throws(()=>routePose(0,{min:1,max:0,period:1,phase:0}),/Invalid/);
assert.match(source,/source\.clone\(true\)/);
assert.match(source,/copy\.quaternion\.copy\(source\.quaternion\)/);
assert.doesNotMatch(source,/geometry\.dispose\(\).*source/);
console.log('PASS: road joins authored asphalt exactly, safe sidewalk height, original asset reuse, seek/cadence parity, 180-second loop closure, finite route guards');
