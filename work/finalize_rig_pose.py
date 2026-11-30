import bpy,math
from mathutils import Vector,Quaternion
from pathlib import Path
out=Path(__file__).resolve().parents[1]/'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(out/'supplied_tabby_rigged.blend'))
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
for side in ['near','far']:
 name='rear_'+side;axis=rig.data.bones[name].matrix_local.to_3x3().inverted()@Vector((0,1,0))
 rig.pose.bones[name].rotation_quaternion=Quaternion(axis,math.radians(100 if side=='near' else 40))
 if side=='far':rig.pose.bones[name].location=rig.data.bones[name].matrix_local.to_3x3().inverted()@Vector((0,0,.025))
for i,deg in enumerate((-32,-24,-18,-12)):
 name='tail_'+str(i);axis=rig.data.bones[name].matrix_local.to_3x3().inverted()@Vector((0,1,0))
 rig.pose.bones[name].rotation_quaternion=Quaternion(axis,math.radians(deg))
bpy.context.scene.cycles.samples=8
bpy.context.scene.render.resolution_percentage=75
for cam in [o for o in bpy.context.scene.objects if o.type=='CAMERA']:
 bpy.context.scene.camera=cam;bpy.context.scene.render.filepath=str(out/'rigged_cat_review'/(cam.data.name+'.png'));bpy.ops.render.render(write_still=True)
bpy.context.scene.camera=bpy.data.objects['Camera | 01_hero']
bpy.ops.wm.save_as_mainfile(filepath=str(out/'supplied_tabby_rigged.blend'))
