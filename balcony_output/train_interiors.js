import {createDetailWriter} from './palm_side_neighborhood.js';
import {planPassengers,compilePassengers,cabinLightLayout} from './train_passengers.js';

// Read-only topology inspection used to fit interior modules to the authored
// train. Welding is for diagnostics only; no source geometry is modified.
export function connectedBounds(geometry) {
  const pos=geometry.attributes.position,idx=geometry.index;
  const parent=Array.from({length:pos.count},(_,i)=>i),keys=new Map();
  function root(i){while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;}
  function union(a,b){a=root(a);b=root(b);if(a!==b)parent[b]=a;}
  for(let i=0;i<pos.count;i++){
    const key=[pos.getX(i),pos.getY(i),pos.getZ(i)].map(v=>Math.round(v*10000)).join(',');
    if(keys.has(key))union(i,keys.get(key));else keys.set(key,i);
  }
  const count=idx?idx.count:pos.count;
  for(let i=0;i<count;i+=3){const a=idx?idx.getX(i):i,b=idx?idx.getX(i+1):i+1,c=idx?idx.getX(i+2):i+2;union(a,b);union(a,c);}
  const groups=new Map();
  for(let i=0;i<pos.count;i++){
    const r=root(i);if(!groups.has(r))groups.set(r,{min:[Infinity,Infinity,Infinity],max:[-Infinity,-Infinity,-Infinity]});
    const b=groups.get(r),v=[pos.getX(i),pos.getY(i),pos.getZ(i)];
    for(let k=0;k<3;k++){b.min[k]=Math.min(b.min[k],v[k]);b.max[k]=Math.max(b.max[k],v[k]);}
  }
  return [...groups.values()].sort((a,b)=>a.min[0]-b.min[0]);
}
export function inspectTrainShell(train){
  return train.children.filter(o=>o.isMesh&&/Chalk|Glass|Silver|Frosted/.test(o.name)).map(o=>({name:o.name,
    components:connectedBounds(o.geometry).map(b=>({min:b.min.map(v=>+v.toFixed(3)),max:b.max.map(v=>+v.toFixed(3))}))}));
}

export function createApertureLookup(windows,x0,x1,width=4096){
  if(!(x1>x0)||!Number.isInteger(width)||width<1)throw new Error('Invalid aperture grid');
  const data=new Float32Array(width*2*4);
  for(const b of windows){
    const row=b.min[2]>0?1:0,a=b.min[0]+.026,c=b.max[0]-.026;
    if(c<=a||b.max[1]-b.min[1]<=.052)continue;
    for(let i=Math.max(0,Math.floor((a-x0)/(x1-x0)*width));i<=Math.min(width-1,Math.ceil((c-x0)/(x1-x0)*width));i++){
      data.set([a,c,b.min[1]+.026,b.max[1]-.026],(row*width+i)*4);
    }
  }
  return data;
}

