"""Place the NEW cat at real scale in both authoring scenes, then export the balcony."""
import bpy, json, struct, hashlib
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'balcony_output'
CAT_FILE=OUT/'sleeping_cat_rebuilt_v7.blend';OFFSET=Vector((.90,2.70,1.585))
REVISION='sleeping-cat-rebuilt-v7'

def install(source,target):
    bpy.ops.wm.open_mainfile(filepath=str(OUT/source));scene=bpy.context.scene
    oldcat=next(c for c in scene.collection.children if c.name.startswith('05 • CAT'))
    # Retire the old collection from this scene; never reshape its old meshes.
    scene.collection.children.unlink(oldcat)
    with bpy.data.libraries.load(str(CAT_FILE),link=False) as (a,b):
        b.collections=[name for name in a.collections if name=='01 | Compact sleeping reference cat']
    assert len(b.collections)==1
    cat=b.collections[0];cat.name='05 • CAT / rebuilt supported sleeping cat';scene.collection.children.link(cat)
    for obj in cat.objects:
        if obj.parent is None:obj.location+=OFFSET
    # Replace only the old top cap. Preserve posts, supports and their placement.
    oldrail=next(o for o in scene.objects if o.name.startswith('Broad cedar rail'))
    col=oldrail.users_collection[0];wood=oldrail.data.materials[0]
    length=oldrail.dimensions.x;center=Vector((oldrail.location.x,2.7,1.53))
    verts=[center+Vector((x*length/2,y*.12,z*.055)) for x,y,z in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
    me=bpy.data.meshes.new('Broad supporting cedar top rail');me.from_pydata(verts,[],[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)]);me.materials.append(wood);me.update()
    rail=bpy.data.objects.new('Broad cedar rail | supported cat perch 240mm',me);col.objects.link(rail)
    for c in list(oldrail.users_collection):
        if c in list(scene.collection.children):c.objects.unlink(oldrail)
    rail['top_surface_z']=1.585;rail['depth_m']=.24;rail['height_m']=.11
    uv=me.uv_layers.new(name='UVMap')
    for face in me.polygons:
        axis=max(range(3),key=lambda i:abs(face.normal[i]));axes=[i for i in range(3) if i!=axis]
        for li in face.loop_indices:
            p=me.vertices[me.loops[li].vertex_index].co;uv.data[li].uv=(p[axes[0]],p[axes[1]])
    scene['cat_revision']=REVISION;scene['cat_asset_source']=str(CAT_FILE);scene['cat_placement_m']=list(OFFSET)
    bpy.context.view_layer.update()
    for obj in cat.objects:
        if any(key in obj.name for key in ('compact bean torso','rear thigh','rear paw','folded front paw')):
            assert min((obj.matrix_world@v.co).z for v in obj.data.vertices)>=1.585-1e-6
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/target))
    return scene

def pose_digest(scene):
    rail=next(c for c in scene.collection.children if c.name.startswith('13 •'))
    data=[]
    for frame in (34,900,1660,2900):
        scene.frame_set(frame);deps=bpy.context.evaluated_depsgraph_get();deps.update()
        data.append([(o.name,[round(v,6) for row in o.evaluated_get(deps).matrix_world for v in row]) for o in sorted(rail.all_objects,key=lambda o:o.name)])
    scene.frame_set(34)
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()

