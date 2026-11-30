"""Update balcony_with_living_railway_sitting_cat.blend with clean grounded cat and verify all 4 behaviors."""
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

# Remove old cat objects
cat_col = bpy.data.collections.get('01 | Compact sleeping reference cat')
if cat_col:
    for o in list(cat_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
else:
    cat_col = bpy.data.collections.new('01 | Compact sleeping reference cat')
    scene.collection.children.link(cat_col)

for o in list(scene.objects):
    if o.name.startswith(('Object_12', 'Object_14', 'Object_16', 'GLTF_created_0')):
        bpy.data.objects.remove(o, do_unlink=True)

# Remove old actions
for a in list(bpy.data.actions):
    if a.name in ['Grooming', 'WatchTrains', 'AlertLook', 'CozyLoaf', 'Take 001', 'Take 001.001']:
        bpy.data.actions.remove(a)

# Append clean cat objects and actions from reference_sitting_cat.blend
with bpy.data.libraries.load(str(REF_BLEND), link=False) as (data_from, data_to):
    data_to.objects = ['GLTF_created_0', 'Object_12', 'Object_14', 'Object_16']
    data_to.actions = data_from.actions

for o in data_to.objects:
    cat_col.objects.link(o)

arm = bpy.data.objects.get('GLTF_created_0')
assert arm is not None, "Failed to load GLTF_created_0!"

# In reference_sitting_cat.blend, the cat's bottom is at Z=0.000, and centered at X=0, Y=0.
# Setting Z=1.458 places the cat flush and firmly grounded onto the rail surface:
arm.location = mathutils.Vector((0.85, 2.70, 1.458))
bpy.context.view_layer.update()

print(f"Cat positioned at: {arm.location}")

# Update or create CatFacePortraitLight
for obj in list(bpy.data.objects):
    if 'CatFacePortraitLight' in obj.name:
        bpy.data.objects.remove(obj, do_unlink=True)
for l in list(bpy.data.lights):
    if 'CatFacePortraitLight' in l.name:
        bpy.data.lights.remove(l, do_unlink=True)

light_data = bpy.data.lights.new(name='CatFacePortraitLight', type='POINT')
light_data.energy = 3.5 # Watts (soft natural fill)
light_data.color = (1.0, 0.90, 0.78) # Warm peach-amber
light_data.shadow_soft_size = 0.18 # Silky smooth penumbra
light_obj = bpy.data.objects.new('CatFacePortraitLight', light_data)
# In Blender: X=0.48, Y=2.35, Z=1.85 (in front of the cat's face and eyes)
light_obj.location = (0.48, 2.35, 1.85)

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
cam_target = mathutils.Vector((0.85, 2.70, 1.85))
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

# Render all 4 feline behaviors
shots = [
    ('01_grooming_lit', 'Grooming', 60),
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
arm.animation_data.action = bpy.data.actions.get('Grooming') or arm.animation_data.action
scene.frame_set(1)

# Save the blend file
bpy.ops.wm.save_mainfile(filepath=str(FULL_BLEND))
print(f"Saved updated blend file to {FULL_BLEND}")
