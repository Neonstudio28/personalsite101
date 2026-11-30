import bpy,json
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/Users/harshit/Downloads/cat-in-motion-3d-model-free/source/Meshy_AI_Tabby_in_Motion_0729163902_texture.glb')
obj=next(o for o in bpy.context.scene.objects if o.type=='MESH')
print('CAT_BOUNDS',list(obj.dimensions),flush=True)
pts=[obj.matrix_world@Vector(v) for v in obj.bound_box]
center=sum(pts,Vector())/8
size=max(obj.dimensions)
scene=bpy.context.scene
scene.render.engine='CYCLES';scene.cycles.samples=16
scene.render.resolution_x=900;scene.render.resolution_y=700;scene.render.resolution_percentage=100
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.3,.3,.3,1)
for p in [(1,-2,3),(-2,1,2)]:
 data=bpy.data.lights.new('Area','AREA');data.energy=400*size*size;data.size=size*3
 light=bpy.data.objects.new('Area',data);scene.collection.objects.link(light);light.location=center+Vector(p)*size
 light.rotation_euler=(center-light.location).to_track_quat('-Z','Y').to_euler()
data=bpy.data.cameras.new('Inspection');data.type='ORTHO';data.ortho_scale=size*1.5
cam=bpy.data.objects.new('Inspection',data);scene.collection.objects.link(cam);scene.camera=cam
for name,p in [('hero',(1,-2,1)),('side',(0,-2,0)),('front',(2,0,0)),('top',(0,0,2))]:
 cam.location=center+Vector(p)*size*2;cam.rotation_euler=(center-cam.location).to_track_quat('-Z','Y').to_euler()
 scene.render.filepath=str(ROOT/'work'/('supplied_cat_'+name+'.png'));bpy.ops.render.render(write_still=True)
