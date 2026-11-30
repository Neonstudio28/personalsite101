"""Calm corner plant: replace spiky hero blades with a broad-leaf canopy.

Opens cozy_tokyo_balcony_v3.blend, deletes 'Hero blade*' + 'Hero midrib*',
and grows proven broad detailed_leaf foliage along the 10 existing Lush
petioles (same deep-green mats, stone pot, juvenile, clover all kept).
Saves v3 and re-exports the balcony-only web GLB (identical merge routine).
Still renders run separately afterwards.
"""
import bpy
import bmesh
import math
import random
import json
import struct
import ast
from pathlib import Path
from mathutils import Vector, Quaternion, Matrix

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'balcony_output'
random.seed(31)
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene

bsource = ast.parse((ROOT / 'build_balcony.py').read_text())
exec(compile(ast.Module(
    body=[n for n in bsource.body if isinstance(n, ast.FunctionDef)
          and n.name in {'mesh'}],
    type_ignores=[]), 'balcony_helpers', 'exec'))
esource = ast.parse((ROOT / 'enhance_balcony_aaa.py').read_text())
exec(compile(ast.Module(
    body=[n for n in esource.body if isinstance(n, ast.FunctionDef)
          and n.name in {'detailed_leaf', 'flat', 'rod_ends'}],
    type_ignores=[]), 'aaa_helpers', 'exec'))


def getcol(prefix):
    return next(c for c in bpy.data.collections if c.name.startswith(prefix))


COL = getcol('04')
PX, PY = -2.05, -2.3

gone = 0
for o in list(scene.objects):
    if o.name.startswith(('Hero blade', 'Hero midrib')):
        bpy.data.objects.remove(o, do_unlink=True)
        gone += 1
print('HERO_REMOVED', gone, flush=True)

DEEP = bpy.data.materials.get('Monstera deep green')
SHADOW = bpy.data.materials.get('Monstera shadow green')
LEAFS = [m for m in (DEEP, SHADOW) if m is not None]
if not LEAFS:
    LEAFS = [bpy.data.materials['Leaf tone %d' % i] for i in range(5)]

axis = Vector((PX, PY, 0))
petioles = sorted((o for o in scene.objects if o.name.startswith('Lush petiole')),
                  key=lambda o: o.name)
for si, o in enumerate(petioles):
    a, b = rod_ends(o)
    sbase, stop = (a, b) if (a - axis).length < (b - axis).length else (b, a)
    span = stop - sbase
    if span.length < 1e-4:
        continue
    dn = span.normalized()
    for t in (0.45, 0.70):
        pos = sbase + span * t
        out = pos - axis
        out.z = 0
        if out.length < 0.05:
            out = Vector((math.cos(si * 2.4), math.sin(si * 2.4), 0))
        direct = (out.normalized() * 0.8 + Vector((0, 0, 0.6))).normalized()
        detailed_leaf('Calm leaf | %d-%d' % (si, int(t * 100)), pos, direct,
                      random.uniform(0.38, 0.52), random.uniform(0.16, 0.20),
                      LEAFS[(si + int(t * 10)) % len(LEAFS)],
                      roll=random.uniform(-0.7, 0.7))
    detailed_leaf('Calm bud | %d' % si, stop, dn,
                  random.uniform(0.22, 0.30), 0.11,
                  LEAFS[si % len(LEAFS)], arch=0.3, droop=0.05)
print('CALM_CANOPY', len(petioles), flush=True)

rib = bpy.data.materials.get('Monstera midrib')
if rib is not None and rib.users == 0:
    bpy.data.materials.remove(rib)
for me in [mm for mm in bpy.data.meshes if mm.users == 0]:
    bpy.data.meshes.remove(me)

bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
print('V3_SAVED', len(scene.objects), flush=True)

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
          'note': 'Calm corner plant: broad-leaf canopy, hero spikes removed.'}
(OUT / 'web_asset_report.json').write_text(json.dumps(report, indent=2))
print('WEB_REPORT', json.dumps(report), flush=True)
