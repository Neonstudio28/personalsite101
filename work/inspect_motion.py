import bpy, json
from pathlib import Path
root=Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
s=bpy.context.scene
city=next(c for c in s.collection.children if c.name.startswith('13 •'))
rows=[]
for o in city.all_objects:
 ad=o.animation_data
 if not ad: continue
 action=ad.action
 curves=[]
 if action:
  for layer in action.layers:
   for strip in layer.strips:
    for bag in strip.channelbags:
     for fc in bag.fcurves:
      curves.append({'path':fc.data_path,'index':fc.array_index,'keys':[[k.co.x,k.co.y,k.interpolation] for k in fc.keyframe_points]})
 rows.append({'name':o.name,'type':o.type,'parent':o.parent.name if o.parent else None,'location':list(o.location),'rotation':list(o.rotation_euler),'scale':list(o.scale),'matrix_parent_inverse':[list(r) for r in o.matrix_parent_inverse],'curves':curves,'drivers':[{'path':f.data_path,'index':f.array_index,'expression':f.driver.expression,'vars':len(f.driver.variables)} for f in ad.drivers]})
report={'scene':s.name,'objects':len(s.objects),'city_objects':len(city.all_objects),'animated_objects':rows,'cameras':[{'name':o.name,'position':list(o.location),'rotation':list(o.rotation_euler),'lens':o.data.lens} for o in s.objects if o.type=='CAMERA']}
(root/'work/source_motion.json').write_text(json.dumps(report,indent=2))
print('MOTION_REPORT',len(rows),flush=True)
