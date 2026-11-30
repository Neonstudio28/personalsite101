"""Cozy blue-hour rig for the stills: lift the crushed night ambient back up.

The night pass went too dark (horror, not cozy). Restore a luminous evening:
brighter blue world, fills back up, warm practicals still leading.
Lantern energies untouched. Saves v3; the dusk still render follows.
"""
import bpy
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene
if scene.camera is None:
    cams = [o for o in scene.objects if o.type == 'CAMERA']
    scene.camera = cams[0] if cams else None
    print('CAM_GUARD', scene.camera.name if scene.camera else None, flush=True)

bg = scene.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.16, 0.14, 0.30, 1)
bg.inputs[1].default_value = 0.25

COZY = {'Cool evening fill': 260, 'Soft photographer fill': 70,
        'Soft city ambient': 1000, 'Concrete facade dusk fill': 2000}
for o in scene.objects:
    if o.type == 'LIGHT' and o.name in COZY:
        o.data.energy = COZY[o.name]
        print('COZY', o.name, COZY[o.name], flush=True)
scene.view_settings.exposure = 0.30
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
print('COZY_SAVED', flush=True)
