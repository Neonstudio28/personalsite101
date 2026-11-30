"""Trackside dusk apartments: image-2 framing + image-1 realistic lighting.

Opens the source living-railway blend WITHOUT overwriting it, stages a
trackside eye-level camera, rebalances the dusk rig for that view (frontal
facade bounce, lit-window emission pass, street-lamp boost, dusk world floor),
renders balcony_output/trackside_dusk_apartments.png and saves the staged
variant as balcony_output/balcony_with_living_railway_trackside_dusk.blend.
The web GLB exports are untouched (no geometry/material-slot changes, only
light energies, emission strengths and render-only visibility).
"""
import bpy
import math
from pathlib import Path

ROOT = Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
OUT = ROOT / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'balcony_with_living_railway.blend'))
scene = bpy.context.scene
scene.frame_set(34)

CAM_NAME = 'CAMERA • trackside dusk apartments (image-2 view)'
cam_obj = bpy.data.objects.get(CAM_NAME)
if cam_obj is None:
    cam_data = bpy.data.cameras.new('Trackside dusk apartments')
    cam_obj = bpy.data.objects.new(CAM_NAME, cam_data)
    scene.collection.objects.link(cam_obj)
cam_obj.data.lens = 70
cam_obj.data.clip_start = 0.1
cam_obj.data.clip_end = 1000.0
# Lateral dolly (keeps the sky-plane edge out of frame right) + level pitch
cam_obj.location = (-9.0, -95.0, 8.0)
dy, dz = (-35.0 - (-95.0)), (8.5 - 8.0)
cam_obj.rotation_euler = (math.pi / 2 + math.atan2(dz, dy), 0.0, 0.0)
scene.camera = cam_obj
print('CAM', tuple(round(c, 2) for c in cam_obj.location),
      tuple(round(c, 4) for c in cam_obj.rotation_euler), flush=True)

# Frontal dusk bounce from the street side (get-or-create)
fill_obj = bpy.data.objects.get('Trackside facade bounce')
if fill_obj is None:
    fill_data = bpy.data.lights.new('Trackside facade bounce', 'AREA')
    fill_obj = bpy.data.objects.new('Trackside facade bounce', fill_data)
    scene.collection.objects.link(fill_obj)
fill_obj.data.energy = 2500
fill_obj.data.color = (0.72, 0.78, 0.95)
fill_obj.data.shape = 'RECTANGLE'
fill_obj.data.size = 30.0
fill_obj.data.size_y = 14.0
fill_obj.location = (-9.0, -80.0, 14.0)
fill_obj.rotation_euler = (math.pi / 2 - 0.35, 0.0, 0.0)
print('FILL_OK', flush=True)

# Foreground street ground so the frame bottom reads as asphalt, not void.
# Level it just under the real trackbed: placed ballast/street sits at z~-9.5.
trackbed_z = None
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data:
        for s in o.data.materials:
            if s and s.name.split('.')[0] in ('Ballast', 'Asphalt', 'Blue-hour asphalt'):
                if o.matrix_world.translation.length > 1.0:  # placed copy, not the raw asset
                    ws = [o.matrix_world @ v.co for v in o.data.vertices]
                    zmin = min(c.z for c in ws)
                    trackbed_z = zmin if trackbed_z is None else min(trackbed_z, zmin)
                break
print('TRACKBED_Z', trackbed_z, flush=True)
ground_obj = bpy.data.objects.get('Trackside foreground street')
if ground_obj is None:
    mesh = bpy.data.meshes.new('Trackside foreground street')
    ground_obj = bpy.data.objects.new('Trackside foreground street', mesh)
    scene.collection.objects.link(ground_obj)
    verts = [(-130, -115, 0), (130, -115, 0), (130, 60, 0), (-130, 60, 0)]
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.update()
    mat = bpy.data.materials.get('Blue-hour asphalt')
    if mat:
        mesh.materials.append(mat)
ground_obj.location = (0.0, 0.0, (trackbed_z if trackbed_z is not None else -9.6) - 0.1)
print('GROUND_OK', round(ground_obj.location.z, 2), flush=True)

# Widen the sunset-sky backdrop (variant only) so its edges leave the frame
for o in bpy.data.objects:
    if o.type == 'MESH' and o.data:
        for s in o.data.materials:
            if s and 'sunset sky' in s.name.lower():
                o.scale.x = 1.35
                o.scale.z = 1.5
                print('SKY_WIDENED', o.name, flush=True)
                break

# Render-only: hide the balcony collections (they loom in this foreground)
for c in scene.collection.children:
    if any(c.name.startswith(p) for p in ('01 •', '02 •', '03 •', '04 •', '05 •', '06 •', '07 •')):
        c.hide_render = True
print('BALCONY_HIDDEN', flush=True)

# Render-only: hide the flat white polygon clouds (the web viewer hides them
# too; the sky image already carries the dusk clouds)
hidden_clouds = 0
for o in bpy.data.objects:
    if o.type == 'MESH' and o.name.lower().startswith('planar cloud'):
        o.hide_render = True
        hidden_clouds += 1
print('CLOUDS_HIDDEN', hidden_clouds, flush=True)

# World floor: misses read as dusk sky instead of black
bg = scene.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value = (0.14, 0.16, 0.34, 1.0)
bg.inputs['Strength'].default_value = 0.9

# Lit-window emission pass (matched by base name so .001 twins follow)
EMIT = {
    'Interior amber': (None, 3.2),
    'Warm interior glow': (None, 2.6),
    'Window amber': (None, 2.8),
    'Window cool blue': (None, 1.3),
    'Pale curtain': ((1.0, 0.72, 0.45, 1.0), 1.5),
    'Curtain': ((1.0, 0.60, 0.35, 1.0), 1.2),
    'Skyline glass': ((0.90, 0.85, 0.75, 1.0), 0.7),
    'Frosted': ((1.0, 0.78, 0.55, 1.0), 1.0),
}
for m in bpy.data.materials:
    base = m.name.split('.')[0]
    if base not in EMIT or not m.use_nodes:
        continue
    color, strength = EMIT[base]
    bs = m.node_tree.nodes.get('Principled BSDF')
    if bs is None:
        continue
    if color is not None and 'Emission Color' in bs.inputs:
        bs.inputs['Emission Color'].default_value = color
    if 'Emission Strength' in bs.inputs:
        bs.inputs['Emission Strength'].default_value = strength
print('EMIT_OK', flush=True)

# Street-level practicals up to image-1 glow
for o in bpy.data.objects:
    if o.type != 'LIGHT':
        continue
    n = o.data.name
    if n.startswith('Street illumination'):
        o.data.energy = 120
    elif n.startswith('Entry canopy light'):
        o.data.energy = 50
print('PRACTICALS_OK', flush=True)

scene.view_settings.exposure = 0.45
scene.cycles.samples = 128
scene.cycles.device = 'GPU'
scene.render.resolution_percentage = 100
scene.render.filepath = str(OUT / 'trackside_dusk_apartments.png')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'balcony_with_living_railway_trackside_dusk.blend'))
print('VARIANT_SAVED', flush=True)
bpy.ops.render.render(write_still=True)
print('TRACKSIDE_RENDERED', flush=True)
