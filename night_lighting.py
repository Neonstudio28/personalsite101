"""Night lighting rig for the stills: kill the blue-hour ambient, lanterns rule.

Dims the world + all cool fill lights so warm practicals (pendant, pools,
swag glows, spill, emissive bulbs/shoji) dominate like the reference.
Lantern energies untouched. Saves v3; still renders follow.
"""
import bpy
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene

bg = scene.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.04, 0.05, 0.11, 1)
bg.inputs[1].default_value = 0.12

DIMS = {'Cool evening fill': 150, 'Soft photographer fill': 40,
        'Soft city ambient': 500, 'Concrete facade dusk fill': 800}
for o in scene.objects:
    if o.type == 'LIGHT' and o.name in DIMS:
        o.data.energy = DIMS[o.name]
        print('DIM', o.name, DIMS[o.name], flush=True)
scene.view_settings.exposure = 0.30
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
print('NIGHT_SAVED', flush=True)
