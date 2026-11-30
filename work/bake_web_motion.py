"""Bake the original Blender F-curves/drivers into the exported GLB.

No replacement geometry or recreated timetables: all values come from the saved
combined scene. Transform animation is sampled at the source frame rate.
"""
import bpy, json, math, struct, hashlib
from pathlib import Path
from mathutils import Matrix, Vector, Euler

ROOT=Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
PATH=ROOT/'balcony_output/railway_neighborhood_web.glb'
s=bpy.context.scene
s.frame_set(34)
bpy.context.view_layer.update()
raw=PATH.read_bytes()
json_size=struct.unpack_from('<I',raw,12)[0]
doc=json.loads(raw[20:20+json_size])
binary=bytearray(raw[28+json_size:])
doc['animations']=[]
source_nodes={n.get('extras',{}).get('original_name'):i for i,n in enumerate(doc['nodes']) if n.get('extras',{}).get('original_name')}
parents={child:i for i,n in enumerate(doc['nodes']) for child in n.get('children',[])}
C=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)))
CI=C.inverted()

def curves_for(o):
 ad=o.animation_data
 if not ad or not ad.action:return []
 action=ad.action
 result=[]
 for layer in action.layers:
  for strip in layer.strips:
   bag=strip.channelbag(ad.action_slot)
   if bag:result.extend(bag.fcurves)
 return result

def accessor(values,components):
 while len(binary)%4:binary.append(0)
 offset=len(binary)
 flat=[v for row in values for v in row] if components>1 else values
 binary.extend(struct.pack('<'+'f'*len(flat),*flat))
 view=len(doc.setdefault('bufferViews',[]))
 doc['bufferViews'].append({'buffer':0,'byteOffset':offset,'byteLength':len(flat)*4})
 entry={'bufferView':view,'componentType':5126,'count':len(values),'type':{1:'SCALAR',3:'VEC3',4:'VEC4'}[components]}
 if components==1:entry.update(min=[min(values)],max=[max(values)])
 i=len(doc.setdefault('accessors',[]));doc['accessors'].append(entry)
 return i

clip={'name':'Original Blender timeline | three days','samplers':[],'channels':[]}
safe_math={name:getattr(math,name) for name in dir(math) if not name.startswith('_')}
safe_math.update(abs=abs,min=min,max=max)
sample_frames=list(range(0,4321))
shared_time=None
validation=[]

for name,idx in source_nodes.items():
 o=bpy.data.objects.get(name)
 if not o:raise RuntimeError('Missing original Blender object: '+name)
 fcurves=curves_for(o)
 drivers=list(o.animation_data.drivers) if o.animation_data else []
 if not fcurves and not drivers:continue
 assert all(not f.driver.variables for f in drivers),name
 channels={f.data_path for f in fcurves+drivers}
 assert channels <= {'location','rotation_euler','scale'}, (name,channels)
 parent_node=parents.get(idx)
 exported_parent=doc['nodes'][parent_node].get('extras',{}).get('original_name') if parent_node is not None else None
 parent_world=bpy.data.objects[exported_parent].matrix_world if exported_parent else Matrix.Identity(4)
 prefix=parent_world.inverted() @ o.matrix_world @ o.matrix_basis.inverted()
 base={'location':list(o.location),'rotation_euler':list(o.rotation_euler),'scale':list(o.scale)}
 compiled=[(d.data_path,d.array_index,compile(d.driver.expression,'<Blender driver>','eval')) for d in drivers]
 # Sparse authored F-curves stay sparse; driven values are baked at 24 fps.
 frames=sample_frames if drivers else sorted({0.,4320.,*[float(k.co.x) for f in fcurves for k in f.keyframe_points if 0<=k.co.x<=4320]})
 if drivers:
  if shared_time is None:shared_time=accessor([f/24 for f in sample_frames],1)
  time_accessor=shared_time
 else:time_accessor=accessor([f/24 for f in frames],1)
 translations=[];rotations=[];scales=[];last_q=None
 for frame in frames:
  values={k:v.copy() for k,v in base.items()}
  for fc in fcurves:values[fc.data_path][fc.array_index]=fc.evaluate(frame)
  for path,index,code in compiled:values[path][index]=eval(code,{'__builtins__':{},**safe_math},{'frame':frame})
  basis=Matrix.LocRotScale(Vector(values['location']),Euler(values['rotation_euler'],o.rotation_mode).to_quaternion(),Vector(values['scale']))
  matrix=C @ prefix @ basis @ CI
  pos,quat,scale=matrix.decompose()
  if last_q is not None and quat.dot(last_q)<0:quat.negate()
  last_q=quat.copy()
  translations.append(list(pos));rotations.append([quat.x,quat.y,quat.z,quat.w]);scales.append(list(scale))
 for path,values,components in [('translation',translations,3),('rotation',rotations,4),('scale',scales,3)]:
  if all(max(abs(a-b) for a,b in zip(values[0],v))<1e-6 for v in values[1:]):continue
  sampler=len(clip['samplers'])
  clip['samplers'].append({'input':time_accessor,'output':accessor(values,components),'interpolation':'STEP' if 'crossing gate' in name else 'LINEAR'})
  clip['channels'].append({'sampler':sampler,'target':{'node':idx,'path':path}})
 validation.append({'source_object':name,'samples':len(frames),'channels':sorted(channels)})

