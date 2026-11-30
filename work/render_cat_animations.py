"""Render snapshots of all 4 feline animations from reference_sitting_cat.blend."""
import bpy
import math
from pathlib import Path

ROOT = Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
BLEND_PATH = ROOT / 'balcony_output' / 'reference_sitting_cat.blend'
OUT_DIR = ROOT / 'balcony_output' / 'cat_anim_review'
OUT_DIR.mkdir(parents=True, exist_ok=True)

print(f"Loading {BLEND_PATH}...")
bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
scene = bpy.context.scene

arm = bpy.data.objects.get('GLTF_created_0')
assert arm is not None, "GLTF_created_0 not found!"

# Use Camera | 01_hero
cam = bpy.data.objects.get('Camera | 01_hero')
assert cam is not None, "Camera | 01_hero not found!"
scene.camera = cam

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 24
scene.render.resolution_x = 900
scene.render.resolution_y = 900

shots = [
    ('01_grooming_frame_0', 'Grooming', 0),
    ('02_grooming_frame_60', 'Grooming', 60),
    ('03_watch_trains_left_frame_40', 'WatchTrains', 40),
    ('04_watch_trains_right_frame_95', 'WatchTrains', 95),
    ('05_alert_look_balcony_frame_45', 'AlertLook', 45),
    ('06_cozy_loaf_rest_frame_70', 'CozyLoaf', 70)
]

for filename, act_name, frame in shots:
    act = bpy.data.actions.get(act_name)
    if not act:
        print(f"Warning: action {act_name} not found!")
        continue
    arm.animation_data.action = act
    scene.frame_set(frame)
    bpy.context.view_layer.update()

    out_path = OUT_DIR / f"{filename}.png"
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {out_path}")

print("Done rendering cat animations!")
