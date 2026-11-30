"""AAA stylized upgrade for the cozy Tokyo balcony.

Opens balcony_output/cozy_tokyo_balcony_v2.blend and upgrades it in place:
  1. Procedural hand-painted DETAIL TEXTURES (saved as PNG, packed, and wired
     into every previously-solid material with the repo's tint-multiply setup,
     so both the Cycles still AND the web GLB show real texture, not flat color).
  2. Detailed foliage: the simple 5-vert diamond leaves are regrown as folded,
     ribbed, serrated low-poly blades with real UVs; canopies get denser,
     monstera gets midribs + fresh blades, pots get clover fillers, pothos gets
     a hanging cascade.
  3. Small bevels on pots forAAAAAAAA-style edge highlights.

Writes cozy_tokyo_balcony_v3.blend, renders cozy_tokyo_balcony_v3.png, and
re-exports cozy_tokyo_balcony_web.glb with the same balcony-only curation as
refine_balcony.py.

Run: /Applications/Blender.app/Contents/MacOS/Blender --background \
       --factory-startup --python enhance_balcony_aaa.py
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
TEX.mkdir(exist_ok=True)
random.seed(7)

bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v2.blend'))
scene = bpy.context.scene
before = len(scene.objects)

# Reuse the geometric helpers from the original builder (mesh/rod/ico/cyl +
# the monstera blade generator). Never its scene setup.
source = ast.parse((ROOT / 'build_balcony.py').read_text())
helpers = {'material', 'mesh', 'rod', 'ico', 'cyl', 'monstera_leaf'}
exec(compile(ast.Module(
    body=[n for n in source.body if isinstance(n, ast.FunctionDef) and n.name in helpers],
    type_ignores=[]), 'balcony_helpers', 'exec'))


def getcol(prefix):
    return next(c for c in bpy.data.collections if c.name.startswith(prefix))


def getmat(name):
    return bpy.data.materials[name]


COL = getcol('04')

# ---------------------------------------------------------------------------
# 1. Procedural hand-painted detail textures.
# All maps are near-white luminance detail, designed for the repo's MULTIPLY
# tint workflow: image detail x material color = stylized textured surface.
# ---------------------------------------------------------------------------

def hash01(x, y, s=0):
    h = (int(x) * 374761393 + int(y) * 668265263 + int(s) * 974634211) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    h ^= h >> 16
    return (h & 0xFFFFFF) / 16777215.0


def stamp_disc(mask, W, H, cx, cy, r):
    x0, x1 = max(0, int(cx - r)), min(W - 1, int(cx + r))
    y0, y1 = max(0, int(cy - r)), min(H - 1, int(cy + r))
    for yy in range(y0, y1 + 1):
        for xx in range(x0, x1 + 1):
            if (xx - cx) ** 2 + (yy - cy) ** 2 <= r * r:
                mask[yy * W + xx] = 1


def stamp_seg(mask, W, H, x0, y0, x1, y1, r):
    steps = max(1, int(math.hypot(x1 - x0, y1 - y0)))
    for i in range(steps + 1):
        t = i / steps
        stamp_disc(mask, W, H, x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, r)


def paint_leaf(w, h):
    # Ribbed leaf: bright midrib, branching side veins, shaded margins.
    W, H = w, h
    rib = bytearray(W * H)
    vein = bytearray(W * H)
    cx = W // 2
    stamp_seg(rib, W, H, cx, 4, cx, H - 4, 3)
    for k in range(8):
        y0 = 44 + k * 54
        stamp_seg(vein, W, H, cx, y0, cx - 168, y0 + 58, 2)
        stamp_seg(vein, W, H, cx, y0, cx + 168, y0 + 58, 2)
    px = [0.0] * (W * H * 4)
    for y in range(H):
        for x in range(W):
            i = y * W + x
            m = min(x, y, W - 1 - x, H - 1 - y)
            edge = 0.74 + 0.26 * min(1.0, m / 30.0)
            v = 0.90 + rib[i] * 0.10 + vein[i] * 0.055
            v *= edge * (0.965 + 0.035 * (y / H))
            v += (hash01(x, y, 3) - 0.5) * 0.045
            v = min(1.0, max(0.0, v))
            o = i * 4
            px[o] = v * 0.97
            px[o + 1] = v
            px[o + 2] = v * 0.95
            px[o + 3] = 1.0
    return px


def paint_terracotta(w, h):
    W, H = w, h
    px = [0.0] * (W * H * 4)
    for y in range(H):
        for x in range(W):
            v = 0.93 + 0.035 * math.sin(y * 0.55) + 0.02 * math.sin(y * 0.13 + 1.7)
            v += (hash01(x, y, 11) - 0.5) * 0.04
            h1 = hash01(x, y, 12)
            if h1 > 0.986:
                v -= 0.26
            elif h1 < 0.012:
                v += 0.05
            v = min(1.0, max(0.0, v))
            o = (y * W + x) * 4
            px[o] = v
            px[o + 1] = v * 0.985
            px[o + 2] = v * 0.97
            px[o + 3] = 1.0
    return px


def paint_soil(w, h):
    W, H = w, h
    px = [0.0] * (W * H * 4)
    for y in range(H):
        for x in range(W):
            bx, by = x // 3, y // 3
            v = 0.40 + 0.30 * hash01(bx, by, 21)
            chip = hash01(bx, by, 22)
            if chip > 0.93:
                v += 0.26  # bark chip
            if hash01(bx, by, 23) > 0.971:
                v = 0.78  # grit pebble
            v += (hash01(x, y, 24) - 0.5) * 0.10
            v = min(1.0, max(0.0, v))
            o = (y * W + x) * 4
            px[o] = v
            px[o + 1] = v * 0.94
            px[o + 2] = v * 0.88
            px[o + 3] = 1.0
    return px


def paint_plaster(w, h):
    W, H = w, h
    px = [0.0] * (W * H * 4)
    for y in range(H):
        for x in range(W):
            v = 0.94 + (hash01(x, y, 31) - 0.5) * 0.07
            v += 0.03 * math.sin(x * 0.11 + y * 0.07) * math.sin(x * 0.03 - y * 0.09)
            v = min(1.0, max(0.0, v))
            o = (y * W + x) * 4
            px[o] = px[o + 1] = px[o + 2] = v
            px[o + 3] = 1.0
    return px


def paint_ceramic(w, h):
    W, H = w, h
    px = [0.0] * (W * H * 4)
    for y in range(H):
        for x in range(W):
            v = 0.97 * (0.985 + 0.015 * (y / H))
            if hash01(x, y, 41) > 0.992:
                v -= 0.07
            v += (hash01(x, y, 42) - 0.5) * 0.015
            o = (y * W + x) * 4
            px[o] = px[o + 1] = px[o + 2] = v
            px[o + 3] = 1.0
    return px


def paint_fur(w, h):
    W, H = w, h
    px = [0.0] * (W * H * 4)
    for y in range(H):
        for x in range(W):
            v = 0.95 + (hash01(x // 2, y // 16, 51) - 0.5) * 0.07
            v += (hash01(x, y, 52) - 0.5) * 0.03
            v = min(1.0, max(0.0, v))
            o = (y * W + x) * 4
            px[o] = px[o + 1] = px[o + 2] = v
            px[o + 3] = 1.0
    return px


def paint_paper(w, h):
    W, H = w, h
    px = [0.0] * (W * H * 4)
    for y in range(H):
        for x in range(W):
            v = 0.96 + (hash01(x, y, 61) - 0.5) * 0.02
            if hash01(x, y // 6, 62) > 0.986:
                v -= 0.06  # paper fibres
            o = (y * W + x) * 4
            px[o] = px[o + 1] = px[o + 2] = v
            px[o + 3] = 1.0
    return px


def make_texture(name, fname, w, h, painter):
    old = bpy.data.images.get(name)
    if old is not None:
        bpy.data.images.remove(old)
    img = bpy.data.images.new(name, w, h, alpha=True)
    img.pixels = painter(w, h)
    img.update()
    img.file_format = 'PNG'
    img.filepath_raw = str(TEX / fname)
    img.save()
    img.pack()
    print('AAA_TEXTURE', fname, flush=True)
    return img


print('AAA: painting detail textures...', flush=True)
T_LEAF = make_texture('AAA leaf veins', 'aaa_leaf.png', 512, 512, paint_leaf)
T_TERRA = make_texture('AAA terracotta', 'aaa_terracotta.png', 256, 256, paint_terracotta)
T_SOIL = make_texture('AAA soil mulch', 'aaa_soil.png', 256, 256, paint_soil)
T_PLASTER = make_texture('AAA plaster stucco', 'aaa_plaster.png', 256, 256, paint_plaster)
T_CERAMIC = make_texture('AAA ceramic glaze', 'aaa_ceramic.png', 256, 256, paint_ceramic)
T_FUR = make_texture('AAA fur streaks', 'aaa_fur.png', 256, 256, paint_fur)
T_PAPER = make_texture('AAA paper fibre', 'aaa_paper.png', 256, 256, paint_paper)


def apply_detail(mat_name, img, tint=None, strength=0.9, scale=3.0, rough=None, subsurface=None):
    """Wire a detail image into an existing material (tint-multiply workflow).

    Keeps emission/roughness authoring: only the TEX_IMAGE/MIX chain feeding
    Base Color is rebuilt, so lantern glow etc. survive.
    """
    m = getmat(mat_name)
    if tint is not None:
        m.diffuse_color = (*tint, 1)
    m.use_nodes = True
    ns = m.node_tree.nodes
    ls = m.node_tree.links
    bs = ns.get('Principled BSDF')
    for n in [n for n in ns if n.type in {'TEX_IMAGE', 'MIX_RGB', 'TEX_COORD', 'VECTOR_MATH', 'MAPPING'}]:
        # Only drop nodes that feed Base Color; never touch emission chains.
        if n.type == 'TEX_IMAGE' and any(
                l.to_node == bs and l.to_socket.name == 'Emission Color'
                for l in n.outputs[0].links) if n.outputs else False:
            continue
        ns.remove(n)
    coord = ns.new('ShaderNodeTexCoord')
    mapping = ns.new('ShaderNodeVectorMath')
    mapping.operation = 'SCALE'
    mapping.inputs[3].default_value = scale
    tex = ns.new('ShaderNodeTexImage')
    tex.image = img
    tex.interpolation = 'Linear'
    tex.projection = 'BOX'
    tex.projection_blend = 0.12
    mix = ns.new('ShaderNodeMixRGB')
    mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = strength
    mix.inputs[1].default_value = (*m.diffuse_color[:3], 1)
    ls.new(coord.outputs['Generated'], mapping.inputs[0])
    ls.new(mapping.outputs['Vector'], tex.inputs['Vector'])
    ls.new(tex.outputs['Color'], mix.inputs[2])
    ls.new(mix.outputs[0], bs.inputs['Base Color'])
    if rough is not None:
        bs.inputs['Roughness'].default_value = rough
    if subsurface is not None:
        key = 'Subsurface' if 'Subsurface' in bs.inputs else (
            'Subsurface Weight' if 'Subsurface Weight' in bs.inputs else None)
        if key is not None:
            bs.inputs[key].default_value = subsurface
    print('AAA_MATERIAL', mat_name, flush=True)


print('AAA: texturing solid materials...', flush=True)
for i in range(5):
    apply_detail('Leaf tone %d' % i, T_LEAF, strength=0.9, scale=3.0, rough=0.55, subsurface=0.18)
    # Compensate the multiply map (~0.88 avg) so leaves keep their v2 brightness.
    m = getmat('Leaf tone %d' % i)
    m.diffuse_color = tuple(min(1.0, c * 1.14) for c in m.diffuse_color[:3]) + (1,)
apply_detail('Stems', bpy.data.images.load(str(TEX / 'wood.jpg'), check_existing=True),
             tint=(0.16, 0.22, 0.09), strength=0.8, scale=3.0, rough=0.7)
apply_detail('Earthenware', T_TERRA, strength=0.85, scale=2.0, rough=0.8)
apply_detail('Potting soil', T_SOIL, tint=(0.38, 0.27, 0.19), strength=1.0, scale=2.0, rough=0.95)
apply_detail('Warm sand plaster', T_PLASTER, strength=0.8, scale=2.0, rough=0.9)
apply_detail('Ivory ceramics', T_CERAMIC, strength=0.5, scale=1.5, rough=0.35)
apply_detail('Pebble grey', T_PLASTER, tint=(0.62, 0.60, 0.56), strength=0.8, scale=4.0, rough=0.9)
for cn in ('Cat ginger', 'Cat cream', 'Cat dark patches'):
    apply_detail(cn, T_FUR, strength=0.5, scale=2.5, rough=0.85)
apply_detail('Rice paper amber glow', T_PAPER, strength=0.25, scale=2.0)

# Make the existing woven fabric read at balcony distance.
for fn in ('CC0 woven indigo linen', 'CC0 woven terracotta linen', 'CC0 woven cotton rug'):
    m = getmat(fn)
    for n in m.node_tree.nodes:
        if n.type == 'MIX_RGB' and n.blend_type == 'MULTIPLY':
            n.inputs[0].default_value = 0.55
    print('AAA_FABRIC_BOOST', fn, flush=True)

# ---------------------------------------------------------------------------
# 2. Detailed foliage regrow.
# ---------------------------------------------------------------------------
print('AAA: regrowing foliage...', flush=True)
for o in list(scene.objects):
    if 'folded leaf' in o.name or o.name == 'Trailing ivy leaf' or o.name.startswith('AAA '):
        bpy.data.objects.remove(o, do_unlink=True)


def flat(o):
    if o.type == 'MESH':
        for p in o.data.polygons:
            p.use_smooth = False
    return o


def rod_ends(o):
    ws = [o.matrix_world @ Vector(c) for c in o.bound_box]
    best = None
    for a in ws:
        for b in ws:
            d = (a - b).length
            if best is None or d > best[0]:
                best = (d, a, b)
    return best[1], best[2]


def detailed_leaf(name, start, direct, length, width, mat, roll=0.0, arch=0.16, droop=0.22, fold=0.55):
    """Folded, ribbed, serrated low-poly blade with real UVs.

    Local space: base at origin, spine along +Y. v runs base->tip so the
    midrib of aaa_leaf.png (u=0.5) lands on the fold.
    """
    start = Vector(start)
    dn = Vector(direct).normalized()
    q = Vector((0, 1, 0)).rotation_difference(dn)
    M = Matrix.Translation(start) @ (Quaternion(dn, roll) @ q).to_matrix().to_4x4()
    segs = 4
    verts, uvs, faces = [], [], []
    for i in range(segs + 1):
        t = i / segs
        prof = math.sin(math.pi * min(1.0, 0.10 + 0.90 * t) ** 0.65) ** 0.75
        serr = 1.0 + (math.sin(i * 12.9898) * 43758.55 % 1.0 - 0.5) * 0.22
        half = max(0.004, width * 0.5 * prof * serr)
        cy = t * length
        cz = arch * length * math.sin(math.pi * t) - droop * length * t * t
        ring = [Vector((0, cy, cz)), Vector((-half, cy, cz + fold * half)),
                Vector((half, cy, cz + fold * half))]
        base_idx = len(verts)
        for k, lp in enumerate(ring):
            verts.append(M @ lp)
            uvs.append((0.5 + lp.x / max(width, 1e-4), t))
        if i < segs:
            b, n = base_idx, base_idx + 3
            faces.extend([(b, b + 1, n + 1), (b, n + 1, n),
                          (b, n, n + 2), (b, n + 2, b + 2)])
        else:
            b = base_idx
            faces.append((b, b + 1, b + 2))
    d = bpy.data.meshes.new(name)
    d.from_pydata(verts, [], faces)
    d.update()
    o = bpy.data.objects.new(name, d)
    COL.objects.link(o)
    if mat is not None:
        d.materials.append(mat)
    uv = d.uv_layers.new(name='UVMap')
    for poly in d.polygons:
        for li, vi in zip(poly.loop_indices, poly.vertices):
            uv.data[li].uv = uvs[vi]
    return flat(o)


LEAFS = [getmat('Leaf tone %d' % i) for i in range(5)]


def canopy(prefix, base_xyz, leaf_len, leaf_w, per_stalk=(0.35, 0.6, 0.85)):
    base = Vector(base_xyz)
    stalks = sorted((o for o in scene.objects if o.name.startswith(prefix + ' stalk')),
                    key=lambda o: o.name)
    for si, o in enumerate(stalks):
        a, b = rod_ends(o)
        sbase, stop = (a, b) if (a - base).length < (b - base).length else (b, a)
        axis = stop - sbase
        if axis.length < 1e-4:
            continue
        dn = axis.normalized()
        for t in per_stalk:
            pos = sbase + axis * t
            out = pos - base
            out.z = 0
            if out.length < 0.05:
                out = Vector((math.cos(si * 2.4), math.sin(si * 2.4), 0))
            direct = (out.normalized() * 0.85 + Vector((0, 0, 0.55))).normalized()
            detailed_leaf('AAA leaf | %s %d-%d' % (prefix, si, int(t * 100)),
                          pos, direct,
                          leaf_len * random.uniform(0.8, 1.15),
                          leaf_w * random.uniform(0.85, 1.1),
                          random.choice(LEAFS), roll=random.uniform(-0.7, 0.7))
        detailed_leaf('AAA bud | %s %d' % (prefix, si), stop, dn,
                      leaf_len * 0.55, leaf_w * 0.6, random.choice(LEAFS),
                      arch=0.3, droop=0.05)
    print('AAA_CANOPY', prefix, len(stalks), flush=True)


canopy('Large monstera', (1.94, 1.55, 0.5), 0.50, 0.20)
canopy('Corner rubber plant', (-1.99, 2.05, 0.5), 0.45, 0.18)
canopy('Coffee-table pilea', (0.69, 0.30, 1.0), 0.16, 0.07)
canopy('Small fern', (-1.98, -1.93, 0.3), 0.30, 0.12)
canopy('Railing planter', (2.18, -0.85, 1.8), 0.24, 0.10)
canopy('Shelf pothos', (-2.13, 1.55, 1.5), 0.20, 0.09)
canopy('Shelf bonsai', (-2.1, 0.82, 1.4), 0.16, 0.07)

# Fresh monstera blades + midribs on every deliciosa blade.
STEM = getmat('Stems')
DX, DY, DZ = -2.05, -2.3, 0.08 + 0.34 * 1.3
DBASE = (DX, DY, DZ)
for ang, sz in [(2.6, 0.85), (-0.7, 0.75), (1.05, 0.7)]:
    top = (DX + math.cos(ang) * sz * 0.42, DY + math.sin(ang) * sz * 0.42, DZ + 0.88)
    rod('AAA deliciosa petiole', DBASE, top, 0.02, STEM, 6)
    monstera_leaf('AAA deliciosa blade', top, ang, sz, random.choice(LEAFS))
for o in [o for o in scene.objects
          if o.name.startswith('Big monstera deliciosa blade') or o.name.startswith('AAA deliciosa blade')]:
    flat(o)
    # NOTE: no rod midribs — the vein texture carries the rib read; straight
    # rods poke out from under the curved blades and read as floating sticks.
    # Planar UVs so the vein texture follows the blade.
    me = o.data
    if not me.uv_layers:
        me.uv_layers.new(name='UVMap')
    uv = me.uv_layers.active
    n = Vector((0, 0, 0))
    for p in me.polygons:
        n += p.normal
    drop = max(range(3), key=lambda a: abs(n[a]))
    axes = [a for a in range(3) if a != drop]
    xs = [v.co[axes[0]] for v in me.vertices]
    ys = [v.co[axes[1]] for v in me.vertices]
    x0, x1 = min(xs), max(xs)
    y0, y1 = min(ys), max(ys)
    for poly in me.polygons:
        for li in poly.loop_indices:
            co = me.vertices[me.loops[li].vertex_index].co
            uv.data[li].uv = ((co[axes[0]] - x0) / max(x1 - x0, 1e-4),
                              (co[axes[1]] - y0) / max(y1 - y0, 1e-4))

# Denser hanging ivy: a detailed leaf at every stem node, alternating sides.
vines = sorted((o for o in scene.objects if o.name.startswith('Ivy trailing stem')),
               key=lambda o: o.name)
for vi, o in enumerate(vines):
    a, b = rod_ends(o)
    top = a if a.z > b.z else b
    seg = (a - b)
    perp = Vector((-seg.y, seg.x, 0))
    if perp.length < 1e-4:
        perp = Vector((1, 0, 0))
    perp.normalize()
    side = 1 if vi % 2 == 0 else -1
    direct = (perp * side * 0.9 + Vector((0, 0, -0.30))).normalized()
    detailed_leaf('AAA ivy | %d' % vi, top, direct,
                  random.uniform(0.11, 0.17), random.uniform(0.055, 0.08),
                  random.choice(LEAFS), roll=random.uniform(-0.5, 0.5),
                  arch=0.2, droop=0.35)
    if vi % 4 == 0:
        detailed_leaf('AAA ivy pair | %d' % vi, top, (-perp * side * 0.9 + Vector((0, 0, -0.30))).normalized(),
                      0.12, 0.06, random.choice(LEAFS), arch=0.2, droop=0.35)
print('AAA_IVY', len(vines), flush=True)

# Clover fillers in the big pots.
POTS = [(1.94, 1.55, 0.55, 0.30), (DX, DY, DZ + 0.03, 0.28),
        (-1.99, 2.05, 0.50, 0.26), (-1.98, -1.93, 0.37, 0.16)]
for pi, (px, py, pz, pr) in enumerate(POTS):
    for c in range(5):
        ang = random.uniform(0, math.pi * 2)
        rr = random.uniform(0.1, 0.75) * pr
        cx, cy = px + math.cos(ang) * rr, py + math.sin(ang) * rr
        for l in range(3):
            la = ang + l * 2.094 + random.uniform(-0.2, 0.2)
            direct = Vector((math.cos(la) * 0.55, math.sin(la) * 0.55, 0.75)).normalized()
            detailed_leaf('AAA clover | %d-%d-%d' % (pi, c, l), (cx, cy, pz + 0.05),
                          direct, 0.085, 0.05, random.choice(LEAFS), arch=0.25, droop=0.1)
        rod('AAA clover stem', (cx, cy, pz), (cx, cy, pz + 0.05), 0.006, STEM, 4)
print('AAA_CLOVER done', flush=True)

# Pothos cascade over the shelf front edge.
for s in range(4):
    sx, sy, sz = -1.92, 1.32 + s * 0.16, 1.36
    prev = (sx, sy, sz)
    for k in range(4):
        nxt = (sx + random.uniform(-0.03, 0.03), sy + random.uniform(-0.04, 0.04),
               sz - 0.16 - k * 0.13)
        rod('AAA cascade vine', prev, nxt, 0.006, STEM, 4)
        direct = Vector((0.55, random.uniform(-0.3, 0.3), -0.35)).normalized()
        detailed_leaf('AAA cascade leaf | %d-%d' % (s, k), nxt, direct,
                      0.15 - k * 0.012, 0.075, random.choice(LEAFS), arch=0.2, droop=0.3)
        prev = nxt
print('AAA_CASCADE done', flush=True)

# Small bevels on pots for edge highlights (evaluated into render + GLB).
for o in scene.objects:
    if o.type == 'MESH' and o.name.endswith(('faceted pot', 'deliciosa pot')):
        mod = o.modifiers.new('AAA edge', 'BEVEL')
        mod.width = 0.006
        mod.segments = 1
        mod.limit_method = 'ANGLE'
print('AAA_BEVEL done', flush=True)

# Drop orphan mesh data left by the removed diamond leaves.
for me in [m for m in bpy.data.meshes if m.users == 0]:
    bpy.data.meshes.remove(me)

# ---------------------------------------------------------------------------
# 3. Save v3, render, re-export the balcony-only web GLB.
# ---------------------------------------------------------------------------
scene['revision'] = 'AAA stylized: procedural detail textures; dense detailed foliage.'
scene.render.resolution_percentage = 100
scene.cycles.samples = 256
scene.render.filepath = str(OUT / 'cozy_tokyo_balcony_v3.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
print('V3_SAVED', before, len(scene.objects), flush=True)
bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(scene.render.filepath)
im.pack()
for scr in bpy.data.screens:
    if 'Rendering' in scr.name:
        for a in scr.areas:
            if a.type == 'IMAGE_EDITOR':
                a.spaces.active.image = im
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))

# Same balcony-only web export as refine_balcony.py.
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
report = {'source_objects': before, 'revised_authoring_objects': len(original_objects),
          'web_meshes': len(groups),
          'web_triangles': sum(len(g['faces']) for g in groups.values()),
          'glb_bytes': target.stat().st_size, 'image_count': len(doc.get('images', [])),
          'extensions': doc.get('extensionsUsed', []),
          'note': 'AAA v3: textured balcony-only GLB (procedural detail maps; dense foliage).'}
(OUT / 'web_asset_report.json').write_text(json.dumps(report, indent=2))
print('WEB_REPORT', json.dumps(report), flush=True)
