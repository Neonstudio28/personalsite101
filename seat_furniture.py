"""Seat floating furniture: beanbags, table legs, floor lantern, cushion.

- Beanbags have a flat bottom cap ~14 cm above the rug: shift mesh verts so
  min-z meets the rug top (0.065). Cushion + sleepy eyes follow by the same dz.
- Table legs end 3.8 cm short: shift down so feet meet the rug (tops stay
  buried in the new apron).
- Floor lantern group hovers 2.8 cm: shift all its parts (incl. its light).
Saves v3 and re-exports the balcony-only web GLB. Stills follow.
"""
import bpy
import bmesh
import math
import json
import struct
import ast
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'balcony_output'
RUG_TOP = 0.065
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene
if scene.camera is None:
    cams = [o for o in scene.objects if o.type == 'CAMERA']
    scene.camera = cams[0] if cams else None
    print('CAM_GUARD', scene.camera.name if scene.camera else None, flush=True)

source = ast.parse((ROOT / 'build_balcony.py').read_text())
exec(compile(ast.Module(
    body=[n for n in source.body if isinstance(n, ast.FunctionDef)
          and n.name in {'mesh'}],
    type_ignores=[]), 'balcony_helpers', 'exec'))


def getcol(prefix):
    return next(c for c in bpy.data.collections if c.name.startswith(prefix))


for bean_name in ('Indigo linen beanbag', 'Terracotta linen beanbag'):
    bean = bpy.data.objects.get(bean_name)
    if bean is None:
        continue
    minz = min(v.co.z for v in bean.data.vertices)
    dz = RUG_TOP - minz
    for v in bean.data.vertices:
        v.co.z += dz
    print('SEATED', bean_name, round(dz, 4), flush=True)
    if bean_name.startswith('Indigo'):
        for o in scene.objects:
            if o.name.startswith(('Small cream cushion', 'Sleepy cushion eyes')):
                o.location.z += dz

for o in scene.objects:
    if o.name.startswith('Splayed table leg'):
        o.location.z -= 0.038
    elif o.name.startswith('Floor lantern'):
        o.location.z -= 0.028
print('LEGS_LANTERN_SEATED', flush=True)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))

# Identical balcony-only web export as previous passes.
WEB_SKIP_COLS = ('08', '09', '10')
WEB_SKIP_NAMES = ('Sunset sky | supplied image', 'Street nine point six metres below',
                  'Apartment facade below')
WEB_SKIP_PREFIXES = ('Lower-floor ',)
web_skip = set(WEB_SKIP_NAMES)
for _cp in WEB_SKIP_COLS:
    for _o in getcol(_cp).objects:
        web_skip.add(_o.name)
deps = bpy.context.evaluated_depsgraph_get()
groups = {}
original_objects = list(scene.objects)
for o in original_objects:
    if o.name in web_skip or o.name.startswith(WEB_SKIP_PREFIXES):
        continue
    if o.type not in {'MESH', 'FONT', 'CURVE'}:
        continue
    evaluated = o.evaluated_get(deps)
    me = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=deps)
    me.calc_loop_triangles()
    uv = me.uv_layers.active
    for tri in me.loop_triangles:
        m = me.materials[tri.material_index] if len(me.materials) > tri.material_index else None
        key = (m.name if m else 'default')
        g = groups.setdefault(key, {'mat': m, 'verts': [], 'faces': [], 'uv': []})
        off = len(g['verts'])
        for vi, li in zip(tri.vertices, tri.loops):
            g['verts'].append(o.matrix_world @ me.vertices[vi].co)
            if uv:
                g['uv'].append(tuple(uv.data[li].uv))
            else:
                co = me.vertices[vi].co
                axis = max(range(3), key=lambda a: abs(tri.normal[a]))
                axes = [a for a in range(3) if a != axis]
                g['uv'].append((co[axes[0]] + 0.5, co[axes[1]] + 0.5))
        g['faces'].append((off, off + 1, off + 2))
    bpy.data.meshes.remove(me)
