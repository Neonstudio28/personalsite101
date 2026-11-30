"""Add invisible portrait light to balcony_with_living_railway_sitting_cat.blend and render preview shots."""
import bpy, mathutils, math
from pathlib import Path

ROOT = Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
FULL_BLEND = ROOT / 'balcony_output' / 'balcony_with_living_railway_sitting_cat.blend'
REF_BLEND = ROOT / 'balcony_output' / 'reference_sitting_cat.blend'
OUT_DIR = ROOT / 'balcony_output' / 'cat_anim_review'
OUT_DIR.mkdir(parents=True, exist_ok=True)

print(f"Opening {FULL_BLEND}...")
bpy.ops.wm.open_mainfile(filepath=str(FULL_BLEND))
scene = bpy.context.scene

# Remove any existing CatFacePortraitLight to avoid duplicates
for obj in list(bpy.data.objects):
    if 'CatFacePortraitLight' in obj.name:
        bpy.data.objects.remove(obj, do_unlink=True)
for l in list(bpy.data.lights):
    if 'CatFacePortraitLight' in l.name:
        bpy.data.lights.remove(l, do_unlink=True)

# Create the invisible point light near the cat's face
# Cat eyes midpoint: (0.446, 2.296, 2.060)
# Location: (0.45, 1.95, 2.12) -> ~35 cm in front of face, slightly elevated
light_data = bpy.data.lights.new(name='CatFacePortraitLight', type='POINT')
light_data.energy = 3.5 # Watts (soft natural fill)
light_data.color = (1.0, 0.90, 0.78) # Warm peach-amber
light_data.shadow_soft_size = 0.18 # Silky smooth penumbra
light_obj = bpy.data.objects.new('CatFacePortraitLight', light_data)
light_obj.location = (0.45, 1.95, 2.12)

# Link to balcony collection or main scene collection
balcony_col = bpy.data.collections.get('Balcony elements') or scene.collection
balcony_col.objects.link(light_obj)
print(f"Added invisible light {light_obj.name} at {light_obj.location} (Energy: {light_data.energy}W)")

# Setup WebCatCloseupCam
cam_obj = bpy.data.objects.get('WebCatCloseupCam')
if not cam_obj:
    cam_data = bpy.data.cameras.new('WebCatCloseupCam')
    cam_obj = bpy.data.objects.new('WebCatCloseupCam', cam_data)
    scene.collection.objects.link(cam_obj)

cam_pos = mathutils.Vector((-0.10, 0.70, 2.20))
cam_target = mathutils.Vector((0.80, 2.56, 1.85))
cam_obj.location = cam_pos
cam_obj.rotation_euler = (cam_target - cam_pos).to_track_quat('-Z', 'Y').to_euler()
cam_obj.data.angle = math.radians(25)
scene.camera = cam_obj

# Configure Cycles settings
scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 16
scene.render.resolution_x = 900
scene.render.resolution_y = 600

# Remove existing appended actions and reload from reference_sitting_cat.blend
for name in ['WatchTrains', 'AlertLook', 'CozyLoaf']:
    old_a = bpy.data.actions.get(name)
    if old_a:
        bpy.data.actions.remove(old_a)

with bpy.data.libraries.load(str(REF_BLEND), link=False) as (data_from, data_to):
    data_to.actions = [a for a in data_from.actions if a in ['WatchTrains', 'AlertLook', 'CozyLoaf']]

arm = bpy.data.objects.get('GLTF_created_0')
assert arm is not None, "GLTF_created_0 armature not found!"

# Render all 4 feline behaviors
shots = [
    ('01_grooming_lit', arm.animation_data.action.name if arm.animation_data and arm.animation_data.action else 'Take 001.001', 60),
    ('02_watch_trains_lit', 'WatchTrains', 45),
    ('03_alert_look_lit', 'AlertLook', 45),
    ('04_cozy_loaf_lit', 'CozyLoaf', 70)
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

# Reset frame and default action
arm.animation_data.action = bpy.data.actions.get('Take 001.001') or arm.animation_data.action
scene.frame_set(1)

# Save the blend file with the new CatFacePortraitLight permanently saved
bpy.ops.wm.save_mainfile(filepath=str(FULL_BLEND))
print(f"Saved updated blend file to {FULL_BLEND}")
