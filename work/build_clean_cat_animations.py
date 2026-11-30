"""Build clean, stable feline animations with identical channel structures based on Take 001."""
import bpy, mathutils, math
from pathlib import Path

ROOT = Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
OUT = ROOT / 'balcony_output'
SOURCE_GLB = OUT / 'an_animated_cat.glb'
TARGET_GLB = OUT / 'animated_cat_sitting_on_rail.glb'
TARGET_WEB_GLB = OUT / 'animated_cat_web.glb'

def smooth_step(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)

def rot_quat(base, euler_xyz):
    q = base.copy()
    q.rotate(mathutils.Euler(euler_xyz, 'XYZ'))
    return q

def build():
    print(f"Loading {SOURCE_GLB}...")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(SOURCE_GLB))

    arm = next(o for o in bpy.context.scene.objects if o.type == 'ARMATURE')
    scene = bpy.context.scene

    # Remove empty helper parents, keeping transforms
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    if arm.parent:
        bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')

    for o in list(scene.objects):
        if o.type == 'EMPTY' or o.name.startswith('Icosphere'):
            bpy.data.objects.remove(o, do_unlink=True)

    # Clean action: Take 001
    act_orig = bpy.data.actions.get('Take 001')
    assert act_orig is not None, "Take 001 not found!"

    # Create Grooming from Take 001
    act_groom = act_orig.copy()
    act_groom.name = 'Grooming'

    # Record frame 0 pose for all bones (both paws down on the rail)
    scene.frame_set(0)
    bpy.context.view_layer.update()
    f0_pose = {}
    for pb in arm.pose.bones:
        f0_pose[pb.name] = {
            'loc': pb.location.copy(),
            'quat': pb.rotation_quaternion.copy(),
            'scale': pb.scale.copy()
        }

    # Head lifted upright forward-facing pose based on f0
    # In f0, head is looking down towards paw. Rotating pitch up makes it look forward!
    neck_upright = rot_quat(f0_pose['j_neck_1_07_18']['quat'], (math.radians(16.0), 0, 0))
    head_upright = rot_quat(f0_pose['j_head_08_19']['quat'], (math.radians(22.0), 0, 0))
    jaw_closed = f0_pose['j_jaw_09_20']['quat'].copy()

    # Bones associated with the right foreleg / paw:
    r_arm_bones = [
        'j_r_humerous_037_48',
        'j_r_elbow_038_49',
        'j_r_forearm_042_53',
        'j_r_wrist_039_50',
        'j_r_palm_040_51',
        'j_r_finger_041_52'
    ]

    def create_grounded_action(name):
        act = act_orig.copy()
        act.name = name
        arm.animation_data.action = act
        # In this action, lock the right arm/paw to f0 (both paws grounded on rail)
        # for every frame in range 0..144
        for f in range(0, 145):
            scene.frame_set(f)
            # Lock right arm to grounded pose:
            for bname in r_arm_bones:
                pb = arm.pose.bones[bname]
                pb.rotation_quaternion = f0_pose[bname]['quat'].copy()
                pb.location = f0_pose[bname]['loc'].copy()
                pb.scale = f0_pose[bname]['scale'].copy()
                pb.keyframe_insert(data_path='rotation_quaternion', frame=f)
                pb.keyframe_insert(data_path='location', frame=f)
                pb.keyframe_insert(data_path='scale', frame=f)

            # Root bones must NOT be keyed, exactly like Grooming (Take 001)
            pass
        return act

    # 1. Action: WatchTrains
    print("Authoring WatchTrains...")
    act_watch = create_grounded_action('WatchTrains')
    arm.animation_data.action = act_watch
    for f in range(0, 145):
        u = f / 144.0
        # Breathing chest expansion
        breath = math.sin(u * math.pi * 6.0) * math.radians(1.4)
        chest = arm.pose.bones['j_chest_028_39']
        chest.rotation_quaternion = rot_quat(f0_pose['j_chest_028_39']['quat'], (breath, 0, 0))
        chest.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Head yaw tracking: look left, track right, return
        if f <= 15:
            yaw, pitch = 0.0, 0.0
        elif f <= 45:
            t = smooth_step((f - 15) / 30.0)
            yaw = t * math.radians(22.0)
            pitch = t * math.radians(3.0)
        elif f <= 95:
            t = smooth_step((f - 45) / 50.0)
            yaw = math.radians(22.0) - t * math.radians(44.0)
            pitch = math.radians(3.0) + math.sin(t * math.pi) * math.radians(2.0)
        elif f <= 115:
            yaw = -math.radians(22.0)
            pitch = math.radians(3.0)
        else:
            t = smooth_step((f - 115) / 29.0)
            yaw = -(1.0 - t) * math.radians(22.0)
            pitch = (1.0 - t) * math.radians(3.0)

        head = arm.pose.bones['j_head_08_19']
        head.rotation_quaternion = rot_quat(head_upright, (pitch, 0, yaw))
        head.keyframe_insert(data_path='rotation_quaternion', frame=f)

        neck = arm.pose.bones['j_neck_1_07_18']
        neck.rotation_quaternion = rot_quat(neck_upright, (pitch * 0.3, 0, yaw * 0.4))
        neck.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Subtle ear flick during tracking
        ear_flick = math.sin(smooth_step(max(0.0, min(1.0, (f - 85) / 10.0))) * math.pi) * math.radians(8.0) if 85 <= f <= 95 else 0.0
        l_ear = arm.pose.bones['j_l_ear_020_31']
        l_ear.rotation_quaternion = rot_quat(f0_pose['j_l_ear_020_31']['quat'], (0, 0, ear_flick))
        l_ear.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Gentle tail sway
        tail_sway = math.sin(u * math.pi * 4.0) * math.radians(10.0)
        for i in range(1, 7):
            tname = f'j_tail_{i}_0{42+i}_{53+i}'
            if tname in arm.pose.bones:
                tb = arm.pose.bones[tname]
                tb.rotation_quaternion = rot_quat(f0_pose[tname]['quat'], (tail_sway * 0.18 * i, 0, 0))
                tb.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # 2. Action: AlertLook
    print("Authoring AlertLook...")
    act_alert = create_grounded_action('AlertLook')
    arm.animation_data.action = act_alert
    for f in range(0, 145):
        u = f / 144.0
        # Inquisitive head tilt toward visitor / camera
        if f <= 20:
            t = smooth_step(f / 20.0)
            roll = t * math.radians(14.0)
            pitch = t * math.radians(6.0)
            yaw = t * math.radians(8.0)
        elif f <= 110:
            roll = math.radians(14.0) + math.sin((f - 20) / 90.0 * math.pi * 2.0) * math.radians(2.0)
            pitch = math.radians(6.0)
            yaw = math.radians(8.0)
        else:
            t = smooth_step((f - 110) / 34.0)
            roll = (1.0 - t) * math.radians(14.0)
            pitch = (1.0 - t) * math.radians(6.0)
            yaw = (1.0 - t) * math.radians(8.0)

        head = arm.pose.bones['j_head_08_19']
        head.rotation_quaternion = rot_quat(head_upright, (pitch, roll, yaw))
        head.keyframe_insert(data_path='rotation_quaternion', frame=f)

        neck = arm.pose.bones['j_neck_1_07_18']
        neck.rotation_quaternion = rot_quat(neck_upright, (pitch * 0.4, roll * 0.3, yaw * 0.3))
        neck.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Perked forward ears
        ears_perk = math.radians(6.0)
        for ename in ['j_l_ear_020_31', 'j_r_ear_027_38']:
            eb = arm.pose.bones[ename]
            eb.rotation_quaternion = rot_quat(f0_pose[ename]['quat'], (ears_perk, 0, 0))
            eb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Double blink at frame 45-60
        blink = 0.0
        if 45 <= f <= 52:
            blink = math.sin((f - 45) / 7.0 * math.pi) * math.radians(28.0)
        elif 56 <= f <= 63:
            blink = math.sin((f - 56) / 7.0 * math.pi) * math.radians(28.0)

        for eyename in ['j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33']:
            eyeb = arm.pose.bones[eyename]
            eyeb.rotation_quaternion = rot_quat(f0_pose[eyename]['quat'], (0, blink, 0))
            eyeb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Tail-tip twitch
        tail_tip = math.sin(u * math.pi * 8.0) * math.radians(12.0)
        t6 = arm.pose.bones['j_tail_6_048_59']
        t6.rotation_quaternion = rot_quat(f0_pose['j_tail_6_048_59']['quat'], (tail_tip, 0, 0))
        t6.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # 3. Action: CozyLoaf
    print("Authoring CozyLoaf...")
    act_loaf = create_grounded_action('CozyLoaf')
    arm.animation_data.action = act_loaf
    for f in range(0, 145):
        u = f / 144.0
        # Deep purring breathing
        breath = math.sin(u * math.pi * 6.0) * math.radians(2.2)
        chest = arm.pose.bones['j_chest_028_39']
        chest.rotation_quaternion = rot_quat(f0_pose['j_chest_028_39']['quat'], (breath, 0, 0))
        chest.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Head settles slightly lower and relaxed
        relax_head = rot_quat(head_upright, (math.radians(-6.0) + breath * 0.4, 0, 0))
        head = arm.pose.bones['j_head_08_19']
        head.rotation_quaternion = relax_head
        head.keyframe_insert(data_path='rotation_quaternion', frame=f)

        relax_neck = rot_quat(neck_upright, (math.radians(-4.0) + breath * 0.3, 0, 0))
        neck = arm.pose.bones['j_neck_1_07_18']
        neck.rotation_quaternion = relax_neck
        neck.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Sleepy half-shut eyelids
        sleepy = math.radians(18.0) + math.sin(u * math.pi * 2.0) * math.radians(4.0)
        for eyename in ['j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33']:
            eyeb = arm.pose.bones[eyename]
            eyeb.rotation_quaternion = rot_quat(f0_pose[eyename]['quat'], (0, sleepy, 0))
            eyeb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Relaxed ears sideways
        for ename in ['j_l_ear_020_31', 'j_r_ear_027_38']:
            eb = arm.pose.bones[ename]
            eb.rotation_quaternion = rot_quat(f0_pose[ename]['quat'], (math.radians(-6.0), 0, 0))
            eb.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # Set scale and rotation on the armature to domestic cat sitting on railing
    arm.scale = (0.036, 0.036, 0.036)
    arm.rotation_mode = 'XYZ'
    arm.rotation_euler = (0, 0, math.radians(220))
    arm.location = (0, 0, 0)
    arm.update_tag()
    scene.frame_set(1)
    scene.frame_set(0)
    bpy.context.view_layer.update()

    # Re-ground at Z=0 and center at origin using evaluated deformed mesh
    dg = bpy.context.evaluated_depsgraph_get()
    body_mesh = bpy.data.objects['Object_12']
    eval_obj = body_mesh.evaluated_get(dg)
    eval_mesh = eval_obj.to_mesh()
    verts = [eval_obj.matrix_world @ v.co for v in eval_mesh.vertices]
    min_z = min(v.z for v in verts)
    min_y = min(v.y for v in verts)
    max_y = max(v.y for v in verts)
    min_x = min(v.x for v in verts)
    max_x = max(v.x for v in verts)
    eval_obj.to_mesh_clear()

    print(f"Deformed bounds before grounding: Z_min={min_z:.4f}, Y_center={(min_y+max_y)/2:.4f}, X_center={(min_x+max_x)/2:.4f}")
    arm.location.z -= min_z
    arm.location.y -= (min_y + max_y) / 2
    arm.location.x -= (min_x + max_x) / 2
    arm.update_tag()
    scene.frame_set(1)
    scene.frame_set(0)
    bpy.context.view_layer.update()

    # Verify post-grounding bounds
    dg = bpy.context.evaluated_depsgraph_get()
    eval_obj = body_mesh.evaluated_get(dg)
    eval_mesh = eval_obj.to_mesh()
    verts_post = [eval_obj.matrix_world @ v.co for v in eval_mesh.vertices]
    eval_obj.to_mesh_clear()
    print(f"Post-grounding bounds: Z=[{min(v.z for v in verts_post):.4f}, {max(v.z for v in verts_post):.4f}], X=[{min(v.x for v in verts_post):.4f}, {max(v.x for v in verts_post):.4f}], Y=[{min(v.y for v in verts_post):.4f}, {max(v.y for v in verts_post):.4f}]")

    # Remove the original Take 001 action so only our 4 named actions remain
    old_take = bpy.data.actions.get('Take 001')
    if old_take:
        bpy.data.actions.remove(old_take)

    for act in [act_groom, act_watch, act_alert, act_loaf]:
        act.use_fake_user = True

    print("Final actions to export:", [a.name for a in bpy.data.actions])

    # Clear NLA tracks completely!
    if arm.animation_data:
        while arm.animation_data.nla_tracks:
            arm.animation_data.nla_tracks.remove(arm.animation_data.nla_tracks[-1])

    # Select armature and meshes
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    cat_meshes = [o for o in scene.objects if o.type == 'MESH']
    for m in cat_meshes:
        m.select_set(True)
    bpy.context.view_layer.objects.active = arm

    # Export using ACTIONS mode with NO NLA strips
    print(f"Exporting clean GLB to {TARGET_GLB}...")
    bpy.ops.export_scene.gltf(
        filepath=str(TARGET_GLB),
        export_format='GLB',
        use_selection=True,
        export_animations=True,
        export_animation_mode='ACTIONS',
        export_nla_strips=False,
        export_optimize_animation_size=True
    )
    print(f"Exported {TARGET_GLB} ({TARGET_GLB.stat().st_size} bytes)")

    import shutil
    shutil.copyfile(TARGET_GLB, TARGET_WEB_GLB)
    print(f"Copied to {TARGET_WEB_GLB}")

    # Save to reference blend as well
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'reference_sitting_cat.blend'))
    print("Saved reference_sitting_cat.blend successfully!")

build()
