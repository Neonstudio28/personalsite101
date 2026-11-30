"""Build perfect upright sitting cat with 4 feline behaviors and merge into single GLB."""
import bpy, mathutils, math, struct, json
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

    # Clean base action: Take 001
    act_orig = bpy.data.actions.get('Take 001')
    assert act_orig is not None, "Take 001 not found!"

    # 1. Grooming action (Take 001)
    act_groom = act_orig.copy()
    act_groom.name = 'Grooming'

    # Record frame 0 pose for all bones (both paws down on the rail)
    arm.animation_data.action = act_orig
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
    neck_upright = rot_quat(f0_pose['j_neck_1_07_18']['quat'], (math.radians(16.0), 0, 0))
    head_upright = rot_quat(f0_pose['j_head_08_19']['quat'], (math.radians(22.0), 0, 0))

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
        return act

    # 2. WatchTrains action
    print("Authoring WatchTrains...")
    act_watch = create_grounded_action('WatchTrains')
    arm.animation_data.action = act_watch
    for f in range(0, 145):
        u = f / 144.0
        breath = math.sin(u * math.pi * 6.0) * math.radians(1.4)
        chest = arm.pose.bones['j_chest_028_39']
        chest.rotation_quaternion = rot_quat(f0_pose['j_chest_028_39']['quat'], (breath, 0, 0))
        chest.keyframe_insert(data_path='rotation_quaternion', frame=f)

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

        ear_flick = math.sin(smooth_step(max(0.0, min(1.0, (f - 85) / 10.0))) * math.pi) * math.radians(8.0) if 85 <= f <= 95 else 0.0
        l_ear = arm.pose.bones['j_l_ear_020_31']
        l_ear.rotation_quaternion = rot_quat(f0_pose['j_l_ear_020_31']['quat'], (0, 0, ear_flick))
        l_ear.keyframe_insert(data_path='rotation_quaternion', frame=f)

        tail_sway = math.sin(u * math.pi * 4.0) * math.radians(10.0)
        for i in range(1, 7):
            tname = f'j_tail_{i}_0{42+i}_{53+i}'
            if tname in arm.pose.bones:
                tb = arm.pose.bones[tname]
                tb.rotation_quaternion = rot_quat(f0_pose[tname]['quat'], (tail_sway * 0.18 * i, 0, 0))
                tb.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # 3. AlertLook action
    print("Authoring AlertLook...")
    act_alert = create_grounded_action('AlertLook')
    arm.animation_data.action = act_alert
    for f in range(0, 145):
        u = f / 144.0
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

        ears_perk = math.radians(6.0)
        for ename in ['j_l_ear_020_31', 'j_r_ear_027_38']:
            eb = arm.pose.bones[ename]
            eb.rotation_quaternion = rot_quat(f0_pose[ename]['quat'], (ears_perk, 0, 0))
            eb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        blink = 0.0
        if 45 <= f <= 52:
            blink = math.sin((f - 45) / 7.0 * math.pi) * math.radians(28.0)
        elif 56 <= f <= 63:
            blink = math.sin((f - 56) / 7.0 * math.pi) * math.radians(28.0)

        for eyename in ['j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33']:
            eyeb = arm.pose.bones[eyename]
            eyeb.rotation_quaternion = rot_quat(f0_pose[eyename]['quat'], (0, blink, 0))
            eyeb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        tail_tip = math.sin(u * math.pi * 8.0) * math.radians(12.0)
        t6 = arm.pose.bones['j_tail_6_048_59']
        t6.rotation_quaternion = rot_quat(f0_pose['j_tail_6_048_59']['quat'], (tail_tip, 0, 0))
        t6.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # 4. CozyLoaf action
    print("Authoring CozyLoaf...")
    act_loaf = create_grounded_action('CozyLoaf')
    arm.animation_data.action = act_loaf
    for f in range(0, 145):
        u = f / 144.0
        breath = math.sin(u * math.pi * 6.0) * math.radians(2.2)
        chest = arm.pose.bones['j_chest_028_39']
        chest.rotation_quaternion = rot_quat(f0_pose['j_chest_028_39']['quat'], (breath, 0, 0))
        chest.keyframe_insert(data_path='rotation_quaternion', frame=f)

        relax_head = rot_quat(head_upright, (math.radians(-6.0) + breath * 0.4, 0, 0))
        head = arm.pose.bones['j_head_08_19']
        head.rotation_quaternion = relax_head
        head.keyframe_insert(data_path='rotation_quaternion', frame=f)

        relax_neck = rot_quat(neck_upright, (math.radians(-4.0) + breath * 0.3, 0, 0))
        neck = arm.pose.bones['j_neck_1_07_18']
        neck.rotation_quaternion = relax_neck
        neck.keyframe_insert(data_path='rotation_quaternion', frame=f)

        sleepy = math.radians(18.0) + math.sin(u * math.pi * 2.0) * math.radians(4.0)
        for eyename in ['j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33']:
            eyeb = arm.pose.bones[eyename]
            eyeb.rotation_quaternion = rot_quat(f0_pose[eyename]['quat'], (0, sleepy, 0))
            eyeb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        for ename in ['j_l_ear_020_31', 'j_r_ear_027_38']:
            eb = arm.pose.bones[ename]
            eb.rotation_quaternion = rot_quat(f0_pose[ename]['quat'], (math.radians(-6.0), 0, 0))
            eb.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # Scale and orient armature
    # Angle 220 degrees faces into the balcony toward hero camera
    arm.scale = (0.036, 0.036, 0.036)
    arm.rotation_mode = 'XYZ'
    arm.rotation_euler = (0, 0, math.radians(220))
    arm.location = (0, 0, 0)
    bpy.context.view_layer.update()

    # Grounding adjustment:
    # Under scale 0.036 and rot 220, minimum deformed vertex Z across all frames is ~ -0.021m
    # We set arm.location.z = +0.021m so min Z is exactly 0.000m (planted solidly on rail surface)
    # And center X and Y at origin:
    arm.location.z = 0.0210
    arm.location.x = -0.0688
    arm.location.y = 0.0537
    bpy.context.view_layer.update()

    # Remove the original Take 001 action
    if act_orig:
        bpy.data.actions.remove(act_orig)

    actions = [
        ('Grooming', act_groom),
        ('WatchTrains', act_watch),
        ('AlertLook', act_alert),
        ('CozyLoaf', act_loaf)
    ]

    for name, act in actions:
        act.use_fake_user = True

    # Clear NLA tracks
    if arm.animation_data:
        while arm.animation_data.nla_tracks:
            arm.animation_data.nla_tracks.remove(arm.animation_data.nla_tracks[-1])

    # Select armature and meshes
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    for m in [o for o in scene.objects if o.type == 'MESH']:
        m.select_set(True)
    bpy.context.view_layer.objects.active = arm

    # Export each action individually using ACTIVE_ACTIONS mode
    # This completely avoids Blender 5.2's multi-action compounding bug!
    temp_glbs = []
    for name, act in actions:
        arm.animation_data.action = act
        scene.frame_set(0)
        bpy.context.view_layer.update()
        temp_path = OUT / f'temp_cat_{name}.glb'
        print(f"Exporting individual action {name} to {temp_path}...")
        bpy.ops.export_scene.gltf(
            filepath=str(temp_path),
            export_format='GLB',
            use_selection=True,
            export_animations=True,
            export_animation_mode='ACTIVE_ACTIONS',
            export_optimize_animation_size=False,
            export_anim_slide_to_zero=True
        )
        temp_glbs.append((temp_path, name))

    # Now merge all actions into TARGET_GLB using our robust binary merger
    print("Merging all 4 actions into final target GLB...")
    def read_glb(p):
        with open(p, 'rb') as f:
            magic, ver, length = struct.unpack('<4sII', f.read(12))
            chunk_len, chunk_type = struct.unpack('<II', f.read(8))
            gltf = json.loads(f.read(chunk_len).decode('utf-8'))
            bin_len, bin_type = struct.unpack('<II', f.read(8))
            bin_data = f.read(bin_len)
            return gltf, bytearray(bin_data)

    base_path, base_name = temp_glbs[0]
    base_gltf, base_bin = read_glb(base_path)
    base_gltf['animations'][0]['name'] = base_name

    for extra_path, anim_name in temp_glbs[1:]:
        extra_gltf, extra_bin = read_glb(extra_path)
        extra_anim = extra_gltf['animations'][0]
        extra_anim['name'] = anim_name

        used_acc_ids = set()
        for s in extra_anim['samplers']:
            used_acc_ids.add(s['input'])
            used_acc_ids.add(s['output'])

        used_bv_ids = set()
        for aid in used_acc_ids:
            used_bv_ids.add(extra_gltf['accessors'][aid]['bufferView'])

        padding = (4 - (len(base_bin) % 4)) % 4
        base_bin.extend(b'\x00' * padding)
        bin_offset = len(base_bin)
        base_bin.extend(extra_bin)

        bv_map = {}
        for old_bv_id in sorted(used_bv_ids):
            new_bv_id = len(base_gltf['bufferViews'])
            bv = extra_gltf['bufferViews'][old_bv_id].copy()
            bv['byteOffset'] = bv.get('byteOffset', 0) + bin_offset
            bv['buffer'] = 0
            base_gltf['bufferViews'].append(bv)
            bv_map[old_bv_id] = new_bv_id

        acc_map = {}
        for old_acc_id in sorted(used_acc_ids):
            new_acc_id = len(base_gltf['accessors'])
            acc = extra_gltf['accessors'][old_acc_id].copy()
            acc['bufferView'] = bv_map[acc['bufferView']]
            base_gltf['accessors'].append(acc)
            acc_map[old_acc_id] = new_acc_id

        for s in extra_anim['samplers']:
            s['input'] = acc_map[s['input']]
            s['output'] = acc_map[s['output']]

        base_gltf['animations'].append(extra_anim)

    base_gltf['buffers'][0]['byteLength'] = len(base_bin)

    json_bytes = json.dumps(base_gltf, separators=(',', ':')).encode('utf-8')
    json_pad = (4 - (len(json_bytes) % 4)) % 4
    json_bytes += b' ' * json_pad
    bin_pad = (4 - (len(base_bin) % 4)) % 4
    base_bin.extend(b'\x00' * bin_pad)

    total_len = 12 + 8 + len(json_bytes) + 8 + len(base_bin)
    with open(TARGET_GLB, 'wb') as f:
        f.write(struct.pack('<4sII', b'glTF', 2, total_len))
        f.write(struct.pack('<II', len(json_bytes), 0x4E4F534A))
        f.write(json_bytes)
        f.write(struct.pack('<II', len(base_bin), 0x004E4942))
        f.write(base_bin)

    print(f"Exported clean {TARGET_GLB} ({total_len} bytes)")

    import shutil
    shutil.copyfile(TARGET_GLB, TARGET_WEB_GLB)
    print(f"Copied to {TARGET_WEB_GLB}")

    # Clean up temp GLBs
    for p, _ in temp_glbs:
        if p.exists(): p.unlink()

    # Save reference sitting cat blend
    arm.animation_data.action = act_groom
    scene.frame_set(0)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / 'reference_sitting_cat.blend'))
    print("Saved reference_sitting_cat.blend successfully!")

if __name__ == '__main__':
    build()
