"""Repair balcony contacts, add supplied sky/concrete, and export a lean GLB."""
import bpy, bmesh, math, random, json, struct, ast
from pathlib import Path
from mathutils import Vector

ROOT=Path(__file__).resolve().parent
OUT=ROOT/'balcony_output'; TEX=OUT/'textures'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'cozy_tokyo_balcony.blend'))
scene=bpy.context.scene
before=len(scene.objects)
# Reuse only the existing geometric helper definitions, never its scene setup.
source=ast.parse((ROOT/'build_balcony.py').read_text())
helpers={'put','material','box','ico','cyl','rod','mesh','tube','leaf','text','light','monstera_leaf','monstera_deliciosa','pot_details'}
exec(compile(ast.Module(body=[n for n in source.body if isinstance(n,ast.FunctionDef) and n.name in helpers],type_ignores=[]),'balcony_helpers','exec'))
def getcol(prefix): return next(c for c in bpy.data.collections if c.name.startswith(prefix))
def getmat(name): return bpy.data.materials[name]

# Remove unused deep city layers and buildings outside the balcony's neighborhood.
for o in list(getcol('08').objects):
    if o.location.y>33 or (abs(o.location.x)>23 and o.name!='Street nine point six metres below'):
        bpy.data.objects.remove(o,do_unlink=True)
for o in list(scene.objects):
    if o.name.startswith(('Endless dusk sky','Faceted high cloud')):
        bpy.data.objects.remove(o,do_unlink=True)

# Rebuild an anatomically coherent low-poly sleeping cat. Ear bases intersect head.
COL=getcol('05')
for o in list(COL.objects): bpy.data.objects.remove(o,do_unlink=True)
orange=getmat('Cat ginger'); ivory=getmat('Cat cream'); brown=getmat('Cat dark patches')
pink=getmat('Cat ear rose'); ink=getmat('Ink')
body=ico('Cat | resting torso',(1.05,2.70,1.785),(.54,.233,.211),orange,2)
body.data.materials.append(ivory); body.data.materials.append(brown)
body.data.update()
for p in body.data.polygons:
    c=p.center
    if c.z<-.23 or (c.x>.30 and c.y<-.25): p.material_index=1
    elif c.x>.20 and c.z>.35 and c.y>.1: p.material_index=2
ico('Cat | haunch',(1.32,2.71,1.75),(.265,.228,.178),orange,2)
ico('Cat | connected neck',(.67,2.67,1.79),(.25,.20,.22),ivory,2)
head=ico('Cat | rounded head',(.535,2.625,1.936),(.255,.220,.225),orange,2)
head.data.materials.append(ivory)
for p in head.data.polygons:
    if p.center.z<-.16: p.material_index=1
for p in head.data.polygons: p.use_smooth=False
# Chunky half-buried ears: ~60% of ear volume sits INSIDE the skull, so no
# daylight gap can appear at any viewing angle. Short + wide = cute loaf.
for x,tilt in [(.375,-.18),(.695,.18)]:
    ear=ico('Cat | attached ear',(x,2.640,2.065),(.098,.062,.112),orange,1)
    ear.rotation_euler=(.10,tilt,0)
    for p in ear.data.polygons: p.use_smooth=False
    inner=ico('Cat | inner ear',(x+tilt*.12,2.590,2.068),(.050,.022,.064),pink,1)
    inner.rotation_euler=(.10,tilt,0)
    for p in inner.data.polygons: p.use_smooth=False
for x in [.472,.580]: ico('Cat | muzzle cheek',(x,2.445,1.892),(.095,.058,.066),ivory,2)
# Rosy sleepy blush puffs make the loaf read cute even at balcony distance.
for x in [.352,.700]:
    blush=ico('Cat | sleepy blush',(x,2.505,1.900),(.045,.022,.030),pink,1)
    for p in blush.data.polygons: p.use_smooth=False