# The suspended wires keep their exact Blender curve geometry. Export the
# source driver displacement for each tube vertex as a two-basis sine wave.
# The viewer applies this small deformation to these original meshes only.
for name,idx in source_nodes.items():
 o=bpy.data.objects[name]
 if o.type!='CURVE' or not o.data.animation_data:continue
 drivers=o.data.animation_data.drivers
 if not drivers:continue
 points=list(o.data.splines[0].points)
 waves=[]
 for j,p in enumerate(points):
  fc=next((d for d in drivers if d.data_path==f'splines[0].points[{j}].co'),None)
  if fc:
   code=compile(fc.driver.expression,'<Blender cable driver>','eval')
   def value(frame):return eval(code,{'__builtins__':{},**safe_math},{'frame':frame})
   rest=(value(0)+value(math.pi/.035))/2
   a=value(math.pi/(2*.035))-rest
   b=value(0)-rest
   waves.append([p.co.x,a,b])
  else:waves.append([p.co.x,0.,0.])
 doc['nodes'][idx]['extras']['blender_cable_wave']={'frequency':.035,'base_frame':34,'points':waves}

# Keep the authored lamp locations and material emission drivers as metadata.
city=next(c for c in s.collection.children if c.name.startswith('13 •'))
lights=[]
for o in city.all_objects:
 if o.type!='LIGHT':continue
 data=o.data
 pos=C@o.matrix_world.translation
 energy_driver=next((f for f in data.animation_data.drivers if f.data_path=='energy'),None) if data.animation_data else None
 samples=[]
 if energy_driver:
  code=compile(energy_driver.driver.expression,'<Blender light driver>','eval')
  samples=[eval(code,{'__builtins__':{},**safe_math},{'frame':f}) for f in range(4321)]
 lights.append({'name':o.name,'type':data.type,'position':list(pos),'color':list(data.color),'energy':data.energy,'samples':samples})
emissions=[]
for i,material in enumerate(doc.get('materials',[])):
 original=bpy.data.materials.get(material.get('name',''))
 if not original or not original.use_nodes:continue
 ad=original.node_tree.animation_data
 if not ad:continue
 for driver in ad.drivers:
  if 'default_value' not in driver.data_path:continue
  code=compile(driver.driver.expression,'<Blender material driver>','eval')
  emissions.append({'material_index':i,'samples':[eval(code,{'__builtins__':{},**safe_math},{'frame':f}) for f in range(4321)]})

doc['animations'].append(clip)
doc.setdefault('asset',{}).setdefault('extras',{}).update({'source_blend':'balcony_with_living_railway.blend','source_sha256':hashlib.sha256((ROOT/'balcony_output/balcony_with_living_railway.blend').read_bytes()).hexdigest(),'source_scene':s.name,'geometry':'Evaluated original Blender collection; material batching only; no recreated objects','frames':[1,4320],'fps':24,'animated_objects':len(validation)})
doc['scenes'][doc.get('scene',0)].setdefault('extras',{}).update({'blender_lights':lights,'blender_emissions':emissions,'timeline_markers':[{'name':m.name,'frame':m.frame} for m in s.timeline_markers]})
doc['buffers'][0]['byteLength']=len(binary)
j=json.dumps(doc,separators=(',',':')).encode()
j+=b' '*((-len(j))%4)
binary+=b'\0'*((-len(binary))%4)
payload=struct.pack('<4sII',b'glTF',2,28+len(j)+len(binary))+struct.pack('<I4s',len(j),b'JSON')+j+struct.pack('<I4s',len(binary),b'BIN\0')+binary
target=ROOT/'balcony_output/railway_neighborhood_animated.glb'
target.write_bytes(payload)
report={'source_blend':str(ROOT/'balcony_output/balcony_with_living_railway.blend'),'output':str(target),'bytes':len(payload),'animation_channels':len(clip['channels']),'original_animated_objects':len(validation),'cables':sum('blender_cable_wave' in n.get('extras',{}) for n in doc['nodes']),'lights':len(lights),'material_emissions':len(emissions),'objects':validation}
(ROOT/'balcony_output/railway_animation_report.json').write_text(json.dumps(report,indent=2))
print('ANIMATED_EXPORT',json.dumps({k:v for k,v in report.items() if k!='objects'}),flush=True)
