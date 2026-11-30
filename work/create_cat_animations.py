"""Create expressive feline animations for the sitting cat model on the cedar railing."""
import bpy
import mathutils
import math
from pathlib import Path

ROOT = Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
OUT = ROOT / 'balcony_output'
BLEND_PATH = OUT / 'reference_sitting_cat.blend'
EXPORT_PATH = OUT / 'animated_cat_sitting_on_rail.glb'
WEB_EXPORT_PATH = OUT / 'animated_cat_web.glb'

def rot_quat(base, euler_xyz):
    q = base.copy()
    q.rotate(mathutils.Euler(euler_xyz, 'XYZ'))
    return q

def smooth_step(t):
    t = max(0.0, min(1.0, t))
    return t * t * (3.0 - 2.0 * t)

def create_animations():
    print(f'Loading {BLEND_PATH}...')
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_PATH))
    scene = bpy.context.scene
    arm = bpy.data.objects.get('GLTF_created_0')
    assert arm is not None, 'Armature GLTF_created_0 not found!'

    for o in list(scene.objects):
        if o.name.startswith('Icosphere') or o.name.startswith('Review') or o.name.startswith('Front') or o.name.startswith('CatFocus'):
            bpy.data.objects.remove(o, do_unlink=True)

    # Ensure Grooming action is clean
    anim_data = arm.animation_data
    if anim_data.nla_tracks:
        track0 = anim_data.nla_tracks[0]
        track0.name = 'Grooming'
        if track0.strips:
            track0.strips[0].name = 'Grooming'
            act_groom = track0.strips[0].action
            act_groom.name = 'Grooming'
            arm.animation_data.action = act_groom

    # Frame 60 has the upright posture with head held high and eyes forward
    scene.frame_set(60)
    bpy.context.view_layer.update()

    base_pose = {}
    for pb in arm.pose.bones:
        base_pose[pb.name] = {
            'quat': pb.rotation_quaternion.copy(),
            'loc': pb.location.copy(),
            'scale': pb.scale.copy()
        }

    # -------------------------------------------------------------
    # Action 1: WatchTrains (144 frames / 6.0s at 24fps)
    # Head pans left to anticipate train, smoothly tracks right across
    # elevated railway, pauses with double blink & ear flick, returns.
    # Local bone Euler: X = Pitch (nod up/down), Y = Roll, Z = Yaw (left/right)
    # -------------------------------------------------------------
    print('Creating WatchTrains action...')
    old_act = bpy.data.actions.get('WatchTrains')
    if old_act:
        bpy.data.actions.remove(old_act)
    act_watch = bpy.data.actions.new(name='WatchTrains')
    arm.animation_data.action = act_watch

    num_frames = 144
    for f in range(0, num_frames + 1):
        u = f / num_frames

        # Breathing: subtle chest expansion
        breath = math.sin(u * math.pi * 6.0) * math.radians(1.6)
        chest = arm.pose.bones['j_chest_028_39']
        chest.rotation_quaternion = rot_quat(base_pose['j_chest_028_39']['quat'], (breath, 0, 0))
        chest.keyframe_insert(data_path='rotation_quaternion', frame=f)

        spine = arm.pose.bones['j_spine_3_04_15']
        spine.rotation_quaternion = rot_quat(base_pose['j_spine_3_04_15']['quat'], (breath * 0.6, 0, 0))
        spine.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Head turning: Z is yaw (+ = left, - = right), X is pitch (+ = up)
        if f <= 15:
            yaw, pitch = 0.0, 0.0
        elif f <= 45:
            t = smooth_step((f - 15) / 30.0)
            yaw = t * math.radians(24.0)     # Look left toward train approach
            pitch = t * math.radians(4.0)    # Slightly up toward viaduct
        elif f <= 95:
            t = smooth_step((f - 45) / 50.0)
            yaw = math.radians(24.0) - t * math.radians(48.0) # Track train across to right
            pitch = math.radians(4.0) + math.sin(t * math.pi) * math.radians(2.0)
        elif f <= 115:
            yaw = -math.radians(24.0)
            pitch = math.radians(4.0)
        else:
            t = smooth_step((f - 115) / 29.0)
            yaw = -(1.0 - t) * math.radians(24.0)
            pitch = (1.0 - t) * math.radians(4.0)

        head = arm.pose.bones['j_head_08_19']
        neck = arm.pose.bones['j_neck_1_07_18']
        head.rotation_quaternion = rot_quat(base_pose['j_head_08_19']['quat'], (pitch * 0.7, 0, yaw * 0.7))
        neck.rotation_quaternion = rot_quat(base_pose['j_neck_1_07_18']['quat'], (pitch * 0.3, 0, yaw * 0.3))
        head.keyframe_insert(data_path='rotation_quaternion', frame=f)
        neck.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Eyelid blink at f=98..108
        blink = 0.0
        if 98 <= f <= 108:
            blink_t = (f - 98) / 10.0
            blink = math.sin(blink_t * math.pi) * math.radians(24.0)
        for side in ['j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33']:
            b_eye = arm.pose.bones[side]
            b_eye.rotation_quaternion = rot_quat(base_pose[side]['quat'], (blink, 0, 0))
            b_eye.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Ear twitches
        ear_twitch_l, ear_twitch_r = 0.0, 0.0
        if 25 <= f <= 38:
            ear_twitch_l = math.sin((f - 25) / 13.0 * math.pi) * math.radians(10.0)
        if 100 <= f <= 112:
            ear_twitch_r = math.sin((f - 100) / 12.0 * math.pi) * math.radians(12.0)
        ear_l = arm.pose.bones['j_l_ear_020_31']
        ear_r = arm.pose.bones['j_r_ear_027_38']
        ear_l.rotation_quaternion = rot_quat(base_pose['j_l_ear_020_31']['quat'], (ear_twitch_l, 0, 0))
        ear_r.rotation_quaternion = rot_quat(base_pose['j_r_ear_027_38']['quat'], (ear_twitch_r, 0, 0))
        ear_l.keyframe_insert(data_path='rotation_quaternion', frame=f)
        ear_r.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Tail gentle wave
        for i in range(1, 7):
            bname = f'j_tail_{i}_{"04" + str(2+i)}_{53+i}'
            tb = arm.pose.bones[bname]
            phase = u * math.pi * 4.0 - i * 0.35
            tail_angle = math.sin(phase) * math.radians(3.0 + i * 1.8)
            tb.rotation_quaternion = rot_quat(base_pose[bname]['quat'], (tail_angle, 0, 0))
            tb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Pinned rest baseline at boundaries
        if f in (0, num_frames):
            for pb in arm.pose.bones:
                if pb.name not in ['j_chest_028_39', 'j_spine_3_04_15', 'j_head_08_19', 'j_neck_1_07_18',
                                  'j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33',
                                  'j_l_ear_020_31', 'j_r_ear_027_38',
                                  'j_tail_1_043_54', 'j_tail_2_044_55', 'j_tail_3_045_56',
                                  'j_tail_4_046_57', 'j_tail_5_047_58', 'j_tail_6_048_59']:
                    pb.rotation_quaternion = base_pose[pb.name]['quat']
                    pb.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # -------------------------------------------------------------
    # Action 2: AlertLook (120 frames / 5.0s at 24fps)
    # Head turns right toward balcony/visitor, inquisitive tilt,
    # perked ears, double affectionate blink, tail twitch.
    # -------------------------------------------------------------
    print('Creating AlertLook action...')
    old_act = bpy.data.actions.get('AlertLook')
    if old_act:
        bpy.data.actions.remove(old_act)
    act_alert = bpy.data.actions.new(name='AlertLook')
    arm.animation_data.action = act_alert

    num_frames = 120
    for f in range(0, num_frames + 1):
        u = f / num_frames

        breath = math.sin(u * math.pi * 4.0) * math.radians(1.8)
        chest = arm.pose.bones['j_chest_028_39']
        chest.rotation_quaternion = rot_quat(base_pose['j_chest_028_39']['quat'], (breath, 0, 0))
        chest.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Turning toward balcony: yaw < 0 (right), roll > 0 (curious tilt), pitch > 0 (chin lift)
        if f <= 22:
            t = smooth_step(f / 22.0)
            yaw = -t * math.radians(26.0)
            roll = t * math.radians(9.0)
            pitch = t * math.radians(6.0)
        elif f <= 85:
            yaw = -math.radians(26.0)
            roll = math.radians(9.0)
            pitch = math.radians(6.0)
        else:
            t = smooth_step((f - 85) / 35.0)
            yaw = -(1.0 - t) * math.radians(26.0)
            roll = (1.0 - t) * math.radians(9.0)
            pitch = (1.0 - t) * math.radians(6.0)

        head = arm.pose.bones['j_head_08_19']
        neck = arm.pose.bones['j_neck_1_07_18']
        head.rotation_quaternion = rot_quat(base_pose['j_head_08_19']['quat'], (pitch * 0.7, roll * 0.8, yaw * 0.7))
        neck.rotation_quaternion = rot_quat(base_pose['j_neck_1_07_18']['quat'], (pitch * 0.3, roll * 0.2, yaw * 0.3))
        head.keyframe_insert(data_path='rotation_quaternion', frame=f)
        neck.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Double affectionate blink
        blink = 0.0
        if 38 <= f <= 48:
            blink = math.sin((f - 38) / 10.0 * math.pi) * math.radians(24.0)
        elif 60 <= f <= 70:
            blink = math.sin((f - 60) / 10.0 * math.pi) * math.radians(24.0)
        for side in ['j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33']:
            b_eye = arm.pose.bones[side]
            b_eye.rotation_quaternion = rot_quat(base_pose[side]['quat'], (blink, 0, 0))
            b_eye.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Ears perked up
        ear_perk = smooth_step(min(f / 20.0, (120 - f) / 20.0)) * math.radians(8.0)
        ear_l = arm.pose.bones['j_l_ear_020_31']
        ear_r = arm.pose.bones['j_r_ear_027_38']
        ear_l.rotation_quaternion = rot_quat(base_pose['j_l_ear_020_31']['quat'], (-ear_perk, 0, 0))
        ear_r.rotation_quaternion = rot_quat(base_pose['j_r_ear_027_38']['quat'], (-ear_perk, 0, 0))
        ear_l.keyframe_insert(data_path='rotation_quaternion', frame=f)
        ear_r.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Tail tip twitch
        tail_twitch = math.sin(u * math.pi * 8.0) * math.radians(8.0) * smooth_step(u * 2.0 if u < 0.5 else (1.0 - u) * 2.0)
        for i in [4, 5, 6]:
            bname = f'j_tail_{i}_{"04" + str(2+i)}_{53+i}'
            tb = arm.pose.bones[bname]
            tb.rotation_quaternion = rot_quat(base_pose[bname]['quat'], (tail_twitch * (i - 3), 0, 0))
            tb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        if f in (0, num_frames):
            for pb in arm.pose.bones:
                if pb.name not in ['j_chest_028_39', 'j_head_08_19', 'j_neck_1_07_18',
                                  'j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33',
                                  'j_l_ear_020_31', 'j_r_ear_027_38',
                                  'j_tail_4_046_57', 'j_tail_5_047_58', 'j_tail_6_048_59']:
                    pb.rotation_quaternion = base_pose[pb.name]['quat']
                    pb.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # -------------------------------------------------------------
    # Action 3: CozyLoaf (144 frames / 6.0s at 24fps)
    # Sleepy eyes, head comfortably settled, deep purr breathing
    # across chest and spine, relaxed ears, tail curled on railing.
    # -------------------------------------------------------------
    print('Creating CozyLoaf action...')
    old_act = bpy.data.actions.get('CozyLoaf')
    if old_act:
        bpy.data.actions.remove(old_act)
    act_loaf = bpy.data.actions.new(name='CozyLoaf')
    arm.animation_data.action = act_loaf

    num_frames = 144
    for f in range(0, num_frames + 1):
        u = f / num_frames

        # Deep purring breaths (2 complete cycles)
        breath = math.sin(u * math.pi * 4.0) * math.radians(2.2)
        chest = arm.pose.bones['j_chest_028_39']
        chest.rotation_quaternion = rot_quat(base_pose['j_chest_028_39']['quat'], (breath, 0, 0))
        chest.keyframe_insert(data_path='rotation_quaternion', frame=f)

        spine = arm.pose.bones['j_spine_3_04_15']
        spine.rotation_quaternion = rot_quat(base_pose['j_spine_3_04_15']['quat'], (breath * 0.75, 0, 0))
        spine.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Head settles slightly down into shoulders
        head_tuck = -math.radians(3.5) + math.sin(u * math.pi * 4.0) * math.radians(0.8)
        head = arm.pose.bones['j_head_08_19']
        head.rotation_quaternion = rot_quat(base_pose['j_head_08_19']['quat'], (head_tuck, 0, 0))
        head.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Sleepy half-shut eyes + gentle blink
        sleepy_eyelid = math.radians(16.0)
        if 65 <= f <= 79:
            full_blink = math.sin((f - 65) / 14.0 * math.pi) * math.radians(9.0)
            sleepy_eyelid += full_blink
        for side in ['j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33']:
            b_eye = arm.pose.bones[side]
            b_eye.rotation_quaternion = rot_quat(base_pose[side]['quat'], (sleepy_eyelid, 0, 0))
            b_eye.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Relaxed ears
        for side, sign in [('j_l_ear_020_31', 1), ('j_r_ear_027_38', -1)]:
            ear = arm.pose.bones[side]
            ear.rotation_quaternion = rot_quat(base_pose[side]['quat'], (math.radians(4.0), 0, sign * math.radians(4.0)))
            ear.keyframe_insert(data_path='rotation_quaternion', frame=f)

        # Tail slow relaxed breathing curl
        for i in range(1, 7):
            bname = f'j_tail_{i}_{"04" + str(2+i)}_{53+i}'
            tb = arm.pose.bones[bname]
            phase = u * math.pi * 2.0 - i * 0.25
            tail_angle = math.sin(phase) * math.radians(1.5 + i * 0.8)
            tb.rotation_quaternion = rot_quat(base_pose[bname]['quat'], (tail_angle, 0, 0))
            tb.keyframe_insert(data_path='rotation_quaternion', frame=f)

        if f in (0, num_frames):
            for pb in arm.pose.bones:
                if pb.name not in ['j_chest_028_39', 'j_spine_3_04_15', 'j_head_08_19',
                                  'j_l_upper_eyelid_015_26', 'j_r_upper_eyelid_022_33',
                                  'j_l_ear_020_31', 'j_r_ear_027_38',
                                  'j_tail_1_043_54', 'j_tail_2_044_55', 'j_tail_3_045_56',
                                  'j_tail_4_046_57', 'j_tail_5_047_58', 'j_tail_6_048_59']:
                    pb.rotation_quaternion = base_pose[pb.name]['quat']
                    pb.keyframe_insert(data_path='rotation_quaternion', frame=f)

    # -------------------------------------------------------------
    # Setup NLA Tracks for multi-action glTF export
    # -------------------------------------------------------------
    print('Setting up NLA tracks...')
    while len(arm.animation_data.nla_tracks) > 1:
        arm.animation_data.nla_tracks.remove(arm.animation_data.nla_tracks[-1])

    track_watch = arm.animation_data.nla_tracks.new()
    track_watch.name = 'WatchTrains'
    track_watch.strips.new('WatchTrains', 0, act_watch)

    track_alert = arm.animation_data.nla_tracks.new()
    track_alert.name = 'AlertLook'
    track_alert.strips.new('AlertLook', 0, act_alert)

    track_loaf = arm.animation_data.nla_tracks.new()
    track_loaf.name = 'CozyLoaf'
    track_loaf.strips.new('CozyLoaf', 0, act_loaf)

    # Clear active action so exporter uses all NLA tracks cleanly
    arm.animation_data.action = None

    print(f'NLA tracks: {[t.name for t in arm.animation_data.nla_tracks]}')

    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm

    cat_meshes = [o for o in scene.objects if o.type == 'MESH' and o.name.startswith('Object_')]
    for m in cat_meshes:
        m.select_set(True)

    print(f'Exporting to {EXPORT_PATH}...')
    bpy.ops.export_scene.gltf(
        filepath=str(EXPORT_PATH),
        export_format='GLB',
        use_selection=True,
        export_animations=True,
        export_cameras=False,
        export_lights=False
    )
    print(f'Exported {EXPORT_PATH} ({EXPORT_PATH.stat().st_size} bytes)')

    import shutil
    shutil.copyfile(EXPORT_PATH, WEB_EXPORT_PATH)
    print(f'Copied to {WEB_EXPORT_PATH}')

    bpy.ops.wm.save_mainfile()
    print('SUCCESS!')

create_animations()
