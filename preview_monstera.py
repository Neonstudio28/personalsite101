"""Fast close-up preview of the corner monstera (does NOT save the blend)."""
import bpy
from mathutils import Vector
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene
# Temporary close-up camera near the plant (memory only, never saved).
bpy.ops.object.camera_add(location=(-0.55, -3.35, 1.65))
tmp = bpy.context.object
tmp.data.lens = 35
tmp.rotation_euler = (Vector((-2.0, -2.2, 1.0)) - tmp.location).to_track_quat('-Z', 'Y').to_euler()
scene.camera = tmp
scene.cycles.samples = 32
scene.render.use_border = False
scene.render.filepath = '/tmp/monstera_preview.png'
bpy.ops.render.render(write_still=True)
print('PREVIEW_DONE', flush=True)
