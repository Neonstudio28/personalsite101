import bpy,json,math,os
from pathlib import Path
from mathutils import Matrix
ROOT=Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
bpy.ops.wm.open_mainfile(filepath=str(ROOT/'balcony_output/balcony_with_living_railway.blend'))
s=bpy.context.scene;s.frame_set(34);dg=bpy.context.evaluated_depsgraph_get();dg.update()
city=next(c for c in s.collection.children if c.name.startswith('13 •'))
allowed={o.as_pointer() for o in city.all_objects};groups={};pivots={};cache={}

def kind(o):
 n=o.name
 if 'service | ten car train' in n:return 'train'
 if n.startswith('Walker '):return 'walker'
 if n.startswith('Car ') and o.type=='EMPTY':return 'car'
 if n.startswith('Walking leg pivot'):return 'leg'
 if n.startswith('Walking shoulder'):return 'arm'
 if n.startswith('Wind / slender'):return 'tree'
 if n.startswith('Wind / climbing'):return 'vine'
 if n.startswith('Wind / drifting'):return 'cloud'
 if n.startswith('Wind / street light'):return 'lamp'
 if n.startswith('Wind / suspended'):return 'cable'
 if n.startswith('Animated crossing gate'):return 'gate'
 return None

def findpivot(o):
 while o:
  if kind(o):return o
  o=o.parent
 return None

def ensurepivot(o):
 if not o:return None
 key=o.as_pointer()
 if key not in pivots:
  parent=findpivot(o.parent);ensurepivot(parent)
  meta={'motion_kind':kind(o),'original_name':o.name}
  if kind(o)=='train':meta['livery']=o.name.split(' ')[0]
  if kind(o) in ['walker','car']:meta['index']=int(o.name.split(' ')[1])-1
  if kind(o) in ['leg','arm']:
   par=findpivot(o.parent);meta['index']=int(par.name.split(' ')[1])-1;meta['side']=1 if o.location.x>0 else -1
  pivots[key]={'object':o,'matrix':o.matrix_world.copy(),'parent':parent.as_pointer() if parent else None,'meta':meta}
 return key

for inst in dg.object_instances:
 o=inst.object.original
 owner=inst.parent.original if inst.is_instance and inst.parent else o
 if owner.as_pointer() not in allowed:continue
 if o.type not in {'MESH','CURVE','FONT'}:continue
 p=findpivot(owner);pk=ensurepivot(p)
 ck=o.data.as_pointer() if o.type=='MESH' and not o.modifiers else o.as_pointer()
 if ck not in cache:
  me=inst.object.to_mesh();me.calc_loop_triangles()
  cache[ck]=([v.co.copy() for v in me.vertices],[(tuple(t.vertices),t.material_index) for t in me.loop_triangles],list(me.materials))
  inst.object.to_mesh_clear()
 vs,fs,mats=cache[ck]
 transform=(pivots[pk]['matrix'].inverted() if pk else Matrix.Identity(4)) @ inst.matrix_world
 transformed=[tuple(transform@v) for v in vs]
 bymat={}
 for face,mi in fs:bymat.setdefault(mi,[]).append(face)
 for mi,faces in bymat.items():
  m=mats[mi] if mi<len(mats) else None
  key=(pk,m.name if m else 'default')
  g=groups.setdefault(key,{'verts':[],'faces':[],'material':m})
  offset=len(g['verts']);g['verts'].extend(transformed);g['faces'].extend(tuple(offset+v for v in f) for f in faces)
print('BATCHED',len(groups),'pivots',len(pivots),flush=True)
web=bpy.data.scenes.new('WEB | living neighborhood');bpy.context.window.scene=web
pivot_objects={}
for key,p in pivots.items():
 o=bpy.data.objects.new(p['object'].name,None);web.collection.objects.link(o);pivot_objects[key]=o
 for k,v in p['meta'].items():o[k]=v
for key,p in pivots.items():
 o=pivot_objects[key]
 if p['parent']:
  o.parent=pivot_objects[p['parent']];o.matrix_basis=pivots[p['parent']]['matrix'].inverted()@p['matrix']
 else:o.matrix_world=p['matrix']
for (pk,mname),g in groups.items():
 me=bpy.data.meshes.new('Batched '+mname);me.from_pydata(g['verts'],[],g['faces']);me.update()
 if g['material']:me.materials.append(g['material'])
 o=bpy.data.objects.new('Railway '+mname,me);web.collection.objects.link(o)
 if pk:o.parent=pivot_objects[pk]
path=ROOT/'balcony_output/railway_neighborhood_web.glb'
bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_active_scene=True,export_animations=False,export_cameras=False,export_lights=False,export_extras=True,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=5)
report={'mesh_batches':len(groups),'animated_pivots':len(pivots),'triangles':sum(len(g['faces']) for g in groups.values()),'bytes':path.stat().st_size,'placement_blender':[0,28,-9.6],'timeline_frames':4320,'fps':24,'motion_kinds':{k:sum(p['meta']['motion_kind']==k for p in pivots.values()) for k in set(p['meta']['motion_kind'] for p in pivots.values())}}
(ROOT/'balcony_output/railway_web_report.json').write_text(json.dumps(report,indent=2));print('EXPORTED',json.dumps(report),flush=True)
