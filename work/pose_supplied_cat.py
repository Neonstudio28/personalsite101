"""Pose a copy of the user supplied tabby; retain its topology, UVs and textures."""
import bpy,sys,math,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'work'))
import rebuild_sleeping_cat as studio
OUT=ROOT/'balcony_output';REVIEW=OUT/'supplied_cat_review';REVIEW.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/Users/harshit/Downloads/cat-in-motion-3d-model-free/source/Meshy_AI_Tabby_in_Motion_0729163902_texture.glb')
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
source=[obj.matrix_world@v.co for v in obj.data.vertices]
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
for v,p in zip(obj.data.vertices,source):
 # Long axis becomes railing X. Fold the lower limbs into the resting body.
 x=p.y*.40;y=-p.x*.40
 z=.005+max(0,p.z+.03)*.32
 leg=1-smooth(-.21,.02,p.z)
 z=(1-leg)*z+leg*(.018+(p.z+.57)*.12)
 x+=leg*(-.110 if x<0 else -.070)
 # Lower the short neck and head into a relaxed forward resting position.
 head=1-smooth(-.56,-.27,p.y)
 z-=head*.040
 z=max(.007,z)
 # Tail drops over the rear end; preserve its mesh and striped texture.
 tail=smooth(.54,.69,p.y)
 x=x*(1-tail)+p.y*.40*tail
 tail_z=.030-(p.y-.54)*.48+p.z*.30
 z=z*(1-tail)+tail_z*tail
 y-=tail*.12
 v.co=(x,y,z)
obj.matrix_world.identity();obj.name='Cat | supplied textured tabby resting on ledge'
for p in obj.data.polygons:p.use_smooth=True
obj.data.update()
col=bpy.data.collections.new('01 | Compact sleeping reference cat');bpy.context.scene.collection.children.link(col)
for c in list(obj.users_collection):c.objects.unlink(obj)
col.objects.link(obj);col['revision']='supplied-tabby-resting-v1'
for m in obj.data.materials:
 m.name='Supplied tabby / original textures'
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs:bs.inputs['Emission Strength'].default_value=0
studio.SCENE=bpy.context.scene;studio.CAT=col;studio.create_materials();studio.create_railing();studio.setup_lighting();cams=studio.setup_cameras()
for _,cam in cams:
 cam.data.ortho_scale=1.10
 if cam.data.type=='PERSP':cam.location*=1.15
for image in bpy.data.images:
 if image.has_data:image.pack()
bpy.context.scene['cat_revision']='supplied-tabby-resting-v1'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'supplied_tabby_resting.blend'))
for name,cam in cams:
 bpy.context.scene.camera=cam;bpy.context.scene.render.filepath=str(REVIEW/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.context.scene.camera=cams[0][1];bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'supplied_tabby_resting.blend'))
print('SUPPLIED_CAT_SAVED',len(obj.data.vertices),len(obj.data.polygons),flush=True)