ico('Cat | small nose',(.526,2.398,1.928),(.032,.020,.022),pink,1)
for x in [.418,.634]:
    # Gentle downward-curved happy lids, thicker so they read at distance.
    tube('Cat | sleeping eyelid',[(x-.048,2.468,1.990),(x-.022,2.446,1.977),(x,2.440,1.973),(x+.022,2.446,1.977),(x+.048,2.468,1.990)],.0085,ink)
# Cute omega mouth: center dip with two outward curls.
tube('Cat | mouth',[(.498,2.404,1.902),(.512,2.398,1.894),(.526,2.399,1.904),(.540,2.398,1.894),(.554,2.404,1.902)],.004,brown)
for x,y in [(.585,2.545),(.84,2.545)]:
    ico('Cat | tucked foreleg',(x+.06,y+.045,1.704),(.18,.10,.105),ivory,2)
    ico('Cat | resting paw',(x,y,1.623),(.145,.098,.055),ivory,2)
    for dx in [-.036,.018]: rod('Cat | paw crease',(x+dx,y-.088,1.635),(x+dx,y-.084,1.614),.0028,brown)
for side in [-1,1]:
    rod('Cat | short whisker',(.526+side*.070,2.410,1.898),(.526+side*.135,2.398,1.908),.0018,ivory,4)
tail=[(1.45,2.70,1.78),(1.60,2.68,1.70),(1.66,2.60,1.53),(1.68,2.55,1.32),(1.70,2.53,1.11),(1.67,2.50,.94),(1.58,2.46,.90)]
for i in range(len(tail)-1):
    r=.054-i*.003
    rod('Cat | continuous tail',tail[i],tail[i+1],r,orange if i<4 else ivory,8)
    ico('Cat | tail joint',tail[i],(r,r,r),orange if i<4 else ivory,1)

# Support the planter at its existing base elevation with a shelf and brackets.
COL=getcol('01'); wood=getmat('CC0 walnut • Poly Haven'); metal=getmat('Charcoal painted steel')
box('Planter shelf | solid cedar support',(2.38,-.85,1.472),(.64,.50,.076),wood,.012)
for yy in [-1.035,-.665]:
    rod('Planter bracket | diagonal',(2.62,yy,1.10),(2.11,yy,1.43),.023,metal)
    rod('Planter bracket | shelf seat',(2.62,yy,1.43),(2.09,yy,1.43),.023,metal)

# Keep the indigo beanbag clear of furniture: tucked front-left, clear of both the
# shelf legs and the table legs (bbox-driven, idempotent).
COL=getcol('02')
_bean=bpy.data.objects.get('Indigo linen beanbag')
if _bean is not None:
    _vs=_bean.data.vertices
    _cx=sum(v.co.x for v in _vs)/len(_vs); _cy=sum(v.co.y for v in _vs)/len(_vs)
    _dx,_dy=-1.35-_cx,-0.85-_cy
    if abs(_dx)+abs(_dy)>.001:
        for v in _vs: v.co.x+=_dx; v.co.y+=_dy
        for o in list(COL.objects):
            if o.name.startswith(('Small cream cushion','Sleepy cushion eyes')):
                o.location.x+=_dx; o.location.y+=_dy
        print('BEANBAG_MOVED',round(_dx,3),round(_dy,3),flush=True)

# Big monstera deliciosa for the front-left corner (rebuilt each run).
COL=getcol('04')
for o in list(COL.objects):
    if o.name.startswith('Big monstera deliciosa'):
        bpy.data.objects.remove(o,do_unlink=True)
if 'Pebble grey' not in bpy.data.materials:
    material('Pebble grey',(.55,.53,.49),.9)
_leafmats=[getmat('Leaf tone '+str(i)) for i in range(5)]
monstera_deliciosa('Big monstera deliciosa',-2.05,-2.3,.08,_leafmats,getmat('Stems'),getmat('Earthenware'),getmat('Potting soil'),getmat('Charcoal painted steel'),getmat('Pebble grey'))

