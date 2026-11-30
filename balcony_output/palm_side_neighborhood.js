// Reference-led narrow Tokyo apartments. Plans are serializable; geometry is
// compiled by material slot so façade detail does not mean hundreds of draws.
export function createNeighborhoodPlan() {
  const widths=[6.1,5.4,6.2,5.8,6.0,5.5,6.4];
  const floors=[6,4,7,5,6,4,7];
  const finishes=['ivory','ochre','charcoal','plaster','terracotta','plaster','ivory'];
  let edge=31.2;
  const buildings=widths.map((width,i)=>{
    const x=edge+width/2; edge+=width+.28;
    return {id:`palm-side-${i+1}`,x,z:-39.9-(i%3)*.18,y:-9.38,width,depth:7,
      floors:floors[i],floorHeight:3.25,height:floors[i]*3.25,finish:finishes[i],
      exposedSides:i===0?['front','left','back']:i===6?['front','right','back']:['front','back'],
      shop:['やまだ書店','田中電気','青空ハイツ','たなかクリニック','喫茶 あおい','みなみ歯科','浅草レジデンス'][i]};
  });
  const placements=buildings.flatMap((b,i)=>[
    {kind:'mass',building:i,owner:`${b.id}:mass`},
    {kind:'shop',building:i,owner:`${b.id}:front:0`},
    ...Array.from({length:b.floors-1},(_,f)=>({kind:'balcony',building:i,floor:f+1,owner:`${b.id}:front:${f+1}`})),
    {kind:'roof',building:i,owner:`${b.id}:roof`},
    {kind:'street',building:i,owner:`${b.id}:street`},
  ]);
  if(new Set(placements.map(p=>p.owner)).size!==placements.length)throw new Error('Duplicate apartment module ownership');
  for(let i=1;i<buildings.length;i++){
    const a=buildings[i-1],b=buildings[i];
    if(a.x+a.width/2>=b.x-b.width/2)throw new Error('Apartment footprint overlap');
  }
  return {revision:'palm-side-v1',seed:601,buildings,placements,diagnostics:{duplicateOwners:[],missingModules:[],minimumGapMetres:.28}};
}