// Cull only finite, non-shadowing direct-light support. A sphere completely
// outside the camera frustum cannot reach any visible receiver. Stable
// shader slots avoid recompilation as trains pass; overflow restores all source
// lights, never the nearest N. Source objects remain inside their carriages.
export function createTrainLightPool(THREE,scene,lights,{enabled=true,capacity=24}={}){
  const projection=new THREE.Matrix4(),frustum=new THREE.Frustum();
  const sphere=new THREE.Sphere(),positions=lights.map(()=>new THREE.Vector3());
  const sourceMasks=lights.map(l=>l.layers.mask),candidates=[];
  const slots=Array.from({length:Math.min(capacity,lights.length)},(_,i)=>{
    const p=new THREE.PointLight(0xffffff,0,15,2);p.name=`Train lighting render slot ${i+1}`;
    p.castShadow=false;scene.add(p);return p;
  });
  let usePool=false,activeSlots=slots.length;
  // Keep the shader's light count stable while trains cross the frustum.
  // Empty slots cost only the existing zero-intensity guard, not a shader swap.
  // Refresh shared train/scene ancestors once, not once per cabin lamp.
  // Rebuild the visited set each frame so moving or reparented lights stay valid.
  const refreshed=new Set();
  function refreshWorld(object){
    if(!object||refreshed.has(object))return;
    refreshWorld(object.parent);
    object.updateWorldMatrix(false,false);
    refreshed.add(object);
  }
  function selectMode(pool,count=slots.length){
    usePool=pool;activeSlots=count;
    lights.forEach((l,i)=>{l.layers.mask=pool?0:sourceMasks[i];});
    slots.forEach((l,i)=>{l.layers.mask=pool&&i<count?1:0;});
  }
  return {
    update(camera){
      camera.updateMatrixWorld();
      projection.multiplyMatrices(camera.projectionMatrix,camera.matrixWorldInverse);
      frustum.setFromProjectionMatrix(projection);candidates.length=0;
      refreshed.clear();
      lights.forEach((l,i)=>{
        refreshWorld(l);positions[i].setFromMatrixPosition(l.matrixWorld);
        sphere.center.copy(positions[i]);sphere.radius=l.distance;
        if(l.intensity!==0&&(l.distance===0||l.castShadow||frustum.intersectsSphere(sphere)))candidates.push(i);
      });
      // Shadow casters cannot use this direct-only culling proof.
      selectMode(enabled&&candidates.length<=slots.length&&!lights.some(l=>l.castShadow));
      if(usePool)slots.forEach((slot,j)=>{
        const i=candidates[j];
        if(i===undefined){slot.intensity=0;return;}
        const source=lights[i];slot.position.copy(positions[i]);slot.color.copy(source.color);
        slot.intensity=source.intensity;slot.distance=source.distance;slot.decay=source.decay;
      });
    },
    // Prewarm the full-light fallback as well as the pool before first playback.
    async prewarm(renderer,camera){
      // Compilation alone does not exercise first-draw driver work. Draw both
      // modes behind the loading cover, including off-camera mesh variants.
      const culling=[];
      scene.traverse(o=>{if(o.isMesh){culling.push([o,o.frustumCulled]);o.frustumCulled=false;}});
      try {
        selectMode(false);await renderer.compileAsync(scene,camera);renderer.render(scene,camera);
        selectMode(true);await renderer.compileAsync(scene,camera);renderer.render(scene,camera);
      } finally {
        for(const [o,value] of culling)o.frustumCulled=value;
        this.update(camera);
      }
    },
    status:()=>({mode:usePool?'frustum-pool':'all-sources',shaderSlots:usePool?activeSlots:lights.length,contributingSources:candidates.length,totalSources:lights.length}),
    dispose(){selectMode(false);for(const slot of slots){scene.remove(slot);slot.dispose?.();}},
  };
}