# Dress up plain terracotta pots: saucers, painted rim bands, soil mounds, pebbles.
_pebmat=getmat('Pebble grey')
for o in list(scene.objects):
    if o.type!='MESH' or not o.name.endswith(('faceted pot','deliciosa pot')):
        continue
    _root=o.name
    for _suf in (' faceted pot',' deliciosa pot'):
        _root=_root.removesuffix(_suf)
    if (_root+' pot saucer') in bpy.data.objects:
        continue
    _pot=o.dimensions.x/2
    _bot=o.location.z-o.dimensions.z/2
    _band=getmat('Ivory ceramics') if _pot<.2 else getmat('Charcoal painted steel')
    pot_details(_root+' pot',o.location.x,o.location.y,_bot,_pot,_band,getmat('Pebble grey'),getmat('Earthenware'),getmat('Potting soil'))
    print('POT_DETAILED',o.name,flush=True)

# UV coordinates are real, exportable coordinates, not generated box projections.
def box_uv(o,meters=False):
    if o.type!='MESH': return
    me=o.data; uv=me.uv_layers.active or me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        axis=max(range(3),key=lambda a:abs(poly.normal[a]))
        for li in poly.loop_indices:
            co=me.vertices[me.loops[li].vertex_index].co
            axes=[a for a in range(3) if a!=axis]
            uv.data[li].uv=(co[axes[0]]/(3 if meters else max(o.dimensions[axes[0]],.1))+.5,co[axes[1]]/(3 if meters else max(o.dimensions[axes[1]],.1))+.5)
concrete_image=bpy.data.images.load(str(TEX/'concrete.jpg'),check_existing=True)
for m in list(bpy.data.materials):
    if m.name.startswith('City facade') or m.name=='Balcony slab':
        m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF'); ns=m.node_tree.nodes; ls=m.node_tree.links
        tex=ns.new('ShaderNodeTexImage'); tex.image=concrete_image
        mix=ns.new('ShaderNodeMixRGB'); mix.blend_type='MULTIPLY'; mix.inputs[0].default_value=1
        m.diffuse_color=tuple(min(1.0,c*4.0) for c in m.diffuse_color[:3])+(1,)
        mix.inputs[2].default_value=m.diffuse_color
        ls.new(tex.outputs['Color'],mix.inputs[1]); ls.new(mix.outputs[0],bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value=.92
for o in scene.objects:
    if o.type=='MESH' and any(m and (m.name.startswith('City facade') or m.name=='Balcony slab') for m in o.data.materials): box_uv(o,True)

# Map only the sky portion of the supplied image. No painted building backdrop.
COL=getcol('11'); cam=scene.camera
skyimg=bpy.data.images.load(str(TEX/'user_sky.png'),check_existing=True)
sky=material('User supplied sunset sky',(1,1,1),emission=1)
n=sky.node_tree.nodes; l=sky.node_tree.links; bs=n.get('Principled BSDF')
tex=n.new('ShaderNodeTexImage'); tex.image=skyimg
l.new(tex.outputs['Color'],bs.inputs['Base Color']); l.new(tex.outputs['Color'],bs.inputs['Emission Color'])
bs.inputs['Emission Strength'].default_value=.8
direction=cam.rotation_euler.to_quaternion()@Vector((0,0,-1))
right=cam.rotation_euler.to_quaternion()@Vector((1,0,0))
up=cam.rotation_euler.to_quaternion()@Vector((0,1,0))
distance=155; center=cam.location+direction*distance
width=distance*cam.data.sensor_width/cam.data.lens*1.12; height=width*.8
verts=[center+right*x*width/2+up*y*height/2 for x,y in [(-1,-1),(1,-1),(-1,0),(1,0),(-1,1),(1,1)]]
skymesh=mesh('Sunset sky | supplied image',verts,[(0,1,3,2),(2,3,5,4)],sky)
uv=skymesh.data.uv_layers.new(name='UVMap')
for i,co in enumerate([(.16,.34),(.90,.34),(.90,.34),(.16,.34),(.16,.34),(.90,.34),(.90,.99),(.16,.99)]): uv.data[i].uv=co
skymesh.visible_shadow=False
light('Concrete facade dusk fill',(2,5,8),(.64,.62,1),3200,16,(0,20,0))
# HQ PASS (50MB budget allowed): light smoothing on LARGE soft volumes only.
# Face details (eyelids/mouth/whiskers/nose/inner-ear/blush) stay crisp flat.
HQ_SUBDIV_L1=('Cat | resting torso','Cat | haunch','Cat | connected neck','Cat | rounded head','Indigo linen beanbag','Terracotta linen beanbag','Small cream cushion','Twelve-sided walnut coffee table')
for o in scene.objects:
    if o.type!='MESH': continue
    if o.name in HQ_SUBDIV_L1 or o.name.startswith(('Indigo linen','Terracotta linen')):
        for p in o.data.polygons: p.use_smooth=True
        m=o.modifiers.new('HQ Subdiv','SUBSURF'); m.subdivision_type='CATMULL_CLARK'; m.levels=1; m.render_levels=1
scene.world.node_tree.nodes.get('Background').inputs[0].default_value=(.20,.14,.31,1)
scene['revision']='Attached cat ears; supported planter; CC0 concrete; user sky; web export.'
scene.render.resolution_percentage=100
scene.cycles.samples=256
scene.render.filepath=str(OUT/'cozy_tokyo_balcony_v2.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'cozy_tokyo_balcony_v2.blend'))
print('V2_SAVED',before,len(scene.objects),flush=True)
bpy.ops.render.render(write_still=True)
# Replace previous packed render in the Rendering workspace.
im=bpy.data.images.load(scene.render.filepath); im.pack()
for scr in bpy.data.screens:
    if 'Rendering' in scr.name:
        for a in scr.areas:
            if a.type=='IMAGE_EDITOR': a.spaces.active.image=im
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'cozy_tokyo_balcony_v2.blend'))

