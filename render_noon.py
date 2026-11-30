"""Midday variant of the v3 balcony: bright sun rig for the site figure.

Opens cozy_tokyo_balcony_v3.blend (untouched), swaps in a noon lighting rig,
hides the sunset image plane, and renders cozy_tokyo_balcony_noon.png.
Saves as cozy_tokyo_balcony_noon.blend. The web GLB is unaffected
(lights/emissions don't change exported geometry).
"""
import bpy
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene
if scene.camera is None:  # self-heal a lost active camera
    cams = [o for o in scene.objects if o.type == 'CAMERA']
    scene.camera = cams[0] if cams else None
    print('CAM_GUARD', scene.camera.name if scene.camera else None, flush=True)

# Bright blue midday sky.
bg = scene.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value = (0.45, 0.60, 0.85, 1)
bg.inputs[1].default_value = 1.0

# Kill every authored light; noon is one steep sun + sky.
for o in scene.objects:
    if o.type == 'LIGHT':
        o.data.energy = 0


def link(col_name, o):
    col = next(c for c in bpy.data.collections if c.name.startswith(col_name))
    col.objects.link(o)


sun_data = bpy.data.lights.new('Noon sun', 'SUN')
sun_data.energy = 5.0
sun_data.angle = 0.015  # crisp small-disc shadows
sun = bpy.data.objects.new('Noon sun', sun_data)
scene.collection.objects.link(sun)
sun.rotation_euler = (0.32, 0.15, 0.65)  # steep midday tilt for readable shadows

bounce = bpy.data.lights.new('Sky bounce', 'AREA')
bounce.energy = 700
bounce.color = (0.75, 0.85, 1.0)
bounce.shape = 'DISK'
bounce.size = 20
bounce_obj = bpy.data.objects.new('Sky bounce', bounce_data := bounce)
scene.collection.objects.link(bounce_obj)
bounce_obj.location = (0, 0, 12)

# The sunset image plane would lie at noon: hide it from the render only.
sky = bpy.data.objects.get('Sunset sky | supplied image')
if sky is not None:
    sky.hide_render = True

# Emissives get washed out at noon; keep the laptop screen readable.
EMIT = {'Rice paper amber glow': 0.12, 'Honey light': 0.25,
        'Window amber': 0.05, 'Window cool blue': 0.25,
        'Warm interior glow': 0.15, 'Laptop midnight screen': 0.6,
        'Skytree blue illumination': 0.15, 'Sign faded coral': 0.05,
        'Sign teal': 0.05}
for name, strength in EMIT.items():
    m = bpy.data.materials.get(name)
    if m is None or not m.use_nodes:
        continue
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs is None:
        continue
    for key in ('Emission Strength', 'Emission'):
        if key in bs.inputs:
            try:
                bs.inputs[key].default_value = strength
            except TypeError:
                pass

# The laptop keeps daytime hours in this variant.
cap = bpy.data.objects.get('Laptop caption')
if cap is not None and hasattr(cap.data, 'body'):
    cap.data.body = 'slow afternoon.'
sub = bpy.data.objects.get('Laptop subcaption')
if sub is not None and hasattr(sub.data, 'body'):
    sub.data.body = 'TOKYO  /  12:20'

scene.view_settings.exposure = 0.35
scene.cycles.samples = 256
scene.render.resolution_percentage = 100
scene.render.filepath = str(OUT / 'cozy_tokyo_balcony_noon.png')
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_noon.blend'))
print('NOON_SAVED', len(scene.objects), flush=True)
bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(scene.render.filepath)
im.pack()
for scr in bpy.data.screens:
    if 'Rendering' in scr.name:
        for a in scr.areas:
            if a.type == 'IMAGE_EDITOR':
                a.spaces.active.image = im
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_noon.blend'))
print('NOON_RENDERED', flush=True)
