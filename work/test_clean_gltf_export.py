"""Test exporting multiple clean actions without NLA compounding."""
import bpy, struct, json
from pathlib import Path

ROOT = Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
REF_CAT = ROOT / 'balcony_output' / 'reference_sitting_cat.blend'
TEST_GLB = ROOT / 'balcony_output' / 'test_clean_export.glb'

bpy.ops.wm.open_mainfile(filepath=str(REF_CAT))
arm = bpy.data.objects.get('GLTF_created_0')

# Clear NLA tracks so they cannot compound
if arm.animation_data:
    while arm.animation_data.nla_tracks:
        arm.animation_data.nla_tracks.remove(arm.animation_data.nla_tracks[-1])

print("Actions in file:", [a.name for a in bpy.data.actions])

# Select only armature and its mesh children
bpy.ops.object.select_all(action='DESELECT')
arm.select_set(True)
for c in arm.children:
    if c.type == 'MESH':
        c.select_set(True)
bpy.context.view_layer.objects.active = arm

bpy.ops.export_scene.gltf(
    filepath=str(TEST_GLB),
    export_format='GLB',
    use_selection=True,
    export_animations=True,
    export_animation_mode='ACTIONS',
    export_nla_strips=False,
    export_optimize_animation_size=True
)

print(f"Exported to {TEST_GLB} ({TEST_GLB.stat().st_size} bytes)")

# Now inspect the exported GLB JSON
with open(TEST_GLB, 'rb') as f:
    magic, ver, length = struct.unpack('<4sII', f.read(12))
    chunk_len, chunk_type = struct.unpack('<II', f.read(8))
    gltf = json.loads(f.read(chunk_len).decode('utf-8'))
    bin_data = f.read()

nodes = gltf['nodes']
accessors = gltf['accessors']
buffer_views = gltf['bufferViews']

def get_data(acc_id):
    acc = accessors[acc_id]
    bv = buffer_views[acc['bufferView']]
    offset = bv.get('byteOffset', 0) + acc.get('byteOffset', 0)
    count = acc['count']
    if acc['type'] == 'VEC3':
        vals = struct.unpack(f'<{count*3}f', bin_data[offset:offset+count*12])
        return [vals[i*3:(i+1)*3] for i in range(count)]
    elif acc['type'] == 'VEC4':
        vals = struct.unpack(f'<{count*4}f', bin_data[offset:offset+count*16])
        return [vals[i*4:(i+1)*4] for i in range(count)]
    return []

print(f"Total animations in GLB: {len(gltf.get('animations', []))}")
for anim in gltf.get('animations', []):
    print(f"=== Anim: {anim['name']} ===")
    for ch in anim['channels']:
        target = ch['target']
        nname = nodes[target['node']]['name']
        if any(k in nname.lower() for k in ['root', 'body']):
            s = anim['samplers'][ch['sampler']]
            vals = get_data(s['output'])
            val0 = vals[0] if vals else None
            val_last = vals[-1] if vals else None
            print(f"  {nname} -> {target['path']}: count={len(vals)}, val0={val0}, last={val_last}")
