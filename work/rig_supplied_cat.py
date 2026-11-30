"""Untouched source + editable armature, rigid bone rotations and dual quaternion skinning."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'work'))
import rebuild_sleeping_cat as studio
OUT=ROOT/'balcony_output';REVIEW=OUT/'rigged_cat_review';REVIEW.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/Users/harshit/Downloads/cat-in-motion-3d-model-free/source/Meshy_AI_Tabby_in_Motion_0729163902_texture.glb')
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
for v in obj.data.vertices:
 p=obj.matrix_world@v.co;v.co=(p.y*.4,-p.x*.4,p.z*.4)
obj.matrix_world.identity();obj.name='Cat | original tabby with volume preserving rig'
col=bpy.data.collections.new('01 | Compact sleeping reference cat');bpy.context.scene.collection.children.link(col)
for c in list(obj.users_collection):c.objects.unlink(obj)
col.objects.link(obj)
arm=bpy.data.armatures.new('Tabby anatomical skeleton');rig=bpy.data.objects.new('Cat | editable resting pose rig',arm);col.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True);bpy.ops.object.mode_set(mode='EDIT')
spec={}
def bone(name,a,b,parent=None):
 e=arm.edit_bones.new(name);e.head=a;e.tail=b
 if parent:e.parent=arm.edit_bones[parent]
 spec[name]=(Vector(a),Vector(b))
bone('body',(0,0,0),(0,0,.15))
bone('head',(-.19,0,.07),(-.30,0,.10),'body')
for side,y in [('near',-.075),('far',.075)]:
 x=-.13 if side=='near' else -.065
 bone('front_'+side,(x,y,.015),(x-.015,y,-.105),'body')
 bone('front_'+side+'_paw',(x-.015,y,-.105),(x-.06,y,-.215),'front_'+side)
 bone('rear_'+side,(.17,y,.025),(.205,y,-.115),'body')
 bone('rear_'+side+'_paw',(.205,y,-.115),(.14,y,-.213),'rear_'+side)
tail=[(.215,.025,.04),(.265,.018,-.022),(.308,.015,-.065),(.35,.018,-.055),(.377,.018,-.020)]
for i in range(4):bone('tail_'+str(i),tail[i],tail[i+1],'body' if i==0 else 'tail_'+str(i-1))
bpy.ops.object.mode_set(mode='OBJECT')
groups={n:obj.vertex_groups.new(name=n) for n in spec}
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
for v in obj.data.vertices:
 x,y,z=v.co;w={'body':1.}
 if x<-.18:
  h=1-smooth(-.245,-.18,x);w={'head':h,'body':1-h}
 # Only limb geometry below the attachment zone enters limb chains.
 if z<.01 and x<-.035:
  side='near' if y<0 else 'far';a=1-smooth(-.085,-.025,z)
  p=1-smooth(-.14,-.085,z);w={'body':1-a,'front_'+side:a*(1-p),'front_'+side+'_paw':a*p}
 elif z<.02 and .075<x<.265:
  side='near' if y<0 else 'far';a=1-smooth(-.080,-.015,z)
  p=1-smooth(-.145,-.09,z);w={'body':1-a,'rear_'+side:a*(1-p),'rear_'+side+'_paw':a*p}
 if x>.23:
  a=smooth(.23,.272,x);i=min(3,max(0,int((x-.255)/.035)))
  w={n:k*(1-a) for n,k in w.items()};w['tail_'+str(i)]=a
 for n,k in w.items():
  if k>1e-6:groups[n].add([v.index],k,'REPLACE')
obj.vertex_groups.clear()
proxy=obj.copy();proxy.data=obj.data.copy();col.objects.link(proxy);proxy.name='Weight solver proxy'
bpy.context.view_layer.objects.active=proxy
rem=proxy.modifiers.new('Manifold weight solver surface','REMESH');rem.mode='VOXEL';rem.voxel_size=.012
bpy.ops.object.modifier_apply(modifier=rem.name)
bpy.ops.object.select_all(action='DESELECT');proxy.select_set(True);rig.select_set(True)
bpy.context.view_layer.objects.active=rig
bpy.ops.object.parent_set(type='ARMATURE_AUTO')
from mathutils.kdtree import KDTree
tree=KDTree(len(proxy.data.vertices))
for v in proxy.data.vertices:tree.insert(v.co,v.index)
tree.balance()
groups={g.index:obj.vertex_groups.new(name=g.name) for g in proxy.vertex_groups}
for v in obj.data.vertices:
 weights={}
 for co,idx,dist in tree.find_n(v.co,4):
  for g in proxy.data.vertices[idx].groups:weights[g.group]=weights.get(g.group,0)+g.weight/max(dist,.0001)**2
 total=sum(weights.values())
 normalized={g:w/total for g,w in weights.items()} if total else {}
 # Heat weights are used for limb topology; rigid torso/head masks prevent
 # distant limbs from influencing the back, ears or detached whisker islands.
 upper=smooth(-.045,.025,v.co.z)
 if v.co.x>.28:upper=1
 if upper:
  normalized={g:w*(1-upper) for g,w in normalized.items()}
  h=1-smooth(-.25,-.17,v.co.x)
  for name,amount in [('head',h),('body',1-h)]:
   idx=proxy.vertex_groups[name].index;normalized[idx]=normalized.get(idx,0)+upper*amount
 for g,w in normalized.items():
  if w>1e-6:groups[g].add([v.index],w,'REPLACE')
bpy.data.objects.remove(proxy,do_unlink=True)
obj.parent=rig
mod=obj.modifiers.new('Volume preserving anatomical pose','ARMATURE');mod.object=rig;mod.use_deform_preserve_volume=True
def turn(name,degrees):
 pb=rig.pose.bones[name];pb.rotation_mode='QUATERNION'
 from mathutils import Quaternion
 # World Y is transformed into each rest bone's local frame.
 axis=arm.bones[name].matrix_local.to_3x3().inverted()@Vector((0,1,0))
 pb.rotation_quaternion=Quaternion(axis,math.radians(degrees))
for side in ('near','far'):
 turn('front_'+side,45 if side=='near' else 72);turn('front_'+side+'_paw',0)
 turn('rear_'+side,100 if side=='near' else 40);turn('rear_'+side+'_paw',0)
 if side=='far':rig.pose.bones['rear_far'].location=arm.bones['rear_far'].matrix_local.to_3x3().inverted()@Vector((0,0,.025))
turn('head',-12)
# Keep the tail's original curved volume; turn the chain gently downward.
rig.location.z=.080
obj.location.z=0
for p in obj.data.polygons:p.use_smooth=True
for m in obj.data.materials:
 m.name='Supplied tabby / original textures'
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs:bs.inputs['Emission Strength'].default_value=0
col['revision']='supplied-tabby-rigged-v2';bpy.context.scene['cat_revision']='supplied-tabby-rigged-v2'
studio.SCENE=bpy.context.scene;studio.CAT=col;studio.create_materials();studio.create_railing();studio.setup_lighting();cams=studio.setup_cameras()
for _,c in cams:
 c.data.ortho_scale=1.1
 if c.data.type=='PERSP':c.location*=1.15
for im in bpy.data.images:
 if im.has_data:im.pack()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'supplied_tabby_rigged.blend'))
for name,c in cams:
 bpy.context.scene.camera=c;bpy.context.scene.render.filepath=str(REVIEW/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.context.scene.camera=cams[0][1];bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'supplied_tabby_rigged.blend'))