// Shared local mesh writer also used by train interiors. Flat-normal boxes,
// capped low-sided cylinders and faceted plants keep the established style.
export function createDetailWriter(THREE) {
  const buffers=new Map();
  const unitBox=new THREE.BoxGeometry(1,1,1);
  const unitCylinder=new THREE.CylinderGeometry(1,1,1,10);
  const unitLeaf=new THREE.IcosahedronGeometry(1,0);
  const matrix=new THREE.Matrix4(),q=new THREE.Quaternion(),e=new THREE.Euler();
  const v=new THREE.Vector3(),n=new THREE.Vector3(),normalMatrix=new THREE.Matrix3();
  const color=new THREE.Color();
  function add(geo,slot,pos,scale=[1,1,1],rotation=[0,0,0],tint=0xffffff){
    let b=buffers.get(slot);if(!b){b={positions:[],normals:[],uvs:[],colors:[]};buffers.set(slot,b);}
    matrix.compose(new THREE.Vector3(...pos),q.setFromEuler(e.set(...rotation)),new THREE.Vector3(...scale));
    normalMatrix.getNormalMatrix(matrix);color.set(tint);
    const p=geo.attributes.position,normal=geo.attributes.normal,uv=geo.attributes.uv;
    const count=geo.index?geo.index.count:p.count;
    for(let j=0;j<count;j++){
      const i=geo.index?geo.index.getX(j):j;
      v.fromBufferAttribute(p,i).applyMatrix4(matrix); n.fromBufferAttribute(normal,i).applyMatrix3(normalMatrix).normalize();
      b.positions.push(v.x,v.y,v.z);b.normals.push(n.x,n.y,n.z);b.colors.push(color.r,color.g,color.b);
      // Projection in metres gives consistent concrete/tile density at corners.
      if(geo===unitBox){
        const ax=Math.abs(n.x),ay=Math.abs(n.y),az=Math.abs(n.z);
        b.uvs.push((ax>az&&ax>ay?v.z:v.x)/3,(ay>ax&&ay>az?v.z:v.y)/3);
      }else b.uvs.push(uv?uv.getX(i):0,uv?uv.getY(i):0);
    }
  }
  function box(slot,x,y,z,w,h,d,tint=0xffffff,rotation=[0,0,0]){add(unitBox,slot,[x,y,z],[w,h,d],rotation,tint);}
  function cylinder(slot,x,y,z,radius,height,tint=0xffffff,rotation=[0,0,0]){add(unitCylinder,slot,[x,y,z],[radius,height,radius],rotation,tint);}
  function rod(slot,a,b,radius=.025,tint=0xffffff){
    const av=new THREE.Vector3(...a),bv=new THREE.Vector3(...b),delta=bv.clone().sub(av);
    const rot=new THREE.Euler().setFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,1,0),delta.clone().normalize()));
    cylinder(slot,...av.add(bv).multiplyScalar(.5).toArray(),radius,delta.length(),tint,rot.toArray().slice(0,3));
  }
  function leaf(x,y,z,sx,sy,sz,tint=0x688448){add(unitLeaf,'foliage',[x,y,z],[sx,sy,sz],[0,y*.7,x*.2],tint);}
  function finish(materials,name){
    const root=new THREE.Group();root.name=name;let triangles=0;
    for(const [slot,b] of buffers){
      if(!materials[slot])throw new Error(`Missing material slot: ${slot}`);
      const geo=new THREE.BufferGeometry();
      geo.setAttribute('position',new THREE.Float32BufferAttribute(b.positions,3));
      geo.setAttribute('normal',new THREE.Float32BufferAttribute(b.normals,3));
      geo.setAttribute('uv',new THREE.Float32BufferAttribute(b.uvs,2));
      geo.setAttribute('color',new THREE.Float32BufferAttribute(b.colors,3));
      geo.computeBoundingBox();geo.computeBoundingSphere();
      const mesh=new THREE.Mesh(geo,materials[slot]);mesh.name=`${name} / ${slot}`;
      mesh.castShadow=true;mesh.receiveShadow=true;root.add(mesh);triangles+=b.positions.length/9;
    }
    unitBox.dispose();unitCylinder.dispose();unitLeaf.dispose();
    root.userData.detailStats={triangles,draws:buffers.size};return root;
  }
  return {add,box,cylinder,rod,leaf,finish};
}

