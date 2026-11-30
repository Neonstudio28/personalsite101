import {createDetailWriter} from './palm_side_neighborhood.js';

// World metres, Y up. These bounds match the authored asphalt accessor exactly.
export const STREET={joinX:46,endX:120,roadTop:-9.495,roadBack:-34.46,roadFront:-31.32,walkTop:-9.37};
export function streetPropPlan(buildings){
  return buildings.map((b,i)=>({treeX:b.x-b.width/2+.55,bikeX:b.x+b.width/2-1.15,
    vendingX:i%2===0?b.x-b.width/2+.8:null}));
}
export function routePose(seconds,{min,max,period,phase,direction=1}){
  if(![seconds,min,max,period,phase,direction].every(Number.isFinite)||period<=0||max<=min||Math.abs(direction)!==1)throw new Error('Invalid street route');
  const u=((seconds/period+phase)%1+1)%1;
  return {x:min+(max-min)*(direction>0?u:1-u),yaw:direction>0?0:Math.PI};
}

export function createPalmStreetLife(THREE,scene,railway,plan,{lightsEnabled=true}={}){
  const root=new THREE.Group();root.name='Palm-side connected street and neighborhood life';
  const writer=createDetailWriter(THREE),{box,rod,cylinder}=writer,lights=[],actors=[],ownedMaterials=[];
  const mat=(name,options)=>{const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.85,...options});m.name=name;ownedMaterials.push(m);return m;};
  let asphalt;const cars=[],walkers=[],trees=[];
  railway.traverse(o=>{
    if(o.userData.motion_kind==='car')cars.push(o);
    if(o.userData.motion_kind==='walker')walkers.push(o);
    // GLTFLoader sanitizes spaces and punctuation in Blender node names.
    if(/slender[_ ]street[_ ]tree/i.test(o.name))trees.push(o);
    if(o.isMesh&&!Array.isArray(o.material)&&/asphalt/i.test(o.material.name))asphalt=o.material;
  });
  if(!asphalt||cars.length<3||walkers.length<8)throw new Error('Missing original road/vehicle/pedestrian assets');
  const materials={asphalt,concrete:mat('Extension sidewalk concrete',{color:0x999a98}),
    metal:mat('Extension steel fixtures',{color:0x434b50,metalness:.5,roughness:.4}),
    paint:mat('Extension worn lane markings',{color:0xd3c9aa}),
    lamp:mat('Extension warm lamp diffusers',{color:0xffe5c4,emissive:0xffdbac,emissiveIntensity:.6})};
  const {joinX,endX,roadTop,roadBack,roadFront,walkTop}=STREET;
  box('asphalt',(joinX+endX)/2,roadTop-.07,(roadBack+roadFront)/2,endX-joinX,.14,roadFront-roadBack);
  // Bridge the narrow gap from the new balcony-side paving to the original curb.
  box('concrete',(31.06+endX)/2,walkTop-.06,-35.21,endX-31.06,.12,1.50);
  // Continue the full sidewalk past the final apartment; do not cover its pots.
  box('concrete',(74.42+endX)/2,walkTop-.06,-35.56,endX-74.42,.12,2.2);
  box('concrete',(joinX+endX)/2,roadTop+.025,roadBack+.04,endX-joinX,.12,.12);
  for(let x=46.5;x<endX;x+=1.2)box('metal',x,walkTop+.002,-34.90,.009,.004,.75,0x6f7777);
  for(let x=48;x<endX;x+=8)box('paint',x,roadTop+.006,-32.72,3,.012,.055);
  box('paint',(joinX+endX)/2,roadTop+.006,roadFront-.14,endX-joinX,.012,.055);
  function point(name,x,y,z,power,range,lightLayer=1){
    const l=new THREE.PointLight(0xffd2a8,lightsEnabled?power:0,range,2);
    l.name=name;l.layers.set(lightLayer);l.position.set(x,y,z);l.castShadow=false;root.add(l);lights.push(l);return l;
  }
  for(const [i,b] of plan.buildings.entries()){
    // Warm door light underneath each awning. Source sits outside opaque glazing.
    const z=b.z+3.55,y=b.y+2.17;
    box('metal',b.x,y+.09,z,.48,.12,.19);
    box('lamp',b.x,y+.016,z+.015,.38,.03,.13);
    point(`${b.shop} / entrance`,b.x,y-.035,z+.10,4.8,14,2);
    for(let floor=1;floor<b.floors;floor++)if((floor+i)%3===0){
      // Only occupied windows spill light; upper floors retain cool shadow depth.
      // Offset the spill from the wall for a wider pool without a pin-sized hotspot.
      point(`${b.shop} / occupied floor ${floor}`,b.x-.42,b.y+floor*b.floorHeight+1.55,b.z+5.0,9,16,2);
    }
  }
  for(const x of [39,53,67,81,100]){
    cylinder('metal',x,walkTop+.12,-34.66,.14,.24);
    rod('metal',[x,walkTop,-34.66],[x,-4.9,-34.66],.055);
    rod('metal',[x,-4.9,-34.66],[x,-4.9,-33.85],.040);
    box('metal',x,-4.93,-33.85,.42,.10,.26);
    box('lamp',x,-4.99,-33.85,.34,.025,.19);
    point(`Extension street lamp ${x}`,x,-5.08,-33.85,15.4,23,1);
  }
  const props=streetPropPlan(plan.buildings),treeCopies=[];
  materials.foliage=mat('Extension low-poly street tree leaves',{color:0xffffff,roughness:.94});
  materials.bark=mat('Extension street tree bark',{color:0x625342,roughness:.92});
  materials.rubber=mat('Extension bicycle rubber',{color:0x25282b});
  materials.enamel=mat('Extension bicycles and vending enamel',{color:0xffffff,metalness:.15,roughness:.48});
  materials.display=mat('Extension vending illuminated display',{color:0xd8eef1,emissive:0xbcdce5,emissiveIntensity:.55});
  for(const [i,p] of props.entries()){
    const tx=p.treeX,ty=walkTop,tz=-34.68;
    if(trees.length){
      const source=trees[i%trees.length],copy=source.clone(true);
      copy.name=`Extension street tree ${i+1}`;copy.position.set(tx,ty,tz);
      copy.traverse(o=>{o.layers.set(1);if(o.isMesh)o.castShadow=false;});
      root.add(copy);treeCopies.push({source,copy});
    }else{
    cylinder('bark',tx,ty+.85,tz,.085,1.7,0x665442);
    rod('bark',[tx,ty+1.1,tz],[tx-.34,ty+1.75,tz],.055,0x665442);
    rod('bark',[tx,ty+1.25,tz],[tx+.34,ty+1.9,tz],.05,0x665442);
    for(let leafIndex=0;leafIndex<12;leafIndex++){
      const a=leafIndex*Math.PI*(3-Math.sqrt(5)),r=.18+.13*Math.sqrt(leafIndex);
      const ly=ty+1.95+(leafIndex%4)*.29;
      writer.leaf(tx+Math.cos(a)*r,ly,tz+Math.sin(a)*r,.29,.34,.27,[0x355641,0x456d49,0x527b4e][leafIndex%3]);
    }
    }
    box('metal',p.treeX,walkTop+.006,-34.68,.54,.012,.30);
    const x=p.bikeX,y=walkTop,z=-35.82;
    const rear=[x-.52,y+.32,z],front=[x+.52,y+.32,z];
    for(const hub of [rear,front])for(let k=0;k<16;k++){
      const a=k*Math.PI/8,b=(k+1)*Math.PI/8,rim=t=>[hub[0]+.30*Math.cos(t),hub[1]+.30*Math.sin(t),z];
      rod('rubber',rim(a),rim(b),.028);
      if(k%2===0)rod('metal',hub,rim(a),.006);
    }
    const crank=[x-.08,y+.32,z],seat=[x-.22,y+.85,z],head=[x+.32,y+.84,z];
    for(const [a,b] of [[rear,seat],[seat,crank],[crank,rear],[seat,head],[head,crank],[head,front]])rod('enamel',a,b,.024,i%2?0xa35441:0x617c83);
    rod('metal',seat,[seat[0],y+.94,z],.018);box('rubber',seat[0],y+.96,z,.24,.06,.15);
    rod('metal',head,[x+.32,y+1.02,z],.018);rod('metal',[x+.32,y+1.02,z-.18],[x+.32,y+1.02,z+.18],.018);
    rod('metal',crank,[x-.08,y+.28,z+.17],.018);box('rubber',x-.08,y+.28,z+.19,.15,.035,.07);
    rod('metal',[x,y+.35,z],[x+.12,y,z+.15],.018);
    if(p.vendingX!==null){
      const vx=p.vendingX,vz=plan.buildings[i].z+3.80;
      box('enamel',vx,y+.91,vz,.78,1.82,.56,0x427d9b);
      box('display',vx-.045,y+1.15,vz+.286,.59,.91,.025);
      for(let row=0;row<3;row++)for(let col=0;col<4;col++)
        cylinder('enamel',vx-.25+col*.135,y+.87+row*.25,vz+.325,.041,.14,[0xe7ca68,0xd97763,0x75aeb0,0xd9ded7][col]);
      box('metal',vx,y+.36,vz+.293,.53,.16,.025);box('metal',vx+.30,y+.72,vz+.30,.085,.22,.028);
      box('lamp',vx,y+1.70,vz+.29,.59,.08,.02);
    }
  }
  const street=writer.finish(materials,'Connected asphalt, paving and practical fixtures');
  street.traverse(o=>{o.layers.set(1);if(o.isMesh){o.castShadow=false;o.updateMatrix();o.matrixAutoUpdate=false;}});
  root.add(street);
  function actor(source,kind,index,route,z){
    const object=source.clone(true);object.name=`Palm-side ${kind} ${index+1}`;
    // Own root motion; inherited limb animation is copied after the source mixer.
    const pairs=[];
    function pair(a,b){if(a!==source)pairs.push([a,b]);a.children.forEach((c,i)=>pair(c,b.children[i]));}
    pair(source,object);
    object.traverse(o=>{o.layers.set(1);o.matrixAutoUpdate=true;if(o.isMesh)o.castShadow=false;});
    root.add(object);const entry={object,source,pairs,kind,index,route,z};actors.push(entry);return object;
  }
  // Source car forward is +X; lanes exactly match the existing Japanese street.
  cars.slice(0,3).forEach((source,i)=>{
    const direction=i===1?-1:1;
    const car=actor(source,'car',i,{min:-46,max:116,period:36,phase:[.59,.32,.87][i],direction},direction>0?-32.20:-33.24);
    const beam=new THREE.SpotLight(0xffefd6,lightsEnabled?7:0,13,.42,.75,2);
    beam.name=`Extension car ${i+1} headlights`;beam.position.set(1.12,.52,0);beam.castShadow=false;
    beam.target.position.set(8,-.15,0);car.add(beam,beam.target);
  });
  walkers.slice(0,8).forEach((source,i)=>actor(source,'walker',i,
    {min:29,max:110,period:180,phase:(i+.3)/10,direction:i%2?-1:1},i%2?-35.55:-35.02));
  scene.add(root);
  return {lights,
    update(seconds){
      for(const {source,copy} of treeCopies)copy.quaternion.copy(source.quaternion);
      for(const a of actors){
        for(const [source,copy] of a.pairs){copy.position.copy(source.position);copy.quaternion.copy(source.quaternion);copy.scale.copy(source.scale);}
        const pose=routePose(seconds,a.route);
        a.object.position.set(pose.x,a.kind==='car'?-9.40000057220459:walkTop+(a.source.position.y+9.4),a.z);
        a.object.rotation.set(0,pose.yaw,0);
      }
    },
    status:()=>({road:STREET,streetProps:{trees:props.length,reusedTrees:treeCopies.length,bicycles:props.length,vendingMachines:props.filter(p=>p.vendingX!==null).length},physicalPointLights:lights.length,carHeadlights:3,cars:3,pedestrians:8,
      addedStreet:street.userData.detailStats,actors:actors.map(a=>({kind:a.kind,index:a.index,position:a.object.position.toArray().map(v=>+v.toFixed(3))}))}),
    dispose(){root.removeFromParent();street.traverse(o=>o.geometry?.dispose());for(const m of ownedMaterials)m.dispose();root.traverse(o=>{if(o.isLight)o.dispose?.();});},
  };
}