export function createTrainInteriors(THREE,trains,{lightsEnabled=true}={}){
  const lights=[],stats=[],apertureTextures=[],ownedRoots=[],clonedMaterials=[],replacements=[];
  const standard=(name,options)=>{const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.68,...options});m.name=name;return m;};
  const materials={
    floor:standard('Train non-slip warm grey floor',{color:0x8c8980}),
    wall:standard('Train cream interior panels',{color:0xd2cbbb}),
    seat:standard('Train blue fabric bench upholstery',{color:0x526e8c,roughness:.94}),
    metal:standard('Train brushed steel poles',{color:0xbdc4c5,metalness:.65,roughness:.3}),
    strip:standard('Train ceiling light diffusers',{color:0xffeed6,emissive:0xffdfb0,emissiveIntensity:.65}),
    strap:standard('Train ivory hand straps',{color:0xd7d0be}),
    passengers:standard('Low-poly commuters / vertex colour clothing',{roughness:.86}),
  };
  for(const train of trains){
    const sourceMeshes=train.children.filter(o=>o.isMesh);
    const silver=sourceMeshes.find(o=>/Silver/i.test(o.name));
    const glazing=sourceMeshes.find(o=>/Glass/i.test(o.name));
    if(!silver||!glazing)throw new Error(`Missing authored train shell: ${train.name}`);
    const shells=connectedBounds(silver.geometry).filter(b=>b.max[0]-b.min[0]>18&&b.max[1]-b.min[1]>2);
    if(shells.length!==10)throw new Error(`Expected ten authored carriages, got ${shells.length}`);
    const windows=connectedBounds(glazing.geometry).filter(b=>b.max[0]-b.min[0]>.25&&b.max[1]-b.min[1]>.5&&(b.min[2]>1.38||b.max[2]<-1.38));
    // Float lookup returns exact authored window rectangles. The grid locates
    // them; continuous x/y comparisons preserve the geometric aperture edges.
    const x0=shells[0].min[0]-.5,x1=shells.at(-1).max[0]+.5,width=4096;
    const maskData=createApertureLookup(windows,x0,x1,width);
    const mask=new THREE.DataTexture(maskData,width,2,THREE.RGBAFormat,THREE.FloatType);
    mask.minFilter=mask.magFilter=THREE.NearestFilter;mask.needsUpdate=true;apertureTextures.push(mask);
    const clones=new Map();
    for(const mesh of sourceMeshes){
      const old=mesh.material;
      if(Array.isArray(old))throw new Error('Review multi-material train shell apertures');
      let m=clones.get(old);
      if(!m){
        m=old.clone();m.onBeforeCompile=old.onBeforeCompile;
        const previousKey=old.customProgramCacheKey.call(old);
        if(/glass|frosted/i.test(old.name)){
          m.transparent=true;m.opacity=/frosted/i.test(old.name)?.23:.16;
          m.depthWrite=false;m.color.set(0xb6c8d5);m.emissive.set(0x000000);m.emissiveIntensity=0;
          m.roughness=.21;m.metalness=.08;
          m.customProgramCacheKey=()=>previousKey+'|clear-train-glazing-v1';
        }else{
          const previous=m.onBeforeCompile;
          m.onBeforeCompile=function(shader,renderer){
            previous.call(this,shader,renderer);
            shader.uniforms.uTrainApertures={value:mask};
            shader.uniforms.uTrainXRange={value:new THREE.Vector2(x0,x1)};
            shader.vertexShader='varying vec3 vTrainShellPosition;\n'+shader.vertexShader;
            shader.vertexShader=shader.vertexShader.replace('#include <begin_vertex>','#include <begin_vertex>\nvTrainShellPosition = position;');
            shader.fragmentShader='varying vec3 vTrainShellPosition;\nuniform sampler2D uTrainApertures;\nuniform vec2 uTrainXRange;\n'+shader.fragmentShader;
            shader.fragmentShader=shader.fragmentShader.replace('#include <clipping_planes_fragment>',`#include <clipping_planes_fragment>
              if(abs(vTrainShellPosition.z)>1.35 && vTrainShellPosition.y>2.0 && vTrainShellPosition.y<3.25){
                vec4 opening=texture2D(uTrainApertures,vec2((vTrainShellPosition.x-uTrainXRange.x)/(uTrainXRange.y-uTrainXRange.x),vTrainShellPosition.z>0.0?0.75:0.25));
                if(opening.y>opening.x && vTrainShellPosition.x>opening.x && vTrainShellPosition.x<opening.y && vTrainShellPosition.y>opening.z && vTrainShellPosition.y<opening.w)discard;
              }
            `);
          };
          m.customProgramCacheKey=()=>previousKey+'|authored-train-apertures-v1';
        }
        clones.set(old,m);clonedMaterials.push(m);
      }
      replacements.push({mesh,original:old,clone:m});mesh.material=m;
    }
    const writer=createDetailWriter(THREE),{box,cylinder}=writer;
    const strapGeo=new THREE.TorusGeometry(.09,.014,4,10);
    for(let car=0;car<shells.length;car++){
      const shell=shells[car],cx=(shell.min[0]+shell.max[0])/2,length=shell.max[0]-shell.min[0]-.26;
      box('floor',cx,1.18,0,length,.12,2.68);
      box('wall',cx,3.37,0,length,.11,2.67);
      // End bulkheads retain a central gangway opening.
      for(const sx of [-1,1])for(const sz of [-1,1])box('wall',cx+sx*(length/2-.04),2.25,sz*.99,.09,2.02,.70);
      for(const side of [-1,1]){
        box('strip',cx,3.296,side*.63,length-.6,.035,.15);
        box('wall',cx,1.58,side*1.32,length,.65,.07);
        const carWindows=windows.filter(b=>b.min[0]>shell.min[0]&&b.max[0]<shell.max[0]&&(side>0?b.min[2]>0:b.max[2]<0)&&b.max[0]-b.min[0]>.8);
        for(const b of carWindows){
          const wx=(b.min[0]+b.max[0])/2,ww=b.max[0]-b.min[0]-.13;
          box('metal',wx,1.38,side*.97,ww,.25,.52);
          box('seat',wx,1.61,side*.99,ww,.14,.56);
          box('seat',wx,1.87,side*1.23,ww,.44,.105);
          for(const sx of [-1,1])cylinder('metal',wx+sx*ww/2,2.31,side*.67,.022,1.93);
          const count=Math.max(2,Math.floor(ww/.48));
          for(let k=0;k<count;k++){
            const x=wx-ww/2+(k+.5)*ww/count;
            box('strap',x,2.94,side*.58,.022,.28,.022);
            writer.add(strapGeo,'strap',[x,2.73,side*.58]);
            // Thin upholstered seat seams, not a texture pretending to be a seat.
            if(k)box('wall',x-ww/count/2,1.684,side*.99,.009,.008,.51,0x526174);
          }
        }
        cylinder('metal',cx,3.13,side*.58,.022,length-.7,0xffffff,[0,0,Math.PI/2]);
      }
      // Overlapping, constant-output sources along the full ceiling, including
      // both carriage ends. No flicker, activation zones, or animation gating.
      cabinLightLayout(cx,length).forEach((def,i)=>{
        const light=new THREE.PointLight(0xffe5c7,lightsEnabled?def.intensity:0,def.distance,2);
        light.name=`${train.userData.livery} car ${car+1} ceiling practical ${i+1}`;
        light.position.set(def.x,def.y,def.z);light.castShadow=false;
        light.userData.trainInterior=true;light.userData.car=car+1;light.userData.section=i+1;
        train.add(light);lights.push(light);
      });
    }
    const people=planPassengers(shells,windows,train.userData.livery);
    compilePassengers(THREE,writer,people);
    strapGeo.dispose();
    const root=writer.finish(materials,`${train.userData.livery} train physical interiors`);
    root.traverse(o=>{o.layers.set(1);if(o.isMesh){o.castShadow=false;o.updateMatrix();o.matrixAutoUpdate=false;}});
    train.add(root);ownedRoots.push(root);
    root.userData.passengers=people;
    stats.push({livery:train.userData.livery,carriages:shells.length,windowApertures:windows.length,
      passengers:people.length,lightsPerCarriage:5,...root.userData.detailStats});
  }
  const world=new THREE.Vector3();
  return {
    stats,lights,materialReplacements:replacements,
    status:()=>({enabled:lightsEnabled,physicalLights:lights.length,perTrain:stats,worldPositions:lights.map(l=>({train:l.parent.userData.livery,car:l.userData.car,section:l.userData.section,position:l.getWorldPosition(world).toArray().map(v=>+v.toFixed(3))}))}),
    dispose(){
      for(const {mesh,original,clone} of replacements)if(mesh.material===clone)mesh.material=original;
      for(const root of ownedRoots){root.removeFromParent();root.traverse(o=>o.geometry?.dispose());}
      for(const l of lights){l.removeFromParent();l.dispose?.();}
      for(const t of apertureTextures)t.dispose();
      for(const m of [...Object.values(materials),...clonedMaterials])m.dispose();
    },
  };
}
