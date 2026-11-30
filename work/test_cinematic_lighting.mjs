import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
const code = await readFile(new URL('../balcony_output/cinematic_lighting.js', import.meta.url), 'utf8');
const {gradeBalconyLighting} = await import('data:text/javascript;base64,' + Buffer.from(code).toString('base64'));
class Color {
  constructor(value) { this.r=1; this.b=0.5; this.value=value; }
  set(value) { this.value=value; return this; }
  lerp() { return this; }
}
class HemisphereLight {
  constructor(sky,ground,intensity) { Object.assign(this,{sky,ground,intensity,position:{set(){}}}); }
}
const THREE={Color,HemisphereLight,ShaderChunk:{shadowmap_pars_fragment:'#elif defined( SHADOWMAP_TYPE_PCF_SOFT )\nOLD_EXPENSIVE_FILTER\n#elif defined( SHADOWMAP_TYPE_VSM )\nshadow = texture2DCompare( shadowMap, shadowCoord.xy, shadowCoord.z );'}};
let inheritedHook=0;
const texture={unchanged:true};
const mat={name:'interior amber',isMeshStandardMaterial:true,emissive:new Color(),emissiveIntensity:4,
  map:texture,userData:{},onBeforeCompile(){inheritedHook++;},customProgramCacheKey(){return 'wind-key';}};
const geo={untouched:true};
const mesh={material:mat,geometry:geo,position:{x:1,y:2,z:3}};
const root={traverse(fn){fn(mesh);}};
const lamps=Array.from({length:7},()=>({isPointLight:true,color:new Color(),intensity:26,userData:{},position:{x:1},distance:16}));
const street={isPointLight:true,color:new Color(),intensity:40,layers:{mask:2},position:{x:2},distance:22};
const objects=[mesh,...lamps,street];
const scene={traverse(fn){objects.forEach(fn);},add(o){objects.push(o);}};
const renderer={}; const sun=()=>({color:new Color(),intensity:3});
const grade=gradeBalconyLighting(THREE,scene,renderer,sun(),sun(),lamps,root,root);
assert.equal(renderer.toneMappingExposure,0.90);
assert.equal(grade.ambientContact,'indirect-only floor/table/wall approximation');
assert.equal(objects.filter(o=>o.geometry).length,1);
assert.equal(mesh.geometry,geo); assert.equal(mat.map,texture);
assert.deepEqual(mesh.position,{x:1,y:2,z:3});
assert.equal(street.distance,22); assert.equal(street.intensity,12.8);
assert.equal(lamps[0].userData.base,3.8); assert.equal(lamps[0].distance,16);
assert.equal(mat.emissiveIntensity,0.48);
const shader={vertexShader:'#include <project_vertex>',fragmentShader:'#include <shadowmap_pars_fragment>\n#include <aomap_fragment>'};
mat.onBeforeCompile(shader,{});
assert.equal(inheritedHook,1);
assert.match(mat.customProgramCacheKey(),/wind-key/);
assert.match(shader.fragmentShader,/reflectedLight.indirectDiffuse \*= contactVisibility/);
assert.doesNotMatch(shader.fragmentShader,/reflectedLight.direct\w+ \*=/);
assert.equal((shader.fragmentShader.match(/texture2DCompare\(/g)||[]).length,8); // Four in each mutually exclusive branch.
assert.doesNotMatch(shader.fragmentShader,/OLD_EXPENSIVE_FILTER/);
assert.match(shader.vertexShader,/USE_INSTANCING/);
console.log('PASS: geometry/textures/transforms preserved; bounded emission; all point lights retained; four-tap shadows; indirect-only contact; shader hooks preserved');