# Export a static website asset: merge evaluated geometry by material, preserving
# UVs and the authored camera. The authoring blend above remains fully editable.
# WEB MODEL IS BALCONY-ONLY: city, railway, Skytree, sky plane, street, and the
# under-balcony structure stay in the blend (for the Cycles still) but are left
# out of the GLB so the page never shows black silhouettes.
WEB_SKIP_COLS=('08','09','10')
WEB_SKIP_NAMES=('Sunset sky | supplied image','Street nine point six metres below','Apartment facade below')
WEB_SKIP_PREFIXES=('Lower-floor ',)
web_skip=set(WEB_SKIP_NAMES)
for _cp in WEB_SKIP_COLS:
    for _o in getcol(_cp).objects: web_skip.add(_o.name)
deps=bpy.context.evaluated_depsgraph_get()
groups={}; original_objects=list(scene.objects)
for o in original_objects:
    if o.name in web_skip or o.name.startswith(WEB_SKIP_PREFIXES): continue
    if o.type not in {'MESH','FONT','CURVE'}: continue
    evaluated=o.evaluated_get(deps)
    me=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=deps)
    me.calc_loop_triangles()
    uv=me.uv_layers.active
    for tri in me.loop_triangles:
        m=me.materials[tri.material_index] if len(me.materials)>tri.material_index else None
        key=(m.name if m else 'default')
        g=groups.setdefault(key,{'mat':m,'verts':[],'faces':[],'uv':[]})
        off=len(g['verts'])
        for vi,li in zip(tri.vertices,tri.loops):
            g['verts'].append(o.matrix_world@me.vertices[vi].co)
            if uv: g['uv'].append(tuple(uv.data[li].uv))
            else:
                co=me.vertices[vi].co; axis=max(range(3),key=lambda a:abs(tri.normal[a])); axes=[a for a in range(3) if a!=axis]
                g['uv'].append((co[axes[0]]+.5,co[axes[1]]+.5))
        g['faces'].append((off,off+1,off+2))
    bpy.data.meshes.remove(me)
