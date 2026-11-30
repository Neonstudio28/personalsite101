"""Re-render the dusk v3 still after scene patches (open, render, save)."""
import bpy
from pathlib import Path

OUT = Path(__file__).resolve().parent / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene
if scene.camera is None:  # self-heal a lost active camera
    cams = [o for o in scene.objects if o.type == 'CAMERA']
    scene.camera = cams[0] if cams else None
    print('CAM_GUARD', scene.camera.name if scene.camera else None, flush=True)
scene.cycles.samples = 256
scene.render.resolution_percentage = 100
scene.render.filepath = str(OUT / 'cozy_tokyo_balcony_v3.png')
bpy.ops.render.render(write_still=True)
im = bpy.data.images.load(scene.render.filepath)
im.pack()
for scr in bpy.data.screens:
    if 'Rendering' in scr.name:
        for a in scr.areas:
            if a.type == 'IMAGE_EDITOR':
                a.spaces.active.image = im
bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
print('DUSK_RERENDERED', flush=True)
