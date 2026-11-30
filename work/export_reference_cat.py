"""Export the reviewed Blender balcony and carry its exact cat into the railway scene."""
import bpy, json, struct, hashlib
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'balcony_output'
source=OUT/'cozy_tokyo_balcony_reference_cat.blend'
bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
assert scene.get('cat_revision')=='reference-cat-v5'
skip=set()
for col in scene.collection.children:
    if col.name.startswith(('08 •','09 •','10 •')):skip.update(o.as_pointer() for o in col.all_objects)
deps=bpy.context.evaluated_depsgraph_get();deps.update();groups={}
for obj in scene.objects:
    if obj.as_pointer() in skip or obj.name.startswith(('Sunset sky |','Street nine point','Apartment facade below','Lower-floor ')):continue
    if obj.type not in {'MESH','CURVE','FONT'}:continue
    evaluated=obj.evaluated_get(deps)
    me=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=deps)
    me.calc_loop_triangles();uv=me.uv_layers.active
    normal_matrix=obj.matrix_world.to_3x3().inverted().transposed()
    for tri in me.loop_triangles:
        mat=me.materials[tri.material_index] if len(me.materials)>tri.material_index else None
        key=mat.name if mat else 'default'
        g=groups.setdefault(key,{'material':mat,'vertices':[],'faces':[],'uv':[],'normals':[]})
        offset=len(g['vertices'])
        for vi,li in zip(tri.vertices,tri.loops):
            v=me.vertices[vi].co
            g['vertices'].append(obj.matrix_world@v)
            g['normals'].append((normal_matrix@me.corner_normals[li].vector).normalized())
            if uv:g['uv'].append(tuple(uv.data[li].uv))
            else:
                axis=max(range(3),key=lambda i:abs(tri.normal[i]));axes=[i for i in range(3) if i!=axis]
                g['uv'].append((v[axes[0]]+.5,v[axes[1]]+.5))
        g['faces'].append((offset,offset+1,offset+2))
    bpy.data.meshes.remove(me)
web=bpy.data.scenes.new('WEB | balcony with reference cat');bpy.context.window.scene=web
for name,g in groups.items():
    me=bpy.data.meshes.new(name);me.from_pydata(g['vertices'],[],g['faces']);me.update()
    if g['material']:me.materials.append(g['material'])
    uv=me.uv_layers.new(name='UVMap')
    for li in range(len(uv.data)):uv.data[li].uv=g['uv'][me.loops[li].vertex_index]
    for face in me.polygons:face.use_smooth=True
    me.normals_split_custom_set(g['normals'])
    obj=bpy.data.objects.new('WEB | '+name,me);web.collection.objects.link(obj)
    if name.startswith('Reference cat |'):obj['cat_revision']='reference-cat-v5'
# Match the existing export's texture/color factors; authoring shaders remain
# untouched on disk. No imported sky or city enters the balcony-only GLB.
tints={}
for mat in {g['material'] for g in groups.values() if g['material']}:
    if not mat.use_nodes:continue
    bs=mat.node_tree.nodes.get('Principled BSDF')
    if mat.name=='Soft steam':
        mat.node_tree.nodes.clear();bs=mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled');out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
        bs.inputs['Base Color'].default_value=(.8,.85,.9,1);bs.inputs['Alpha'].default_value=.16
        mat.node_tree.links.new(bs.outputs[0],out.inputs[0]);mat.surface_render_method='DITHERED'
    imgs=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    if not imgs or not bs:continue
    img=imgs[0].image
    for node in list(mat.node_tree.nodes):
        if node.type not in {'OUTPUT_MATERIAL','BSDF_PRINCIPLED'}:mat.node_tree.nodes.remove(node)
    tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=img
    mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    tints[mat.name]=list(mat.diffuse_color)
target=OUT/'cozy_tokyo_balcony_reference_cat_web.glb'
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',use_active_scene=True,export_image_format='JPEG',export_jpeg_quality=95,export_cameras=False,export_lights=False,export_animations=False,export_extras=True,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=4)
raw=target.read_bytes();jlen=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jlen]);binary=raw[20+jlen:]
for mat in doc.get('materials',[]):
    if mat.get('name') in tints:mat.setdefault('pbrMetallicRoughness',{})['baseColorFactor']=tints[mat['name']]
doc['asset']['extras']={'cat_revision':'reference-cat-v5','source_blend':source.name,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'reference_images':json.loads((OUT/'reference_cat_report.json').read_text())['reference_images']}
payload=json.dumps(doc,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4)
target.write_bytes(struct.pack('<III',0x46546c67,2,20+len(payload)+len(binary))+struct.pack('<II',len(payload),0x4e4f534a)+payload+binary)
report={'asset':target.name,'bytes':target.stat().st_size,'mesh_batches':len(groups),'triangles':sum(len(g['faces']) for g in groups.values()),'cat_triangles':sum(len(g['faces']) for n,g in groups.items() if n.startswith('Reference cat |')),'source_sha256':doc['asset']['extras']['source_sha256']}

# Update the combined authoring scene by appending this same reviewed collection.
# Retain the original combined source because the railway GLB fingerprints it.
bpy.ops.wm.open_mainfile(filepath=str(OUT/'balcony_with_living_railway.blend'))
scene=bpy.context.scene
rail=next(c for c in scene.collection.children if c.name.startswith('13 •'))
def railway_signature():
    rows=[]
    for frame in (34,900,1660,2900):
        scene.frame_set(frame);deps=bpy.context.evaluated_depsgraph_get();deps.update()
        rows.append([(o.name,[round(v,6) for row in o.evaluated_get(deps).matrix_world for v in row]) for o in sorted(rail.all_objects,key=lambda x:x.name)])
    return hashlib.sha256(json.dumps(rows).encode()).hexdigest()
before=railway_signature()
oldcat=next(c for c in scene.collection.children if c.name.startswith('05 • CAT'))
scene.collection.children.unlink(oldcat)
with bpy.data.libraries.load(str(source),link=False) as (a,b):
    b.collections=[name for name in a.collections if name.startswith('05 • CAT')]
assert len(b.collections)==1
newcat=b.collections[0];scene.collection.children.link(newcat)
after=railway_signature();assert before==after
scene.frame_set(34);scene['cat_revision']='reference-cat-v5';scene['Source balcony cat']=str(source)
combined=OUT/'balcony_with_living_railway_reference_cat.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(combined))
report.update({'combined_blend':combined.name,'railway_pose_digest_before':before,'railway_pose_digest_after':after,'railway_poses_unchanged':before==after,'combined_cat_parts':len(newcat.objects)})
(OUT/'reference_cat_web_report.json').write_text(json.dumps(report,indent=2))
print('REFERENCE_CAT_EXPORTED',json.dumps(report),flush=True)
