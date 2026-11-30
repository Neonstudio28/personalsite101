"""Hero monstera blade pass: proper rounded-lobe fenestrated blades.

Replaces 'Lush blade*' (grid-pinched spikes) with contour-built hero blades:
2D heart outline with Gaussian-dip rounded splits (5 left / 6 right),
triangulated with real oval fenestration holes, gentle 3D curvature, thin
solidify for physical thickness, separate midrib strip + existing petioles.

Opens cozy_tokyo_balcony_v3.blend, swaps blades, retunes hero materials
(rough, subtle veins), saves v3, re-exports the balcony-only web GLB.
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
from mathutils.geometry import tessellate_polygon

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene

bsource = ast.parse((ROOT / 'build_balcony.py').read_text())
exec(compile(ast.Module(
    body=[n for n in bsource.body if isinstance(n, ast.FunctionDef)
          and n.name in {'mesh', 'flat'}],
    type_ignores=[]), 'balcony_helpers', 'exec'))
# NOTE: build has no flat(); defined locally instead.


def flat(o):
    if o.type == 'MESH':
        for p in o.data.polygons:
            p.use_smooth = False
    return o


def getcol(prefix):
    return next(c for c in bpy.data.collections if c.name.startswith(prefix))


COL = getcol('04')

gone = 0
# NOTE: never bare 'Hero' here — it matches the hero CAMERA. Narrow prefixes.
for o in list(scene.objects):
    if o.name.startswith(('Lush blade', 'Hero blade', 'Hero midrib')):
        bpy.data.objects.remove(o, do_unlink=True)
        gone += 1
print('BLADES_REMOVED', gone, flush=True)
for me in [mm for mm in bpy.data.meshes if mm.users == 0]:
    bpy.data.meshes.remove(me)

# --- 2D blueprint (leaf-local: x across, y along midrib, units of L) ---
W = 0.88  # width ~ L/1.14: broad, 1.0-1.25x taller than wide
HW_PTS = [(0, 0.30), (0.20, 0.82), (0.35, 1.00), (0.55, 0.88),
          (0.75, 0.62), (0.90, 0.30), (1, 0.02)]


def half_width(t):
    for k in range(len(HW_PTS) - 1):
        t0, w0 = HW_PTS[k]
        t1, w1 = HW_PTS[k + 1]
        if t0 <= t <= t1:
            u = (t - t0) / (t1 - t0)
            u = (1 - math.cos(u * math.pi)) / 2
            return (w0 + (w1 - w0) * u) * W / 2
    return 0.001


RIGHT_SPLITS = [(0.17, 0.50, 0.045), (0.29, 0.65, 0.050), (0.41, 0.70, 0.050),
                (0.53, 0.65, 0.050), (0.65, 0.55, 0.045), (0.77, 0.40, 0.040)]
LEFT_SPLITS = [(0.21, 0.55, 0.045), (0.34, 0.70, 0.050), (0.47, 0.65, 0.050),
               (0.60, 0.55, 0.045), (0.73, 0.40, 0.040)]


def cut(t, splits):
    return min(0.80, sum(d * math.exp(-(((t - tc) / ww) ** 2)) for tc, d, ww in splits))


# (t, s, radius-t, radius-s, rotationdeg); asymmetric per side.
HOLES_R = [(0.335, 0.315, 0.052, 0.038, 28), (0.470, 0.270, 0.062, 0.040, 32),
           (0.600, 0.310, 0.050, 0.038, 30)]
HOLES_L = [(0.375, -0.325, 0.055, 0.040, -30), (0.510, -0.280, 0.060, 0.038, -34),
           (0.635, -0.310, 0.046, 0.036, -28)]


def ellipse_loop(ht, hs, rt, rs, rotdeg, n=9, cw=True):
    rot = math.radians(rotdeg)
    pts = []
    order = range(n, 0, -1) if cw else range(1, n + 1)
    for k in order:
        a = 2 * math.pi * k / n
        ex, ey = math.cos(a) * rt, math.sin(a) * rs
        pts.append(Vector((ht + ex * math.cos(rot) - ey * math.sin(rot),
                           hs + ex * math.sin(rot) + ey * math.cos(rot))))
    return pts


def hero_blade(name, top, angle, size, mat, seed):
    rng = random.Random(seed)
    L = size
    N = 24
    outer = []
    # Right edge base -> tip (CCW).
    for i in range(N + 1):
        t = i / N
        r = half_width(t) * (1 - cut(t, RIGHT_SPLITS)) * (1 + (rng.random() - 0.5) * 0.03)
        outer.append(Vector((max(0.0015, r) * L, t * L)))
    outer.append(Vector((0, 1.002 * L)))  # tip
    # Left edge tip -> base.
    for i in range(N, -1, -1):
        t = i / N
        r = half_width(t) * (1 - cut(t, LEFT_SPLITS)) * (1 + (rng.random() - 0.5) * 0.03)
        outer.append(Vector((-max(0.0015, r) * L, t * L)))
    # Basal sinus: heart notch where the petiole connects.
    outer.append(Vector((0, 0.07 * L)))
    holes = ([ellipse_loop(*h) for h in HOLES_R] +
             [ellipse_loop(*h) for h in HOLES_L])
    # Scale hole loops: t by L, s (half-width fraction) by W*L/2.
    holes = [[Vector((p.x * L, p.y * (W * L / 2))) for p in loop] for loop in holes]
    tris = tessellate_polygon([outer] + holes)
    band_centers = sorted([tc for tc, _, _ in RIGHT_SPLITS + LEFT_SPLITS])

    def band(t):
        return sum(1 for c in band_centers if c < t)

    verts = []
    all2d = outer + [p for loop in holes for p in loop]
    for p in all2d:
        t = min(1.0, max(0.0, p.y / L))
        v = max(-1.0, min(1.0, p.x / (W * L / 2)))
        tilt = 0.018 * L * v * (1 if band(t) % 2 == 0 else -1)
        z = (0.030 * L * math.exp(-((v / 0.10) ** 2)) + 0.07 * L * v * v
             + 0.10 * L * math.sin(math.pi * t ** 0.9) - 0.16 * L * t ** 3
             + tilt + (rng.random() - 0.5) * 0.012 * L)
        verts.append((p.x, p.y, z))
    faces = [tuple(tri) for tri in tris]
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.update()
    # Orient: local +Y along the outward-up blade direction, +X horizontal.
    dn = Vector((math.cos(angle) * 0.92, math.sin(angle) * 0.92, 0.39)).normalized()
    X = Vector((0, 0, 1)).cross(dn).normalized()
    Z = X.cross(dn).normalized()
    M = Matrix.Translation(Vector(top)) @ Matrix((X, dn, Z)).transposed().to_4x4()
    for v in d.vertices:
        v.co = M @ v.co
    o = bpy.data.objects.new(name, d)
    COL.objects.link(o)
    d.materials.append(mat)
    uv = d.uv_layers.new(name='UVMap')
    xs = [v.co.x for v in d.vertices]
    ys = [v.co.y for v in d.vertices]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for poly in d.polygons:
        for li in poly.loop_indices:
            co = d.vertices[d.loops[li].vertex_index].co
            uv.data[li].uv = ((co.x - x0) / max(x1 - x0, 1e-4),
                              (co.y - y0) / max(y1 - y0, 1e-4))
    flat(o)
    mod = o.modifiers.new('Leaf body', 'SOLIDIFY')
    mod.thickness = 0.006
    mod.offset = 0
    return o, M


def hero_midrib(name, size, mat, M):
    L = size
    verts, faces = [], []
    for i in range(9):
        t = i / 8 * 0.95
        w = (0.020 - 0.013 * t) * L
        zc = (0.030 * L + 0.10 * L * math.sin(math.pi * t ** 0.9)
              - 0.16 * L * t ** 3 - 0.004)
        verts += [(-w, t * L, zc), (w, t * L, zc)]
        if i < 8:
            b = i * 2
            faces += [(b, b + 2, b + 1), (b + 1, b + 2, b + 3)]
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.update()
    for v in d.vertices:
        v.co = M @ v.co
    o = bpy.data.objects.new(name, d)
    COL.objects.link(o)
    d.materials.append(mat)
    return flat(o)


# Tops / directions mirror the planted rosette layout.
PX, PY, BZ = -2.05, -2.3, 0.62
LAYOUT = [(0.15, 0.85, 1.25), (0.80, 0.80, 1.05), (1.45, 0.90, 1.15),
          (2.10, 0.75, 0.95), (2.75, 0.85, 1.20), (3.40, 0.70, 0.90),
          (4.05, 0.80, 1.10), (4.70, 0.65, 0.85), (5.35, 0.75, 1.00),
          (5.90, 0.60, 0.80)]
def ensure_hero_mat(base):
    """Adopt the live same-family material back to the clean name (orphan
    meshes may have forced a .001 duplicate on an earlier re-run)."""
    cands = [mm for mm in bpy.data.materials
             if mm.name == base or mm.name.startswith(base + '.')]
    cands.sort(key=lambda mm: (mm.users > 0, mm.name == base), reverse=True)
    keep = cands[0] if cands else None
    for mm in cands[1:]:
        if mm.users == 0:
            bpy.data.materials.remove(mm)
    if keep is not None and keep.name != base:
        stale = bpy.data.materials.get(base)
        if stale is not None and stale is not keep and stale.users == 0:
            bpy.data.materials.remove(stale)
        keep.name = base
    return keep


DEEP = ensure_hero_mat('Monstera deep green')
SHADOW = ensure_hero_mat('Monstera shadow green')
RIBM = bpy.data.materials.get('Monstera midrib')
if RIBM is None or (RIBM.users == 0 and RIBM.name in bpy.data.materials):
    if RIBM is None:
        RIBM = bpy.data.materials.new('Monstera midrib')
RIBM.diffuse_color = (0.16, 0.42, 0.16, 1)
RIBM.use_nodes = True
_bs = RIBM.node_tree.nodes.get('Principled BSDF')
if _bs is not None:
    _bs.inputs['Base Color'].default_value = (0.16, 0.42, 0.16, 1)
    _bs.inputs['Roughness'].default_value = 0.55
for j, (ang, sz, hh) in enumerate(LAYOUT):
    top = (PX + math.cos(ang) * sz * 0.42, PY + math.sin(ang) * sz * 0.42, BZ + hh)
    _, M = hero_blade('Hero blade %d' % j, top, ang, sz,
                      DEEP if j % 2 == 0 else SHADOW, seed=100 + j)
    hero_midrib('Hero midrib %d' % j, sz, RIBM, M)
print('HERO_PLANTED', len(LAYOUT), flush=True)

# Hero materials: simple rough (no wet plastic), veins carried subtly,
# low subsurface so backlit blades don't glow orange.
for m in (DEEP, SHADOW):
    for n in m.node_tree.nodes:
        if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY':
            n.inputs[0].default_value = 0.4
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs is not None:
        bs.inputs['Roughness'].default_value = 0.55
        key = 'Subsurface' if 'Subsurface' in bs.inputs else (
            'Subsurface Weight' if 'Subsurface Weight' in bs.inputs else None)
        if key is not None:
            bs.inputs[key].default_value = 0.0  # no orange translucency


def stone_mat():
    m = bpy.data.materials.get('Monstera stone')
    if m is None:
        m = bpy.data.materials.new('Monstera stone')
    m.diffuse_color = (0.50, 0.49, 0.47, 1)
    m.use_nodes = True
    ns = m.node_tree.nodes
    ls = m.node_tree.links
    bs = ns.get('Principled BSDF')
    img = bpy.data.images.get('AAA plaster stucco')
    if img is not None and bs is not None:
        for n in [n for n in ns if n.type in {'TEX_IMAGE', 'MIX_RGB', 'TEX_COORD', 'VECTOR_MATH'}]:
            ns.remove(n)
        coord = ns.new('ShaderNodeTexCoord')
        mapping = ns.new('ShaderNodeVectorMath')
        mapping.operation = 'SCALE'
        mapping.inputs[3].default_value = 2.0
        tex = ns.new('ShaderNodeTexImage')
        tex.image = img
        tex.interpolation = 'Linear'
        tex.projection = 'BOX'
        tex.projection_blend = 0.12
        mix = ns.new('ShaderNodeMixRGB')
        mix.blend_type = 'MULTIPLY'
        mix.inputs[0].default_value = 0.8
        mix.inputs[1].default_value = (0.50, 0.49, 0.47, 1)
        ls.new(coord.outputs['Generated'], mapping.inputs[0])
        ls.new(mapping.outputs['Vector'], tex.inputs['Vector'])
        ls.new(tex.outputs['Color'], mix.inputs[2])
        ls.new(mix.outputs[0], bs.inputs['Base Color'])
        bs.inputs['Roughness'].default_value = 0.85
    return m


STONE = stone_mat()
for o in scene.objects:
    if o.name.startswith(('Lush monstera stone pot', 'Lush monstera rim')):
        o.data.materials.clear()
        o.data.materials.append(STONE)
    elif o.name.startswith('Lush petiole'):
        o.data.materials.clear()
        o.data.materials.append(DEEP)
print('HERO_MATS_ASSIGNED', flush=True)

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
          'note': 'Hero monstera blades: contour-built rounded lobes + real fenestrations.'}
(OUT / 'web_asset_report.json').write_text(json.dumps(report, indent=2))
print('WEB_REPORT', json.dumps(report), flush=True)
