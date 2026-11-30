import assert from 'node:assert/strict';
import {readFile} from 'node:fs/promises';
import vm from 'node:vm';
const html=await readFile(new URL('../index.html',import.meta.url),'utf8');
const start=html.indexOf('// Film grain intensity adjuster'),end=html.indexOf('function cameraPreset',start);
assert.ok(start>0&&end>start);
function run(query){
  const elements={
    'grain-slider':{value:'15',setAttribute(k,v){this[k]=v;},addEventListener(type,fn){this[type]=fn;}},
    'grain-value':{textContent:''},'film-grain':{style:{}}
  };
  vm.runInNewContext(html.slice(start,end),{params:new URLSearchParams(query),document:{getElementById:id=>elements[id]}});
  return elements;
}
const normal=run('');assert.equal(normal['grain-slider'].value,'15');assert.equal(normal['film-grain'].style.opacity,'0.15');assert.equal(normal['grain-value'].textContent,'15%');
for(const query of ['grain=0','grain=-5']){
  const e=run(query);assert.equal(e['film-grain'].style.opacity,'0');assert.equal(e['film-grain'].style.animationPlayState,'paused');assert.equal(e['grain-value'].textContent,'Off');
}
assert.equal(run('grain=bogus')['grain-slider'].value,'15');
assert.equal(run('grain=100')['grain-slider'].value,'40');
normal['grain-slider'].value='27';normal['grain-slider'].input();assert.equal(normal['film-grain'].style.opacity,'0.27');assert.equal(normal['grain-slider']['aria-valuetext'],'27 percent');
normal['grain-slider'].value='0';normal['grain-slider'].input();assert.equal(normal['grain-value'].textContent,'Off');
assert.match(html,/@media \(prefers-reduced-motion: reduce\)[\s\S]*?#film-grain \{ animation: none/);
console.log('PASS: grain defaults to 15%, URL/input clamp, zero disables animation, invalid URL fallback, visible and accessible readout, reduced-motion CSS');