COL=bpy.data.collections.new('WEB | material-batched static meshes'); scene.collection.children.link(COL)
for key,g in groups.items():
    o=mesh('WEB | '+key,g['verts'],g['faces'],g['mat'])
    uv=o.data.uv_layers.new(name='UVMap')
    for li in range(len(uv.data)): uv.data[li].uv=g['uv'][o.data.loops[li].vertex_index]
for o in original_objects:
    if o.type=='CAMERA' or o.name in web_skip or o.name.startswith(WEB_SKIP_PREFIXES): continue
    bpy.data.objects.remove(o,do_unlink=True)
# Standard glTF texture nodes; tint factors are applied explicitly in the GLB JSON.
tints={}
for m in bpy.data.materials:
    if not m.use_nodes: continue
    if m.name=='Soft steam':
        m.node_tree.nodes.clear()
        bs=m.node_tree.nodes.new('ShaderNodeBsdfPrincipled'); out=m.node_tree.nodes.new('ShaderNodeOutputMaterial')
        bs.inputs['Base Color'].default_value=(.8,.85,.9,1); bs.inputs['Alpha'].default_value=.16
        m.node_tree.links.new(bs.outputs[0],out.inputs[0])
        m.surface_render_method='DITHERED'
    imgs=[n for n in m.node_tree.nodes if n.type=='TEX_IMAGE' and n.image]
    bs=m.node_tree.nodes.get('Principled BSDF')
    if not imgs or not bs: continue
    img=imgs[0].image
    for node in list(m.node_tree.nodes):
        if node.type not in {'OUTPUT_MATERIAL','BSDF_PRINCIPLED'}: m.node_tree.nodes.remove(node)
    tex=m.node_tree.nodes.new('ShaderNodeTexImage'); tex.image=img
    m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
    if m.name=='User supplied sunset sky':
        m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Emission Color'])
    else: tints[m.name]=list(m.diffuse_color)
scene.render.image_settings.quality=95
target=OUT/'cozy_tokyo_balcony_web.glb'
# Unlink the skipped backdrop from the scene graph so the exporter (which walks
# the whole scene) cannot include it. Disk blend is unaffected (already saved).
for o in list(scene.objects):
    if o.name in web_skip or o.name.startswith(WEB_SKIP_PREFIXES):
        for c in list(o.users_collection): c.objects.unlink(o)
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',export_image_format='JPEG',export_jpeg_quality=95,export_cameras=True,export_lights=False,export_extras=False,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=4)
# glTF baseColorFactor multiplies the image, matching the authoring shader tint.
raw=target.read_bytes(); jlen,jtype=struct.unpack_from('<II',raw,12)
doc=json.loads(raw[20:20+jlen]); binary_chunks=raw[20+jlen:]
for m in doc.get('materials',[]):
    if m.get('name') in tints: m.setdefault('pbrMetallicRoughness',{})['baseColorFactor']=tints[m['name']]
    if m.get('name')=='User supplied sunset sky':
        m.setdefault('extensions',{})['KHR_materials_unlit']={}
        used=doc.setdefault('extensionsUsed',[])
        if 'KHR_materials_unlit' not in used: used.append('KHR_materials_unlit')
payload=json.dumps(doc,separators=(',',':')).encode(); payload+=b' '*((-len(payload))%4)
target.write_bytes(struct.pack('<III',0x46546c67,2,20+len(payload)+len(binary_chunks))+struct.pack('<II',len(payload),0x4e4f534a)+payload+binary_chunks)
report={'source_objects':before,'revised_authoring_objects':len(original_objects),'web_meshes':len(groups),'web_triangles':sum(len(g['faces']) for g in groups.values()),'glb_bytes':target.stat().st_size,'image_count':len(doc.get('images',[])),'extensions':doc.get('extensionsUsed',[]),'note':'Balcony-only GLB (city/rail/Skytree/sky/street left in blend, out of web model). Draco decoder needed. Sky is unlit.'}
(OUT/'web_asset_report.json').write_text(json.dumps(report,indent=2))
print('WEB_REPORT',json.dumps(report),flush=True)