export function createPalmSideNeighborhood(THREE,concrete) {
  const plan=createNeighborhoodPlan(),writer=createDetailWriter(THREE);
  const {box,cylinder,rod,leaf}=writer;
  const mat=(name,options={})=>{const m=new THREE.MeshStandardMaterial({vertexColors:true,roughness:.78,...options});m.name=name;return m;};
  const materials={
    tile:mat('Palm-side real concrete / small ceramic façade tile',{map:concrete,bumpMap:concrete,bumpScale:.018}),
    plaster:mat('Palm-side weathered concrete plaster',{map:concrete,bumpMap:concrete,bumpScale:.022}),
    trim:mat('Palm-side concrete sills'),metal:mat('Palm-side dark balcony steel',{metalness:.5,roughness:.43}),
    glass:mat('Palm-side blue glass',{color:0x526d83,roughness:.24,metalness:.25}),
    warm:mat('Palm-side occupied room glazing',{color:0xc8b18f,emissive:0xffd5a5,emissiveIntensity:.7,roughness:.42}),
    roof:mat('Palm-side roof membrane',{color:0x54616a}),
    foliage:mat('Palm-side balcony plants'),pot:mat('Palm-side terracotta pots'),
  };
  const tile=materials.tile;
  const normalizedConcrete=`#include <map_fragment>
    // This source photograph is dark; normalize its reflectance without making
    // masonry emissive or erasing the real surface texture.
    diffuseColor.rgb *= clamp(vec3(0.72)+sampledDiffuseColor.rgb*2.0,vec3(0.60),vec3(1.08))
      / max(sampledDiffuseColor.rgb,vec3(0.001));
  `;
  materials.plaster.onBeforeCompile=shader=>{shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',normalizedConcrete);};
  materials.plaster.customProgramCacheKey=()=> 'palm-side-plaster-reflectance-v1';
  tile.onBeforeCompile=shader=>{
    shader.fragmentShader=shader.fragmentShader.replace('#include <map_fragment>',`${normalizedConcrete}
      vec2 tileUV = vMapUv * (3.0 / 0.22);
      vec2 cellEdge = min(fract(tileUV),1.0-fract(tileUV));
      vec2 aa = max(fwidth(tileUV),vec2(0.001));
      vec2 insideTile = smoothstep(vec2(0.022),vec2(0.022)+aa,cellEdge);
      diffuseColor.rgb *= mix(0.70,1.0,insideTile.x*insideTile.y);
    `);
  };
  tile.customProgramCacheKey=()=> 'palm-side-tile-grid-v1';
  const finishes={ivory:0xc4c1b6,ochre:0xad8961,charcoal:0x646a71,plaster:0xc4c2b9,terracotta:0xaa7156};
  const local=(b)=>({
    box:(slot,x,y,z,w,h,d,col,rot)=>box(slot,b.x+x,b.y+y,b.z+z,w,h,d,col,rot),
    rod:(slot,a,c,r,col)=>rod(slot,[b.x+a[0],b.y+a[1],b.z+a[2]],[b.x+c[0],b.y+c[1],b.z+c[2]],r,col),
    cylinder:(slot,x,y,z,r,h,col,rot)=>cylinder(slot,b.x+x,b.y+y,b.z+z,r,h,col,rot),
  });
  function railing(b,x,y,z,width,depth=0){
    const f=local(b),metal=0x343b3d;
    f.box('metal',x,y+1,z,width,.065,.07,metal);
    f.box('metal',x,y+.14,z,width,.035,.045,metal);
    for(let i=0;i<=Math.round(width/.28);i++)f.box('metal',x-width/2+i*width/Math.round(width/.28),y+.55,z,.035,1.0,.035,metal);
    if(depth)for(const s of [-1,1]){
      f.box('metal',x+s*width/2,y+1,z-depth/2,.055,.065,depth,metal);
      for(let j=0;j<4;j++)f.box('metal',x+s*width/2,y+.55,z-j*depth/3,.035,1,.035,metal);
    }
  }
  function plant(b,x,y,z,size=.65){
    const f=local(b);f.cylinder('pot',x,y+.2*size,z,.19*size,.40*size,0xa27b60);
    f.cylinder('trim',x,y+.405*size,z,.16*size,.018,0x34302b);
    f.rod('metal',[x,y+.4*size,z],[x,y+1.18*size,z],.018,0x586846);
    for(let k=0;k<7;k++){
      const angle=k*2.4,yy=y+(.58+k*.08)*size;
      leaf(b.x+x+Math.cos(angle)*.22*size,b.y+yy,b.z+z+Math.sin(angle)*.22*size,.24*size,.14*size,.15*size,k%2?0x738d4f:0x405f3c);
    }
  }
  function ac(b,x,y,z){
    const f=local(b);f.box('trim',x,y,z,.83,.54,.30,0xb8bcb6);
    f.cylinder('metal',x-.13,y,z+.16,.185,.022,0x4d5658,[Math.PI/2,0,0]);
    for(let k=-3;k<=3;k++)f.box('trim',x-.13,y+k*.045,z+.176,.38,.017,.015,0x9caba9);
    for(const s of [-1,1])f.box('metal',x+s*.29,y-.32,z-.04,.06,.1,.42,0x626767);
    f.rod('trim',[x+.37,y-.15,z],[x+.51,y-.15,z],.02,0xb9b29e);
    f.rod('trim',[x+.51,y-.15,z],[x+.51,y-.75,z],.025,0xb9b29e);
  }
  const registry={
    mass(b){
      const f=local(b),slot=b.finish==='plaster'?'plaster':'tile',col=finishes[b.finish],w=b.width,h=b.height;
      // Solid rear mass with full side returns, not a box covering the balcony.
      f.box(slot,0,h/2,-.6,w,h,b.depth-1.2,col);
      for(const s of [-1,1])f.box(slot,s*(w/2-.18),h/2,2.9,.36,h,1.2,col);
      f.box('roof',0,h+.08,0,w,.16,b.depth,0x727879);
      f.box('trim',0,.08,0,w+.12,.16,b.depth+.12,0xb5b5ac);
      // Exposed end walls get small service windows; party walls stay undecorated.
      for(const side of b.exposedSides.filter(s=>s==='left'||s==='right')){
        const s=side==='left'?-1:1;
        for(let floor=1;floor<b.floors;floor++)for(const z of [-1.8,.5]){
          f.box('metal',s*(w/2+.015),floor*b.floorHeight+1.6,z,.035,1.25,.78,0x414747);
          f.box('glass',s*(w/2+.04),floor*b.floorHeight+1.6,z,.025,1.12,.65);
        }
      }
    },
    balcony(b,p){
      const f=local(b),w=b.width,y=p.floor*b.floorHeight,slot=b.finish==='plaster'?'plaster':'tile',col=finishes[b.finish];
      f.box(slot,0,y,2.85,w,.22,1.5,col); // slab / soffit
      f.box('trim',0,y+.15,2.82,w-.72,.075,1.31,0x9c9d94);
      // Recessed sliding glazing with depth and jambs, beneath the slab above.
      const wx=-.42,ww=w-2.25;
      f.box('metal',wx,y+1.36,2.42,ww+.14,2.37,.08,0x464d50);
      f.box((p.floor+p.building)%3===0?'warm':'glass',wx,y+1.36,2.48,ww,2.22,.035);
      for(const x of [wx-ww/2,wx,wx+ww/2])f.box('metal',x,y+1.36,2.515,.045,2.3,.045,0x515a5a);
      f.box('trim',wx,y+2.59,2.57,ww+.3,.12,.25,col);
      railing(b,0,y+.18,3.47,w-.65,1.04);
      if(p.building%3===2)f.box(slot,0,y+.53,3.48,w-.72,.64,.085,col);
      ac(b,w/2-.92,y+1.68,2.67);
      plant(b,-w/2+.78,y+.2,3.05,.67+(p.floor%2)*.13);
    },
    shop(b,p){
      const f=local(b),w=b.width;
      f.box('metal',0,1.27,2.52,w-.8,2.50,.10,0x384448);
      f.box('glass',0,1.27,2.59,w-1.0,2.30,.045);
      for(const x of [-w*.27,0,w*.27])f.box('metal',x,1.28,2.63,.055,2.36,.04,0x999f9d);
      for(const x of [-.14,.14])f.box('metal',x,1.13,2.7,.035,.43,.06,0xd0c8b1);
      f.box('trim',0,2.8,3.12,w-.45,.69,.38,0xe2ddcc);
      const canvas=document.createElement('canvas');canvas.width=512;canvas.height=96;
      const c=canvas.getContext('2d');c.fillStyle='#e4e0d2';c.fillRect(0,0,512,96);
      c.textAlign='center';c.textBaseline='middle';c.fillStyle='#293c49';c.font='600 43px "Hiragino Kaku Gothic ProN", sans-serif';c.fillText(b.shop,256,42);
      c.font='14px sans-serif';c.fillText(['古本・雑誌・文具','でんき・修理','RESIDENCE','内科・小児科','COFFEE & TEA','DENTAL CLINIC','RESIDENCE'][p.building],256,78);
      const tex=new THREE.CanvasTexture(canvas);tex.colorSpace=THREE.SRGBColorSpace;
      const key=`sign${p.building}`;materials[key]=mat(`Palm-side shop sign ${b.shop}`,{map:tex,roughness:.85});
      const sign=new THREE.PlaneGeometry(w-.6,.59);
      writer.add(sign,key,[b.x,b.y+2.8,b.z+3.32]);sign.dispose();
      f.box('roof',0,2.31,3.22,w-.5,.085,.80,p.building%2?0x556a61:0x7d8171,[-.12,0,0]);
      for(const x of [-w/2+.5,w/2-.5])plant(b,x,.10,3.33,.95);
    },
    roof(b,p){
      const f=local(b),h=b.height,w=b.width;
      for(const s of [-1,1])f.box('trim',s*(w/2-.1),h+.38,0,.2,.60,7,finishes[b.finish]);
      f.box('trim',0,h+.38,-3.4,w,.60,.2,finishes[b.finish]);
      railing(b,0,h+.16,3.41,w-.2);
      f.box('plaster',-w*.18,h+1.05,-1.05,2.1,1.95,2.5,0xb5b5a9);
      f.box('roof',-w*.18,h+2.06,-1.05,2.28,.15,2.65,0x7d8484);
      ac(b,-w*.18,h+1.1,.35);
      if(p.building%2===0){
        const tx=w*.22,tz=-1.5;
        for(const sx of [-.57,.57])for(const sz of [-.57,.57])f.box('metal',tx+sx,h+.85,tz+sz,.065,1.4,.065,0x4b5658);
        f.box('metal',tx,h+1.59,tz,1.35,.12,1.35,0x657171);
        f.cylinder('trim',tx,h+2.5,tz,.56,1.72,0xcbb996);
        f.cylinder('metal',tx,h+1.78,tz,.58,.06,0x9b9f93);
        f.cylinder('trim',tx,h+3.39,tz,.32,.09,0xcbb996);
        f.rod('metal',[tx-.57,h+.18,tz+.57],[tx+.57,h+1.56,tz+.57],.027,0x485558);
        f.rod('metal',[tx+.57,h+.18,tz+.57],[tx-.57,h+1.56,tz+.57],.027,0x485558);
      }
      const ax=-w*.31,az=-2.6;
      f.rod('metal',[ax,h,az],[ax,h+4.1,az],.022,0x596167);
      f.rod('metal',[ax-1,h+3.85,az],[ax+1,h+3.85,az],.018,0x778080);
      for(let k=-3;k<=3;k++)f.rod('metal',[ax+k*.25,h+3.85,az-.32],[ax+k*.25,h+3.85,az+.32],.014,0x778080);
    },
    street(b){
      const f=local(b);f.box('trim',0,-.075,4.15,b.width+.28,.15,1.32,0x9b9c97);
      for(let i=0;i<Math.floor(b.width/.6);i++)f.box('metal',-b.width/2+.3+i*.6,.009,4.16,.01,.01,1.24,0x6f7777);
      f.box('trim',0,-.13,4.79,b.width+.28,.25,.12,0xaaa99f);
    },
  };
  for(const p of plan.placements){
    if(!registry[p.kind])throw new Error(`Missing apartment module: ${p.kind}`);
    registry[p.kind](plan.buildings[p.building],p);
  }
  const root=writer.finish(materials,'Palm-side reference apartment row');
  root.traverse(o=>{o.layers.set(2);if(o.isMesh){o.updateMatrix();o.matrixAutoUpdate=false;}});
  root.userData.plan=plan;
  root.userData.detailStats={...root.userData.detailStats,buildings:plan.buildings.length,modules:plan.placements.length,firstFacadeX:31.2,lastFacadeX:plan.buildings.at(-1).x+plan.buildings.at(-1).width/2};
  return root;
}
