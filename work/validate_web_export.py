"""Compare exported animation poses with the saved Blender scene."""
import bpy, json, struct, bisect, hashlib
from pathlib import Path
from mathutils import Matrix, Vector, Quaternion
ROOT=Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
raw=(ROOT/'balcony_output/railway_neighborhood_animated.glb').read_bytes()
size=struct.unpack_from('<I',raw,12)[0]
d=json.loads(raw[20:20+size]);binary=raw[28+size:]
cache={}
def values(index):
 if index not in cache:
  a=d['accessors'][index];view=d['bufferViews'][a['bufferView']]
  count={'SCALAR':1,'VEC3':3,'VEC4':4}[a['type']]
  flat=struct.unpack_from('<'+'f'*(a['count']*count),binary,view.get('byteOffset',0)+a.get('byteOffset',0))
  cache[index]=[flat[i:i+count] for i in range(0,len(flat),count)]
 return cache[index]
parent={child:i for i,n in enumerate(d['nodes']) for child in n.get('children',[])}
C=Matrix(((1,0,0,0),(0,0,1,0),(0,-1,0,0),(0,0,0,1)));CI=C.inverted()
def quat(v):return Quaternion((v[3],v[0],v[1],v[2]))
results=[]
for frame in [34,210,900,1310,1660,2300,2900,3300,3980]:
 bpy.context.scene.frame_set(frame);bpy.context.view_layer.update()
 dg=bpy.context.evaluated_depsgraph_get();dg.update()
 poses=[{'translation':n.get('translation',[0,0,0]),'rotation':n.get('rotation',[0,0,0,1]),'scale':n.get('scale',[1,1,1])} for n in d['nodes']]
 for animation in d['animations']:
  for channel in animation['channels']:
   sampler=animation['samplers'][channel['sampler']]
   times=[v[0] for v in values(sampler['input'])];out=values(sampler['output'])
   i=max(0,min(len(times)-1,bisect.bisect_right(times,frame/24)-1));j=min(len(times)-1,i+1)
   alpha=0 if j==i or sampler.get('interpolation')=='STEP' else max(0,min(1,(frame/24-times[i])/(times[j]-times[i])))
   path=channel['target']['path']
   if path=='rotation':
    q=quat(out[i]).slerp(quat(out[j]),alpha);v=[q.x,q.y,q.z,q.w]
   else:v=[a+(b-a)*alpha for a,b in zip(out[i],out[j])]
   poses[channel['target']['node']][path]=v
 matrices={}
 def world(i):
  if i not in matrices:
   p=poses[i];local=Matrix.LocRotScale(Vector(p['translation']),quat(p['rotation']),Vector(p['scale']))
   matrices[i]=(world(parent[i]) if i in parent else Matrix.Identity(4))@local
  return matrices[i]
 errors=[];trains=[];mismatches=[]
 for i,n in enumerate(d['nodes']):
  name=n.get('extras',{}).get('original_name')
  if not name:continue
  original=bpy.data.objects[name].evaluated_get(dg)
  expected=C@original.matrix_world@CI
  actual=world(i)
  error=max(abs(expected[r][c]-actual[r][c]) for r in range(4) for c in range(4))
  errors.append(error)
  if error>.001:mismatches.append({'name':name,'error':error,'expected':list(expected.translation),'actual':list(actual.translation)})
  if n['extras'].get('motion_kind')=='train':trains.append({'livery':n['extras']['livery'],'blender_x':expected.translation.x,'export_x':actual.translation.x})
 results.append({'frame':frame,'max_matrix_error':max(errors),'mismatches':mismatches,'trains':trains})
source_hash=hashlib.sha256((ROOT/'balcony_output/balcony_with_living_railway.blend').read_bytes()).hexdigest()
report={'source_sha256_matches':source_hash==d['asset']['extras']['source_sha256'],'checked_pivots':len(errors),'checks':results,'tolerance':.005,'passed':all(r['max_matrix_error']<.005 for r in results)}
(ROOT/'balcony_output/railway_web_validation.json').write_text(json.dumps(report,indent=2))
print('EXPORT_VALIDATION',json.dumps(report),flush=True)
assert report['passed'] and report['source_sha256_matches'],report
