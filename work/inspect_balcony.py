import bpy,json
from mathutils import Vector
bpy.ops.wm.open_mainfile(filepath='/Users/harshit/Documents/ChatGPT/Blender MCp personal website/balcony_output/cozy_tokyo_balcony_v3.blend')
s=bpy.context.scene
out={'scene':s.name,'active_camera':s.camera.name if s.camera else None,'collections':{c.name:len(c.objects) for c in bpy.data.collections},'cameras':[],'key_objects':[]}
for o in s.objects:
 if o.type=='CAMERA':out['cameras'].append({'name':o.name,'location':list(o.location),'rotation':list(o.rotation_euler),'lens':o.data.lens})
 if any(t in o.name.lower() for t in ['floor','railing','street','sky','facade','beanbag','table','deck']):
  pts=[o.matrix_world@Vector(c) for c in o.bound_box]
  out['key_objects'].append({'name':o.name,'loc':list(o.location),'min':[min(p[i] for p in pts) for i in range(3)],'max':[max(p[i] for p in pts) for i in range(3)],'collections':[c.name for c in o.users_collection]})
open('/Users/harshit/Documents/ChatGPT/Blender MCp personal website/work/balcony_inspection.json','w').write(json.dumps(out,indent=2))
