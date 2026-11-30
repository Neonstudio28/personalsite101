import bpy,json
obj=next(o for o in bpy.context.scene.objects if o.name.startswith('Cat | original'))
me=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
bad={}
for v in me.vertices:
 p=obj.matrix_world@v.co
 if p.z<-.005:
  base=obj.data.vertices[v.index];g=max(base.groups,key=lambda g:g.weight)
  name=obj.vertex_groups[g.group].name
  r=bad.setdefault(name,{'count':0,'min':1,'source':[]});r['count']+=1
  if p.z<r['min']:r['min']=p.z;r['source']=list(base.co)
print('CONTACT',json.dumps(bad),flush=True)
