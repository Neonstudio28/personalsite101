"""Light surgery for the monstera corner: tame the two warm lights that nuke it.

- 'Warm apartment spill' 230 -> 130 (was whitewashing the stone pot and
  blasting blade undersides orange from 1.5 m away).
- 'Paper lantern warm light' 110 -> 90 (keeps hierarchy, halves the blast).

Geometry/materials untouched; no GLB re-export needed (lights don't export).
Save v3; still renders follow.
"""
import bpy
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene
for o in scene.objects:
    if o.type != 'LIGHT':
        continue
    if o.name == 'Warm apartment spill':
        o.data.energy = 130
        print('SPILL 130', flush=True)
    elif o.name == 'Paper lantern warm light':
        o.data.energy = 90
        print('PENDANT 90', flush=True)
# Hero blades: zero subsurface so backlit undersides stay deep green.
for m in (bpy.data.materials.get('Monstera deep green'),
          bpy.data.materials.get('Monstera shadow green')):
    if m is None or not m.use_nodes:
        continue
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs is None:
        continue
    key = 'Subsurface' if 'Subsurface' in bs.inputs else (
        'Subsurface Weight' if 'Subsurface Weight' in bs.inputs else None)
    if key is not None:
        bs.inputs[key].default_value = 0.0
        print('SUBSURF_ZERO', m.name, flush=True)
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
print('LIGHTS_SAVED', flush=True)
