"""Test portrait light at eye level (Z=2.05) with 3.5W."""
import bpy, mathutils, math
from pathlib import Path

ROOT = Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
FULL_BLEND = ROOT / 'balcony_output' / 'balcony_with_living_railway_sitting_cat.blend'
REF_BLEND = ROOT / 'balcony_output' / 'reference_sitting_cat.blend'
OUT_DIR = ROOT / 'balcony_output' / 'cat_anim_review'

bpy.ops.wm.open_mainfile(filepath=str(FULL_BLEND))
scene = bpy.context.scene

# Load new feline actions
with bpy.data.libraries.load(str(REF_BLEND), link=False) as (data_from, data_to):
    data_to.actions = [a for a in data_from.actions if a in ['WatchTrains', 'AlertLook', 'CozyLoaf']]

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

# Remove any existing CatFacePortraitLight
for obj in list(bpy.data.objects):
    if 'CatFacePortraitLight' in obj.name:
        bpy.data.objects.remove(obj, do_unlink=True)
for l in list(bpy.data.lights):
    if 'CatFacePortraitLight' in l.name:
        bpy.data.lights.remove(l, do_unlink=True)

# Add invisible point light
light_data = bpy.data.lights.new(name='CatFacePortraitLight', type='POINT')
light_data.energy = 3.5 # Watts
light_data.color = (1.0, 0.89, 0.76) # Soft peach-gold
light_data.shadow_soft_size = 0.20 # Soft wrap-around
light_obj = bpy.data.objects.new('CatFacePortraitLight', light_data)
# Place light ~35cm in front of muzzle/eyes: X=0.45, Y=1.95, Z=2.06
light_obj.location = (0.45, 1.95, 2.06)
scene.collection.objects.link(light_obj)

scene.render.engine = 'CYCLES'
scene.cycles.device = 'CPU'
scene.cycles.samples = 16
scene.render.resolution_x = 900
scene.render.resolution_y = 600

arm = bpy.data.objects.get('GLTF_created_0')

# Render Grooming frame 60
act_groom = bpy.data.actions.get('Take 001.001')
if act_groom:
    arm.animation_data.action = act_groom
    scene.frame_set(60)
    bpy.context.view_layer.update()
    out_path = OUT_DIR / "test_grooming_eyelevel_3_5w.png"
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {out_path}")

# Render AlertLook frame 45
act_alert = bpy.data.actions.get('AlertLook')
if act_alert:
    arm.animation_data.action = act_alert
    scene.frame_set(45)
    bpy.context.view_layer.update()
    out_path = OUT_DIR / "test_alert_eyelevel_3_5w.png"
    scene.render.filepath = str(out_path)
    bpy.ops.render.render(write_still=True)
    print(f"Rendered {out_path}")
