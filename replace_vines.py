"""Pothos cascade: replace sparse diamond ivy with dense heart-leaf vines.

Opens cozy_tokyo_balcony_v3.blend, deletes 'Ivy trailing stem*' + 'AAA ivy*',
and grows 4 lush pothos falls (3 strands each + top spill cluster) from the
same pergola anchors, using broad heart-ish detailed leaves in existing leaf
materials. Saves v3, re-exports the balcony-only web GLB. Stills follow.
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
random.seed(41)
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene
if scene.camera is None:
    cams = [o for o in scene.objects if o.type == 'CAMERA']
    scene.camera = cams[0] if cams else None
    print('CAM_GUARD', scene.camera.name if scene.camera else None, flush=True)

bsource = ast.parse((ROOT / 'build_balcony.py').read_text())
exec(compile(ast.Module(
    body=[n for n in bsource.body if isinstance(n, ast.FunctionDef)
          and n.name in {'rod', 'cyl', 'tube', 'mesh'}],
    type_ignores=[]), 'balcony_helpers', 'exec'))
esource = ast.parse((ROOT / 'enhance_balcony_aaa.py').read_text())
exec(compile(ast.Module(
    body=[n for n in esource.body if isinstance(n, ast.FunctionDef)
          and n.name in {'detailed_leaf', 'flat'}],
    type_ignores=[]), 'aaa_helpers', 'exec'))


def getcol(prefix):
    return next(c for c in bpy.data.collections if c.name.startswith(prefix))


COL = getcol('04')
STEM = bpy.data.materials['Stems']
LEAFS = [bpy.data.materials['Leaf tone %d' % i] for i in range(5)]

gone = 0
for o in list(scene.objects):
    if o.name.startswith(('Ivy trailing stem', 'AAA ivy')):
        bpy.data.objects.remove(o, do_unlink=True)
        gone += 1
print('IVY_REMOVED', gone, flush=True)


def heart_leaf(name, pos, direct, size, mat):
    # Broad short blade reads heart-shaped at cascade scale.
    return detailed_leaf(name, pos, direct, size, size * random.uniform(0.68, 0.78),
                         mat, roll=random.uniform(-0.6, 0.6),
                         arch=0.28, droop=0.28, fold=0.6)


for vi, yy in enumerate([0.5, 1.7, 2.43, -0.7]):
    for s in range(3):
        x0 = -2.40 + (s - 1) * 0.07 + random.uniform(-0.02, 0.02)
        drift = random.uniform(-0.10, 0.10)
        pts = []
        for k in range(10):
            t = k / 9
            pts.append((x0 + drift * t + math.sin(t * 5 + vi + s) * 0.05,
                        yy + math.sin(t * 4 + s * 2) * 0.07,
                        3.49 - t * 2.34))
        tube('Pothos vine %d-%d' % (vi, s), pts, 0.007, STEM)
        for k in range(1, 10):
            pos = Vector(pts[k])
            side = 1 if (k + s) % 2 == 0 else -1
            direct = (Vector((side * random.uniform(0.7, 1.0),
                              random.uniform(-0.4, 0.4), -0.30))).normalized()
            heart_leaf('Pothos leaf %d-%d-%d' % (vi, s, k), pos, direct,
                       random.uniform(0.15, 0.22), random.choice(LEAFS))
            if k % 3 == 0:
                direct2 = (Vector((-side * 0.8, random.uniform(-0.4, 0.4), -0.25))).normalized()
                heart_leaf('Pothos pair %d-%d-%d' % (vi, s, k), pos, direct2,
                           random.uniform(0.13, 0.18), random.choice(LEAFS))
    # Spill cluster where the fall meets the beam.
    top = Vector((-2.40, yy, 3.38))
    for c in range(9):
        ang = c / 9 * math.pi * 2 + random.uniform(-0.2, 0.2)
        direct = Vector((math.cos(ang), math.sin(ang) * 0.7,
                         random.uniform(-0.2, 0.5))).normalized()
        heart_leaf('Pothos crown %d-%d' % (vi, c), top, direct,
                   random.uniform(0.12, 0.17), random.choice(LEAFS))
print('POTHOS_PLANTED', flush=True)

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
          'note': 'Dense pothos falls replace sparse ivy; balcony-only GLB.'}
(OUT / 'web_asset_report.json').write_text(json.dumps(report, indent=2))
print('WEB_REPORT', json.dumps(report), flush=True)
