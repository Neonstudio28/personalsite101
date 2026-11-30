// Fixed, dimensioned commuter poses in metres. Geometry is compiled once into
// one vertex-colour batch per train; the existing train root owns all motion.
// Closed faceted clothing/head/limb pieces, not continuous skin or a walking rig.
export function planPassengers(shells,windows,livery){
  const people=[];
  shells.forEach((shell,car)=>{
    const seats=windows.filter(b=>b.min[0]>shell.min[0]&&b.max[0]<shell.max[0]&&b.min[2]>0&&b.max[0]-b.min[0]>.8);
    if(seats.length<3)throw new Error('Insufficient bench windows for passenger placement');
    for(const side of [-1,1])for(const k of [0,seats.length-1]){
      const b=seats[k];people.push({id:`${livery}:${car}:seat:${side}:${k}`,car,pose:'seated',
        position:[(b.min[0]+b.max[0])/2,1.24,side*1.0],yaw:side>0?Math.PI:0,variant:car*7+k+(side>0?3:0)});
    }
    // Aisle positions align with wide windows, not doors or gangways.
    for(const k of new Set([1,seats.length-2])){
      const b=seats[k];people.push({id:`${livery}:${car}:stand:${people.length}`,car,pose:'standing',
        position:[(b.min[0]+b.max[0])/2,1.24,k===1?.12:-.12],yaw:k===1?.32:-.3,variant:car*7+k+5});
    }
  });
  return people;
}

export function compilePassengers(THREE,writer,people){
  const head=new THREE.IcosahedronGeometry(1,1),hair=new THREE.IcosahedronGeometry(1,0);
  const torso=new THREE.CylinderGeometry(.25,.21,1,6);
  const clothes=[0x697985,0xa69b88,0x596452,0x877168,0x475365,0xc2b5a0];
  const skins=[0xc89d7e,0xb88d70,0xdfb394,0x987259];
  for(const p of people){
    const cos=Math.cos(p.yaw),sin=Math.sin(p.yaw),coat=clothes[p.variant%clothes.length],skin=skins[p.variant%skins.length];
    const pos=([x,y,z])=>[p.position[0]+x*cos+z*sin,p.position[1]+y,p.position[2]-x*sin+z*cos];
    const piece=(geo,v,scale,col)=>writer.add(geo,'passengers',pos(v),scale,[0,p.yaw,0],col);
    const box=(v,scale,col)=>writer.box('passengers',...pos(v),...scale,col,[0,p.yaw,0]);
    const limb=(a,b,r,col)=>writer.rod('passengers',pos(a),pos(b),r,col);
    const seated=p.pose==='seated',hip=seated?.52:.90,shoulder=seated?1.00:1.39;
    piece(torso,[0,(hip+shoulder)/2,0],[1,shoulder-hip+.1,.66],coat);
    box([0,hip,0],[.34,.17,.25],0x394454);
    const neck=shoulder+.065,hy=shoulder+.235;
    limb([0,shoulder,0],[0,neck+.08,0],.066,skin);
    piece(head,[0,hy,0],[.135,.177,.135],skin);
    piece(hair,[0,hy+.066,-.017],[.143,.14,.143],p.variant%3?0x292d32:0x68523f);
    piece(hair,[0,hy-.013,.128],[.030,.040,.032],skin); // small faceted nose
    for(const s of [-1,1]){
      box([s*.045,hy+.012,.124],[.018,.017,.013],0x393231);
      const knee=seated?[s*.11,.44,.34]:[s*.11,.44,.015];
      limb([s*.105,hip,0],knee,.073,0x394454);
      limb(knee,[s*.11,.075,seated?.35:.025],.059,0x394454);
      box([s*.11,.035,seated?.40:.08],[.135,.07,.25],0x2b3038);
      const elbow=[s*.255,shoulder-.24,.10],hand=[s*.095,shoulder-.31,.24];
      limb([s*.20,shoulder-.015,0],elbow,.062,coat);
      limb(elbow,hand,.052,coat);
      piece(head,hand,[.049,.045,.057],skin);
    }
    box([0,shoulder-.305,.27],[.12,.018,.07],0x25303a); // phone held above lap / waist
    if(p.variant%3===0)box([.28,seated?.18:.22,seated?.26:-.04],[.22,.29,.16],0x76614d); // commuter bag
  }
  head.dispose();hair.dispose();torso.dispose();
}

export function cabinLightLayout(center,length){
  const count=5,margin=.8,span=length-2*margin;
  return Array.from({length:count},(_,i)=>({x:center-span/2+i*span/(count-1),y:3.12,z:0,intensity:10,distance:9}));
}
