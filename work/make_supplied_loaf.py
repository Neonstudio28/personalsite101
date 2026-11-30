"""Build a loaf pose from the untouched supplied tabby mesh."""
import bpy,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'work'))
import rebuild_sleeping_cat as studio
OUT=ROOT/'balcony_output';REVIEW=OUT/'loaf_cat_review';REVIEW.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/Users/harshit/Downloads/cat-in-motion-3d-model-free/source/Meshy_AI_Tabby_in_Motion_0729163902_texture.glb')
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
source=[obj.matrix_world@v.co for v in obj.data.vertices]
def smooth(a,b,x):
 t=max(0,min(1,(x-a)/(b-a)));return t*t*(3-2*t)
for v,p in zip(obj.data.vertices,source):
 x=p.y*.40;y=-p.x*.40
 tail=smooth(.50,.72,p.y)
 z=.024+max(0,p.z+.08)*.36
 if p.z<-.08 and not tail:
  fold=smooth(-.08,-.30,p.z)
  x*=1-.25*fold;y*=1-.52*fold
  z=.026+(p.z+.90)*.028
 if tail:
  q=smooth(.50,.90,p.y)
  x=.20+(p.y-.50)*.30;y*=.70;z=.070-q*.16+p.z*.10
 v.co=(x,y,max(.012,z))
obj.matrix_world.identity();obj.name='Cat | supplied tabby compact loaf pose'
for poly in obj.data.polygons:poly.use_smooth=True
for m in obj.data.materials:
 m.name='Supplied tabby / original textures'
 bs=m.node_tree.nodes.get('Principled BSDF')
 if bs:bs.inputs['Emission Strength'].default_value=0
col=bpy.data.collections.new('01 | Compact sleeping reference cat');bpy.context.scene.collection.children.link(col)
for c in list(obj.users_collection):c.objects.unlink(obj)
col.objects.link(obj);col['revision']='supplied-tabby-loaf-v3'
studio.SCENE=bpy.context.scene;studio.CAT=col;studio.create_materials();studio.create_railing();studio.setup_lighting();cams=studio.setup_cameras()
for _,cam in cams:
 cam.data.ortho_scale=1.10
 if cam.data.type=='PERSP':cam.location*=1.15
for im in bpy.data.images:
 if im.has_data:im.pack()
bpy.context.scene['cat_revision']='supplied-tabby-loaf-v3'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'supplied_tabby_loaf.blend'))
for name,cam in cams:
 bpy.context.scene.camera=cam;bpy.context.scene.render.filepath=str(REVIEW/(name+'.png'));bpy.ops.render.render(write_still=True)
bpy.context.scene.camera=cams[0][1];bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'supplied_tabby_loaf.blend'))
print('SUPPLIED_LOAF_SAVED',len(obj.data.vertices),len(obj.data.polygons),flush=True)
