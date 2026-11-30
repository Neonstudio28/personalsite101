"""Rebuild the supplied tabby's lower silhouette into a supported loaf.

Preserves the supplied head, back and tabby material. Removes the walking
limb extensions, closes the lower torso with a rounded, flattened belly,
and transfers the source UVs onto a unified editable surface.
"""
import bpy, bmesh, sys, math
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'work'))
import rebuild_sleeping_cat as studio
OUT=ROOT/'balcony_output'; REVIEW=OUT/'loaf_v4_review'
REVIEW.mkdir(exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath='/Users/harshit/Downloads/cat-in-motion-3d-model-free/source/Meshy_AI_Tabby_in_Motion_0729163902_texture.glb')
cat=next(o for o in bpy.context.scene.objects if o.type=='MESH')
for v in cat.data.vertices:
    p=cat.matrix_world@v.co
    x=p.y*.4
    # Compact the body while preserving the head's recognizable proportions.
    x=x*.86
    v.co=(x,-p.x*.4,p.z*.36+.043)
cat.matrix_world.identity()
source=cat.copy();source.data=cat.data.copy()
bpy.context.scene.collection.objects.link(source)
source.name='SOURCE | undeformed surface for tabby UV transfer'
source.hide_render=True;source.hide_set(True)
bm=bmesh.new();bm.from_mesh(cat.data)
for co,no in [((0,0,.027),(0,0,-1)),((.211,0,0),(1,0,0))]:
    result=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.00001,plane_co=co,plane_no=no,clear_outer=True)
    edges=[e for e in result['geom_cut'] if isinstance(e,bmesh.types.BMEdge) and e.is_boundary]
    if edges:bmesh.ops.holes_fill(bm,edges=edges,sides=0)
bm.to_mesh(cat.data);bm.free()

# A deliberately modeled lower torso: broad chest, waist, rounded haunch.
# The flattened lower arcs establish real contact across the whole loaf.
sections=[(-.183,.004,.053),(-.169,.050,.075),(-.143,.085,.102),(-.10,.104,.109),(-.04,.106,.112),(.025,.110,.115),(.085,.113,.117),(.14,.101,.108),(.182,.081,.091),(.210,.047,.066),(.221,.006,.036)]
verts=[];faces=[];N=32
for x,width,height in sections:
    for j in range(N):
        a=2*math.pi*j/N
        y=width*math.cos(a)
        z=max(0,.036+height*.72*math.sin(a))
        verts.append((x,y,z))
for i in range(len(sections)-1):
    for j in range(N):
        a=i*N+j;b=i*N+(j+1)%N
        faces.append((a,b,b+N,a+N))
faces.extend([tuple(reversed(range(N))),tuple((len(sections)-1)*N+j for j in range(N))])
mesh=bpy.data.meshes.new('Rounded supported lower torso');mesh.from_pydata(verts,[],faces);mesh.update()
belly=bpy.data.objects.new('Temporary lower torso union',mesh);bpy.context.scene.collection.objects.link(belly)
bpy.ops.object.select_all(action='DESELECT');cat.hide_set(False);cat.select_set(True);belly.select_set(True)
bpy.context.view_layer.objects.active=cat;bpy.ops.object.join()
rem=cat.modifiers.new('Continuous loaf surface','REMESH');rem.mode='VOXEL';rem.voxel_size=.0018;rem.use_smooth_shade=True
bpy.ops.object.modifier_apply(modifier=rem.name)
# Only smooth the join and underside; keep the supplied face and back detail.
group=cat.vertex_groups.new(name='Lower torso blend')
for v in cat.data.vertices:
    w=max(0,min(1,(.11-v.co.z)/.05))
    if v.co.x>-.185 and w:group.add([v.index],w,'REPLACE')
smooth=cat.modifiers.new('Soft belly and tucked shoulders','SMOOTH');smooth.factor=1.3;smooth.iterations=12;smooth.vertex_group=group.name
bpy.ops.object.modifier_apply(modifier=smooth.name)
for v in cat.data.vertices:
    if v.co.z<.003:v.co.z=0
if not cat.data.uv_layers:cat.data.uv_layers.new(name='UVMap')
source.hide_set(False)
uv=cat.modifiers.new('Preserve supplied tabby markings','DATA_TRANSFER');uv.object=source;uv.use_loop_data=True;uv.data_types_loops={'UV'};uv.loop_mapping='POLYINTERP_NEAREST'
bpy.ops.object.modifier_apply(modifier=uv.name)
bpy.data.objects.remove(source,do_unlink=True)
cat.name='Cat | supplied tabby with fully tucked loaf silhouette'
fur=next(m for m in cat.data.materials if m)
cat.data.materials.clear();cat.data.materials.append(fur)
for p in cat.data.polygons:p.use_smooth=True;p.material_index=0
for m in cat.data.materials:
    m.name='Supplied tabby / original textures'
    bs=m.node_tree.nodes.get('Principled BSDF')
    if bs:bs.inputs['Emission Strength'].default_value=0
col=bpy.data.collections.new('01 | Compact sleeping reference cat');bpy.context.scene.collection.children.link(col)
for c in list(cat.users_collection):c.objects.unlink(cat)
col.objects.link(cat);col['revision']='supplied-tabby-loaf-v4'
studio.SCENE=bpy.context.scene;studio.CAT=col
studio.create_materials();studio.create_railing();studio.setup_lighting();cams=studio.setup_cameras()
for name,cam in cams:
    target=Vector((-.035,0,.070));cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=.84
    if name=='06_top':cam.location=(-.035,0,2.5);cam.rotation_euler=(0,0,0)
for im in bpy.data.images:
    if im.has_data:im.pack()
scene=bpy.context.scene;scene['cat_revision']='supplied-tabby-loaf-v4';scene.cycles.samples=24
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'supplied_tabby_loaf_v4.blend'))
for name,cam in cams:
    if name not in ('01_hero','02_left_side','06_top'):continue
    scene.camera=cam;scene.render.filepath=str(REVIEW/(name+'.png'));bpy.ops.render.render(write_still=True)
scene.camera=cams[0][1]
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'supplied_tabby_loaf_v4.blend'))
print('LOAF_V4_READY',len(cat.data.vertices),flush=True)
