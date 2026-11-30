"""Render all 4 feline behaviors in the full balcony scene matching the website cat closeup camera."""
import bpy, mathutils, math
from pathlib import Path

ROOT = Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
FULL_BLEND = ROOT / 'balcony_output' / 'balcony_with_living_railway_sitting_cat.blend'
REF_BLEND = ROOT / 'balcony_output' / 'reference_sitting_cat.blend'
OUT_DIR = ROOT / 'balcony_output' / 'cat_anim_review'
OUT_DIR.mkdir(parents=True, exist_ok=True)

print(f"Loading {FULL_BLEND}...")
bpy.ops.wm.open_mainfile(filepath=str(FULL_BLEND))
scene = bpy.context.scene

# Remove any stale actions before appending updated ones
for name in ['WatchTrains', 'AlertLook', 'CozyLoaf']:
    old_a = bpy.data.actions.get(name)
    if old_a:
        bpy.data.actions.remove(old_a)

# Load new feline actions from reference_sitting_cat.blend
with bpy.data.libraries.load(str(REF_BLEND), link=False) as (data_from, data_to):
    data_to.actions = [a for a in data_from.actions if a in ['WatchTrains', 'AlertLook', 'CozyLoaf']]

print(f"Appended actions: {[a.name for a in data_to.actions]}")

arm = bpy.data.objects.get('GLTF_created_0')
assert arm is not None, "GLTF_created_0 not found!"

# Ensure cat close-up camera matching website preset exactly:
# Web: cam [-.1, 2.20, -.70] -> Blender [-.1, .70, 2.20]
# Web target [.80, 1.85, -2.56] -> Blender [.80, 2.56, 1.85]
cam_data = bpy.data.cameras.new('WebCatCloseupCam')
cam_obj = bpy.data.objects.new('WebCatCloseupCam', cam_data)
scene.collection.objects.link(cam_obj)

cam_pos = mathutils.Vector((-0.10, 0.70, 2.20))
cam_target = mathutils.Vector((0.80, 2.56, 1.85))
cam_obj.location = cam_pos
cam_obj.rotation_euler = (cam_target - cam_pos).to_track_quat('-Z', 'Y').to_euler()
cam_data.angle = math.radians(25)

scene.camera = cam_obj
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 16
scene.render.resolution_x = 900
scene.render.resolution_y = 600

original_action = arm.animation_data.action

shots = [
    ('01_grooming_web', original_action.name if original_action else 'Take 001.001', 60),
    ('02_watch_trains_web', 'WatchTrains', 45),
    ('03_alert_look_web', 'AlertLook', 45),
    ('04_cozy_loaf_web', 'CozyLoaf', 70)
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

print("All behavior preview shots rendered successfully!")