def export_balcony(source,target_name='cozy_tokyo_balcony_rebuilt_cat_v7_web.glb'):
    bpy.ops.wm.open_mainfile(filepath=str(source));scene=bpy.context.scene
    skip=set()
    for c in scene.collection.children:
        if c.name.startswith(('08 •','09 •','10 •')):skip.update(o.as_pointer() for o in c.all_objects)
    deps=bpy.context.evaluated_depsgraph_get();deps.update();groups={}
    for obj in scene.objects:
        if obj.as_pointer() in skip or obj.name.startswith(('Sunset sky |','Street nine point','Apartment facade below','Lower-floor ')):continue
        if obj.type not in {'MESH','CURVE','FONT'}:continue
        me=bpy.data.meshes.new_from_object(obj.evaluated_get(deps),preserve_all_data_layers=True,depsgraph=deps);me.calc_loop_triangles();uv=me.uv_layers.active
        nm=obj.matrix_world.to_3x3().inverted().transposed()
        for tri in me.loop_triangles:
            mat=me.materials[tri.material_index] if len(me.materials)>tri.material_index else None
            key=mat.name if mat else 'default';g=groups.setdefault(key,{'material':mat,'vertices':[],'faces':[],'uv':[],'normals':[]});offset=len(g['vertices'])
            for vi,li in zip(tri.vertices,tri.loops):
                v=me.vertices[vi].co;g['vertices'].append(obj.matrix_world@v);g['normals'].append((nm@me.corner_normals[li].vector).normalized())
                if uv:g['uv'].append(tuple(uv.data[li].uv))
                else:
                    axis=max(range(3),key=lambda i:abs(tri.normal[i]));axes=[i for i in range(3) if i!=axis];g['uv'].append((v[axes[0]]+.5,v[axes[1]]+.5))
            g['faces'].append((offset,offset+1,offset+2))
        bpy.data.meshes.remove(me)
    web=bpy.data.scenes.new('WEB | rebuilt cat and balcony');bpy.context.window.scene=web
    for name,g in groups.items():
        me=bpy.data.meshes.new(name);me.from_pydata(g['vertices'],[],g['faces']);me.update()
        if g['material']:me.materials.append(g['material'])
        uv=me.uv_layers.new(name='UVMap')
        for li in range(len(uv.data)):uv.data[li].uv=g['uv'][me.loops[li].vertex_index]
        for face in me.polygons:face.use_smooth=True
        me.normals_split_custom_set(g['normals'])
        obj=bpy.data.objects.new('WEB | '+name,me);web.collection.objects.link(obj)
        if name.startswith(('Sleeping cat /','Sitting cat /','Supplied tabby /')):obj['cat_revision']=REVISION
    tints={}
    for mat in {g['material'] for g in groups.values() if g['material']}:
        if mat.name.startswith('Supplied tabby /'):continue
        if not mat.use_nodes:continue
        bs=mat.node_tree.nodes.get('Principled BSDF')
        if mat.name=='Soft steam':
            mat.node_tree.nodes.clear();bs=mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled');out=mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
            bs.inputs['Base Color'].default_value=(.8,.85,.9,1);bs.inputs['Alpha'].default_value=.16;mat.node_tree.links.new(bs.outputs[0],out.inputs[0]);mat.surface_render_method='DITHERED'
        images=[n for n in mat.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
        if not images or not bs:continue
        image=images[0].image
        for node in list(mat.node_tree.nodes):
            if node.type not in {'OUTPUT_MATERIAL','BSDF_PRINCIPLED'}:mat.node_tree.nodes.remove(node)
        tex=mat.node_tree.nodes.new('ShaderNodeTexImage');tex.image=image;mat.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color']);tints[mat.name]=list(mat.diffuse_color)
    target=OUT/target_name
    bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',use_active_scene=True,export_image_format='JPEG',export_jpeg_quality=95,export_cameras=False,export_lights=False,export_animations=False,export_extras=True,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=4)
    raw=target.read_bytes();jlen=struct.unpack_from('<I',raw,12)[0];doc=json.loads(raw[20:20+jlen]);binary=raw[20+jlen:]
    for mat in doc.get('materials',[]):
        if mat.get('name') in tints:mat.setdefault('pbrMetallicRoughness',{})['baseColorFactor']=tints[mat['name']]
    doc['asset']['extras']={'cat_revision':REVISION,'source_blend':source.name,'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'cat_source_blend':CAT_FILE.name,'cat_source_sha256':hashlib.sha256(CAT_FILE.read_bytes()).hexdigest(),'cat_placement_blender':list(OFFSET)}
    payload=json.dumps(doc,separators=(',',':')).encode();payload+=b' '*((-len(payload))%4)
    target.write_bytes(struct.pack('<III',0x46546c67,2,20+len(payload)+len(binary))+struct.pack('<II',len(payload),0x4e4f534a)+payload+binary)
    return {'asset':target.name,'bytes':target.stat().st_size,'mesh_batches':len(groups),'triangles':sum(len(g['faces']) for g in groups.values()),'cat_triangles':sum(len(g['faces']) for n,g in groups.items() if n.startswith(('Sleeping cat /','Sitting cat /','Supplied tabby /'))),'asset_extras':doc['asset']['extras']}

if __name__=='__main__':
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'balcony_with_living_railway.blend'))
    original_digest=pose_digest(bpy.context.scene)
    combined=install('balcony_with_living_railway.blend','balcony_with_living_railway_rebuilt_cat_v7.blend')
    new_digest=pose_digest(combined);assert original_digest==new_digest
    install('cozy_tokyo_balcony_v3.blend','cozy_tokyo_balcony_rebuilt_cat_v7.blend')
    report=export_balcony(OUT/'cozy_tokyo_balcony_rebuilt_cat_v7.blend')
    report.update({'railway_poses_unchanged':original_digest==new_digest,'railway_pose_digest':original_digest,'combined_blend':'balcony_with_living_railway_rebuilt_cat_v7.blend'})
    (OUT/'sleeping_cat_web_report_v7.json').write_text(json.dumps(report,indent=2))
    print('REBUILT_CAT_INTEGRATED',json.dumps(report),flush=True)
