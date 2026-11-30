"""Lush monstera replacement: swap the front-left deliciosa for a hero plant.

Opens cozy_tokyo_balcony_v3.blend, deletes 'Big monstera deliciosa*' +
'AAA deliciosa*' (pot, blades, petioles), and builds a lush rosette like the
reference: light-gray stone pot, ~10 big deeply-split deep-green blades on
long petioles + one juvenile heart leaf. Two new leaf materials reuse the AAA
vein texture. Existing clover in that pot is kept (soil height matched).
Saves v3 and re-exports the balcony-only web GLB (identical merge routine).
Render scripts (dusk/noon) run separately afterwards.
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
TEX = OUT / 'textures'
random.seed(21)
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene

bsource = ast.parse((ROOT / 'build_balcony.py').read_text())
exec(compile(ast.Module(
    body=[n for n in bsource.body if isinstance(n, ast.FunctionDef)
          and n.name in {'rod', 'cyl', 'ico', 'mesh'}],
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
PEB = bpy.data.materials['Pebble grey']
SOIL = bpy.data.materials['Potting soil']
IRON = bpy.data.materials['Charcoal painted steel']

# Remove the old corner plant (pot, blades, petioles, spike, saucer, pebbles).
gone = 0
for o in list(scene.objects):
    if o.name.startswith(('Big monstera deliciosa', 'AAA deliciosa', 'Lush ')):
        bpy.data.objects.remove(o, do_unlink=True)
        gone += 1
print('MONSTERA_REMOVED', gone, flush=True)

# Two deep-green hero materials on the AAA vein texture.
LEAF_IMG = bpy.data.images.get('AAA leaf veins')
if LEAF_IMG is None:
    LEAF_IMG = bpy.data.images.load(str(TEX / 'aaa_leaf.png'), check_existing=True)


def deep_green(name, tint):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*tint, 1)
    m.use_nodes = True
    ns = m.node_tree.nodes
    ls = m.node_tree.links
    bs = ns.get('Principled BSDF')
    coord = ns.new('ShaderNodeTexCoord')
    mapping = ns.new('ShaderNodeVectorMath')
    mapping.operation = 'SCALE'
    mapping.inputs[3].default_value = 3.0
    tex = ns.new('ShaderNodeTexImage')
    tex.image = LEAF_IMG
    tex.interpolation = 'Linear'
    tex.projection = 'BOX'
    tex.projection_blend = 0.12
    mix = ns.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = 0.9
    mix.inputs[1].default_value = (*tint, 1)
    ls.new(coord.outputs['Generated'], mapping.inputs[0])
    ls.new(mapping.outputs['Vector'], tex.inputs['Vector'])
    ls.new(tex.outputs['Color'], mix.inputs[2])
    ls.new(mix.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.32  # glossy hero leaves
    key = 'Subsurface' if 'Subsurface' in bs.inputs else (
        'Subsurface Weight' if 'Subsurface Weight' in bs.inputs else None)
    if key is not None:
        bs.inputs[key].default_value = 0.2
    return m


# Drop orphan mesh data FIRST (orphans still hold material users), then the
# orphaned hero materials, so .new() keeps clean names on re-runs.
for _me in [mm for mm in bpy.data.meshes if mm.users == 0]:
    bpy.data.meshes.remove(_me)
for _mn in ('Monstera deep green', 'Monstera shadow green'):
    _mm = bpy.data.materials.get(_mn)
    if _mm is not None and _mm.users == 0:
        bpy.data.materials.remove(_mm)

DEEP = deep_green('Monstera deep green', (0.085, 0.35, 0.125))
SHADOW = deep_green('Monstera shadow green', (0.055, 0.24, 0.085))


def lush_blade(name, top, angle, size, mat):
    """Hero fenestrated blade like the reference: broad heart silhouette,
    deep side splits reaching near the midrib, oval fenestration HOLES cut
    as real geometry (quads skipped inside hole ellipses), cupped section
    with a raised midrib, pointed drooping tip. Grid-stepped hole edges are
    part of the low-poly look. Same math family as monstera_leaf."""
    L = size
    W = size * 0.80
    nu, nv = 20, 10
    ca, sa = math.cos(angle), math.sin(angle)
    slits = {3: 0.30, 6: 0.50, 9: 0.50, 12: 0.35}
    # Small oval fenestration holes in (t, signed-s) space, mirrored both
    # sides. Kept between slit rows and clear of edges/midrib so cuts never
    # connect into spikes.
    holes = []
    for sgn in (-1, 1):
        holes += [(0.240, sgn * 0.58, 0.045, 0.075),
                  (0.395, sgn * 0.58, 0.045, 0.075),
                  (0.550, sgn * 0.58, 0.045, 0.075)]
    verts, faces = [], []
    for i in range(nu):
        t = i / (nu - 1)
        prof = math.sin(math.pi * min(1.0, 0.06 + 0.94 * t) ** 0.62) ** 0.6
        if t < 0.16:  # mild basal heart lobes
            prof *= 1.0 + (0.16 - t) * 0.6
        hw = max(0.004, W * 0.5 * prof)
        cx = top[0] + ca * L * t
        cy = top[1] + sa * L * t
        cz = top[2] - (t * t) * 0.34 * size + math.sin(t * math.pi) * 0.06 * size
        for j in range(nv):
            s = j / (nv - 1) * 2 - 1
            mm = abs(s)
            if i in slits and mm > 0.45:
                mm *= (1 - slits[i])
            sgn = 1 if s >= 0 else -1
            back = (0.22 - t) * 0.5 * size * (1 - mm) if t < 0.22 else 0
            vx = cx + (-sa) * sgn * mm * hw - ca * back
            vy = cy + (ca) * sgn * mm * hw - sa * back
            vz = cz + mm * mm * 0.10 * size + (1 - mm) * 0.035 * size
            verts.append((vx, vy, vz))
    for i in range(nu - 1):
        for j in range(nv - 1):
            tc = (i + 0.5) / (nu - 1)
            sc = ((j + 0.5) / (nv - 1)) * 2 - 1
            if any(((tc - ht) / hrt) ** 2 + ((sc - hs) / hrs) ** 2 < 1
                   for ht, hs, hrt, hrs in holes):
                continue  # fenestration hole
            a = i * nv + j
            b = a + 1
            c = a + nv
            d = c + 1
            faces.extend([(a, c, b), (b, c, d)])
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.update()
    o = bpy.data.objects.new(name, d)
    COL.objects.link(o)
    d.materials.append(mat)
    # Planar UVs so the vein texture follows the blade.
    uv = d.uv_layers.new(name='UVMap')
    n = Vector((0, 0, 0))
    for p in d.polygons:
        n += p.normal
    drop = max(range(3), key=lambda a: abs(n[a]))
    axes = [a for a in range(3) if a != drop]
    xs = [v.co[axes[0]] for v in d.vertices]
    ys = [v.co[axes[1]] for v in d.vertices]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    for poly in d.polygons:
        for li in poly.loop_indices:
            co = d.vertices[d.loops[li].vertex_index].co
            uv.data[li].uv = ((co[axes[0]] - x0) / max(x1 - x0, 1e-4),
                              (co[axes[1]] - y0) / max(y1 - y0, 1e-4))
    return flat(o)


PX, PY, PZ = -2.05, -2.3, 0.08
# Light-gray stone pot (rim top ~0.62, soil ~0.60: existing clover sits right).
# Dark saucer grounds the pale pot against the gray-blue rug.
cyl('Lush monstera saucer', (PX, PY, PZ + 0.02), 0.40, 0.045, IRON, 12)
cyl('Lush monstera stone pot', (PX, PY, PZ + 0.25), 0.26, 0.50, PEB, 10, r2=0.34)
cyl('Lush monstera rim', (PX, PY, PZ + 0.535), 0.355, 0.07, PEB, 10)
cyl('Lush monstera soil', (PX, PY, PZ + 0.52), 0.30, 0.02, SOIL, 10)
ico('Lush monstera soil mound', (PX, PY, PZ + 0.53), (0.15, 0.15, 0.03), SOIL, 1)
for k in range(5):
    a = k * 2.4 + 0.7
    ico('Lush monstera pebble', (PX + math.cos(a) * 0.17, PY + math.sin(a) * 0.17,
                                 PZ + 0.545), (0.035, 0.035, 0.02), PEB, 1)
for o in scene.objects:
    if o.name.startswith(('Lush monstera stone pot', 'Lush monstera rim')):
        mod = o.modifiers.new('AAA edge', 'BEVEL')
        mod.width = 0.006
        mod.segments = 1
        mod.limit_method = 'ANGLE'

BASE = (PX, PY, PZ + 0.54)
LAYOUT = [(0.15, 0.85, 1.25), (0.80, 0.80, 1.05), (1.45, 0.90, 1.15),
          (2.10, 0.75, 0.95), (2.75, 0.85, 1.20), (3.40, 0.70, 0.90),
          (4.05, 0.80, 1.10), (4.70, 0.65, 0.85), (5.35, 0.75, 1.00),
          (5.90, 0.60, 0.80)]
for j, (ang, sz, hh) in enumerate(LAYOUT):
    top = (PX + math.cos(ang) * sz * 0.42, PY + math.sin(ang) * sz * 0.42, BASE[2] + hh)
    rod('Lush petiole %d' % j, BASE, top, 0.022 if sz >= 0.8 else 0.018, STEM, 6)
    lush_blade('Lush blade %d' % j, top, ang, sz, DEEP if j % 2 == 0 else SHADOW)
# One juvenile heart leaf at the front base, like the reference.
detailed_leaf('Lush juvenile leaf', (PX + 0.15, PY + 0.28, BASE[2] + 0.05),
              Vector((0.35, 0.75, 0.55)).normalized(), 0.30, 0.17, DEEP,
              arch=0.25, droop=0.10)
print('LUSH_PLANTED', len(LAYOUT) + 1, flush=True)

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
          'note': 'AAA v3 + lush corner monstera: textured balcony-only GLB.'}
(OUT / 'web_asset_report.json').write_text(json.dumps(report, indent=2))
print('WEB_REPORT', json.dumps(report), flush=True)