COL = bpy.data.collections.new('WEB | material-batched static meshes')
scene.collection.children.link(COL)
for key, g in groups.items():
    o = mesh('WEB | ' + key, g['verts'], g['faces'], g['mat'])
    uv = o.data.uv_layers.new(name='UVMap')
    for li in range(len(uv.data)):
        uv.data[li].uv = g['uv'][o.data.loops[li].vertex_index]
for o in original_objects:
    if o.type == 'CAMERA' or o.name in web_skip or o.name.startswith(WEB_SKIP_PREFIXES):
        continue
    bpy.data.objects.remove(o, do_unlink=True)
tints = {}
for m in bpy.data.materials:
    if not m.use_nodes:
        continue
    if m.name == 'Soft steam':
        m.node_tree.nodes.clear()
        bs = m.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
        out = m.node_tree.nodes.new('ShaderNodeOutputMaterial')
        bs.inputs['Base Color'].default_value = (0.8, 0.85, 0.9, 1)
        bs.inputs['Alpha'].default_value = 0.16
        m.node_tree.links.new(bs.outputs[0], out.inputs[0])
        m.surface_render_method = 'DITHERED'
    imgs = [n for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    bs = m.node_tree.nodes.get('Principled BSDF')
    if not imgs or not bs:
        continue
    img = imgs[0].image
    for node in list(m.node_tree.nodes):
        if node.type not in {'OUTPUT_MATERIAL', 'BSDF_PRINCIPLED'}:
            m.node_tree.nodes.remove(node)
    tex = m.node_tree.nodes.new('ShaderNodeTexImage')
    tex.image = img
    m.node_tree.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
    if m.name == 'User supplied sunset sky':
        m.node_tree.links.new(tex.outputs['Color'], bs.inputs['Emission Color'])
    else:
        tints[m.name] = list(m.diffuse_color)
scene.render.image_settings.quality = 95
target = OUT / 'cozy_tokyo_balcony_web.glb'
for o in list(scene.objects):
    if o.name in web_skip or o.name.startswith(WEB_SKIP_PREFIXES):
        for c in list(o.users_collection):
            c.objects.unlink(o)
bpy.ops.export_scene.gltf(filepath=str(target), export_format='GLB', export_image_format='JPEG',
                           export_jpeg_quality=95, export_cameras=True, export_lights=False,
                           export_extras=False, export_draco_mesh_compression_enable=True,
                           export_draco_mesh_compression_level=4)
raw = target.read_bytes()
jlen, jtype = struct.unpack_from('<II', raw, 12)
doc = json.loads(raw[20:20 + jlen])
binary_chunks = raw[20 + jlen:]
for m in doc.get('materials', []):
    if m.get('name') in tints:
        m.setdefault('pbrMetallicRoughness', {})['baseColorFactor'] = tints[m['name']]
    if m.get('name') == 'User supplied sunset sky':
        m.setdefault('extensions', {})['KHR_materials_unlit'] = {}
        used = doc.setdefault('extensionsUsed', [])
        if 'KHR_materials_unlit' not in used:
            used.append('KHR_materials_unlit')
payload = json.dumps(doc, separators=(',', ':')).encode()
payload += b' ' * ((-len(payload)) % 4)
target.write_bytes(struct.pack('<III', 0x46546c67, 2, 20 + len(payload) + len(binary_chunks))
                   + struct.pack('<II', len(payload), 0x4e4f534a) + payload + binary_chunks)
report = {'source_objects': len(original_objects),
          'revised_authoring_objects': len(original_objects),
          'web_meshes': len(groups),
          'web_triangles': sum(len(g['faces']) for g in groups.values()),
          'glb_bytes': target.stat().st_size, 'image_count': len(doc.get('images', [])),
          'extensions': doc.get('extensionsUsed', []),
          'note': 'Seated furniture (beanbags/legs/lantern); balcony-only GLB.'}
(OUT / 'web_asset_report.json').write_text(json.dumps(report, indent=2))
print('WEB_REPORT', json.dumps(report), flush=True)
