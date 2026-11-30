"""Integrate the animated cat model onto the railing and export web assets."""
import bpy, sys, json, struct, hashlib, math
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'balcony_output'
REF_CAT = OUT / 'reference_sitting_cat.blend'
ANIM_SOURCE = OUT / 'an_animated_cat.blend'
OFFSET = Vector((0.90, 2.70, 1.585))
REVISION = 'animated-black-cat-v1'

def setup_reference_sitting_cat():
    print("Setting up reference_sitting_cat.blend...")
    bpy.ops.wm.open_mainfile(filepath=str(REF_CAT))
    scene = bpy.context.scene

    # Remove any existing cat objects
    cat_col = bpy.data.collections.get('01 | Compact sleeping reference cat')
    if not cat_col:
        cat_col = bpy.data.collections.new('01 | Compact sleeping reference cat')
        scene.collection.children.link(cat_col)
        
    for o in list(cat_col.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for o in list(scene.objects):
        if not o.name.startswith(('Warm', 'Cool', 'Soft', 'Camera', 'Railing')):
            bpy.data.objects.remove(o, do_unlink=True)

    # Append from an_animated_cat.blend
    with bpy.data.libraries.load(str(ANIM_SOURCE), link=False) as (data_from, data_to):
        data_to.objects = [name for name in data_from.objects if name != 'Icosphere']
        data_to.actions = data_from.actions

    for o in data_to.objects:
        cat_col.objects.link(o)

    arm = next(o for o in data_to.objects if o.type == 'ARMATURE')
    
    # Unparent armature keeping transform
    bpy.ops.object.select_all(action='DESELECT')
    arm.select_set(True)
    bpy.context.view_layer.objects.active = arm
    if arm.parent:
        bpy.ops.object.parent_clear(type='CLEAR_KEEP_TRANSFORM')

    # Remove empty parent objects
    for e in [o for o in list(scene.objects) if o.type == 'EMPTY']:
        bpy.data.objects.remove(e, do_unlink=True)

    # Assign action
    if data_to.actions and not arm.animation_data:
        arm.animation_data_create()
    if data_to.actions:
        arm.animation_data.action = data_to.actions[0]

    # Configure transform:
    # Scale ~0.036 gives height ~0.58m
    arm.scale = (0.036, 0.036, 0.036)
    arm.rotation_mode = 'XYZ'
    # Angle 220 degrees faces hero camera with front paws on rail
    arm.rotation_euler = (0, 0, math.radians(220))
    arm.location = (0, 0, 0)
    bpy.context.view_layer.update()

    # Re-ground at Z = 0 on railing and center
    cat_meshes = [o for o in scene.objects if o.type == 'MESH' and not o.name.startswith('Railing')]
    coords = [o.matrix_world @ Vector(c) for o in cat_meshes for c in o.bound_box]
    min_z = min(v.z for v in coords)
    min_y = min(v.y for v in coords)
    max_y = max(v.y for v in coords)
    min_x = min(v.x for v in coords)
    max_x = max(v.x for v in coords)

    arm.location.z -= min_z
    arm.location.y -= (min_y + max_y) / 2
    arm.location.x -= (min_x + max_x) / 2
    bpy.context.view_layer.update()

    bpy.ops.wm.save_mainfile()
    print("reference_sitting_cat.blend saved successfully!")
    return arm

def export_animated_cat_glb(arm):
    print("Exporting animated_cat_web.glb...")
    # Duplicate arm for export with balcony offset
    export_arm = arm.copy()
    export_arm.data = arm.data.copy()
    export_arm.animation_data_create()
    export_arm.animation_data.action = arm.animation_data.action
    bpy.context.scene.collection.objects.link(export_arm)
    export_arm.location += OFFSET
    
    # Duplicate child meshes
    export_meshes = []
    for child in arm.children:
        if child.type == 'MESH':
            cm = child.copy()
            cm.data = child.data.copy()
            cm.parent = export_arm
            # Update armature modifier to target export_arm
            for mod in cm.modifiers:
                if mod.type == 'ARMATURE':
                    mod.object = export_arm
            bpy.context.scene.collection.objects.link(cm)
            export_meshes.append(cm)

    bpy.context.view_layer.update()

    # Select only export objects
    bpy.ops.object.select_all(action='DESELECT')
    export_arm.select_set(True)
    for cm in export_meshes:
        cm.select_set(True)
    bpy.context.view_layer.objects.active = export_arm

    target = OUT / 'animated_cat_web.glb'
    bpy.ops.export_scene.gltf(
        filepath=str(target),
        export_format='GLB',
        use_selection=True,
        export_animations=True,
        export_cameras=False,
        export_lights=False,
        export_image_format='JPEG',
        export_jpeg_quality=95
    )

    # Clean up temporary duplicates
    for cm in export_meshes:
        bpy.data.objects.remove(cm, do_unlink=True)
    bpy.data.objects.remove(export_arm, do_unlink=True)
    bpy.context.view_layer.update()

    print(f"Exported {target} ({target.stat().st_size} bytes)")

def render_review_images():
    print("Rendering review images...")
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 32
    scene.render.resolution_x = 1100
    scene.render.resolution_y = 1100

    # Frame 60 has an adorable paw-raising / grooming action
    scene.frame_set(60)

    cam_hero = bpy.data.objects.get('Camera | 01_hero')
    if cam_hero:
        scene.camera = cam_hero
        scene.render.filepath = str(OUT / 'sitting_cat_review' / '01_hero.png')
        bpy.ops.render.render(write_still=True)
        print("Rendered 01_hero.png")

    cam_front = bpy.data.objects.get('Camera | 02_front')
    if cam_front:
        scene.camera = cam_front
        scene.render.filepath = str(OUT / 'sitting_cat_review' / '02_front.png')
        bpy.ops.render.render(write_still=True)
        print("Rendered 02_front.png")

    if cam_hero:
        scene.camera = cam_hero
        scene.frame_set(0)
        bpy.ops.wm.save_mainfile()

def install_in_balcony(source, target):
    print(f"Installing animated cat into {source} -> {target}...")
    bpy.ops.wm.open_mainfile(filepath=str(OUT / source))
    scene = bpy.context.scene

    # Remove previous cat collection
    oldcat = next((c for c in scene.collection.children if c.name.startswith(('05 • CAT', '05 • Cat'))), None)
    if oldcat:
        scene.collection.children.unlink(oldcat)

    with bpy.data.libraries.load(str(REF_CAT), link=False) as (data_from, data_to):
        data_to.collections = [name for name in data_from.collections if name == '01 | Compact sleeping reference cat']
    assert len(data_to.collections) == 1
    cat = data_to.collections[0]
    cat.name = '05 • CAT / animated cat on cedar railing'
    scene.collection.children.link(cat)

    for obj in cat.objects:
        if obj.parent is None:
            obj.location += OFFSET

    scene['cat_revision'] = REVISION
    scene['cat_asset_source'] = str(REF_CAT)
    scene['cat_placement_m'] = list(OFFSET)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT / target))
    return scene

def pose_digest(scene):
    rail = next(c for c in scene.collection.children if c.name.startswith('13 •'))
    data = []
    for frame in (34, 900, 1660, 2900):
        scene.frame_set(frame)
        deps = bpy.context.evaluated_depsgraph_get()
        deps.update()
        data.append([(o.name, [round(v, 6) for row in o.evaluated_get(deps).matrix_world for v in row]) for o in sorted(rail.all_objects, key=lambda o: o.name)])
    scene.frame_set(34)
    return hashlib.sha256(json.dumps(data).encode()).hexdigest()

def export_balcony_environment(source, target_name='cozy_tokyo_balcony_sitting_cat_web.glb'):
    print(f"Exporting balcony environment from {source} to {target_name}...")
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    skip = set()
    for c in scene.collection.children:
        if c.name.startswith(('08 •', '09 •', '10 •', '05 • CAT', '05 • Cat')):
            skip.update(o.as_pointer() for o in c.all_objects)
    deps = bpy.context.evaluated_depsgraph_get()
    deps.update()
    groups = {}

    for obj in scene.objects:
        if obj.as_pointer() in skip or obj.name.startswith(('Sunset sky |', 'Street nine point', 'Apartment facade below', 'Lower-floor ', 'cat', 'GLTF', 'Object_')):
            continue
        if obj.type not in {'MESH', 'CURVE', 'FONT'}:
            continue
        me = bpy.data.meshes.new_from_object(obj.evaluated_get(deps), preserve_all_data_layers=True, depsgraph=deps)
        me.calc_loop_triangles()
        uv = me.uv_layers.active
        nm = obj.matrix_world.to_3x3().inverted().transposed()
        for tri in me.loop_triangles:
            mat = me.materials[tri.material_index] if len(me.materials) > tri.material_index else None
            key = mat.name if mat else 'default'
            g = groups.setdefault(key, {'material': mat, 'vertices': [], 'faces': [], 'uv': [], 'normals': []})
            offset = len(g['vertices'])
            for vi, li in zip(tri.vertices, tri.loops):
                v = me.vertices[vi].co
                g['vertices'].append(obj.matrix_world @ v)
                g['normals'].append((nm @ me.corner_normals[li].vector).normalized())
                if uv:
                    g['uv'].append(tuple(uv.data[li].uv))
                else:
                    axis = max(range(3), key=lambda i: abs(tri.normal[i]))
                    axes = [i for i in range(3) if i != axis]
                    g['uv'].append((v[axes[0]] + .5, v[axes[1]] + .5))
            g['faces'].append((offset, offset + 1, offset + 2))
        bpy.data.meshes.remove(me)

    web = bpy.data.scenes.new('WEB | balcony environment')
    bpy.context.window.scene = web
    for name, g in groups.items():
        me = bpy.data.meshes.new(name)
        me.from_pydata(g['vertices'], [], g['faces'])
        me.update()
        if g['material']:
            me.materials.append(g['material'])
        uv = me.uv_layers.new(name='UVMap')
        for li in range(len(uv.data)):
            uv.data[li].uv = g['uv'][me.loops[li].vertex_index]
        for face in me.polygons:
            face.use_smooth = True
        me.normals_split_custom_set(g['normals'])
        obj = bpy.data.objects.new('WEB | ' + name, me)
        web.collection.objects.link(obj)

    tints = {}
    for mat in {g['material'] for g in groups.values() if g['material']}:
        if not mat.use_nodes:
            continue
        bs = mat.node_tree.nodes.get('Principled BSDF')
        if mat.name == 'Soft steam':
            mat.node_tree.nodes.clear()
            bs = mat.node_tree.nodes.new('ShaderNodeBsdfPrincipled')
            out = mat.node_tree.nodes.new('ShaderNodeOutputMaterial')
            bs.inputs['Base Color'].default_value = (.8, .85, .9, 1)
            bs.inputs['Alpha'].default_value = .16
            mat.node_tree.links.new(bs.outputs[0], out.inputs[0])
            mat.surface_render_method = 'DITHERED'
        images = [n for n in mat.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
        if not images or not bs:
            continue
        image = images[0].image
        for node in list(mat.node_tree.nodes):
            if node.type not in {'OUTPUT_MATERIAL', 'BSDF_PRINCIPLED'}:
                mat.node_tree.nodes.remove(node)
        tex = mat.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image = image
        mat.node_tree.links.new(tex.outputs['Color'], bs.inputs['Base Color'])
        tints[mat.name] = list(mat.diffuse_color)

    target = OUT / target_name
    bpy.ops.export_scene.gltf(
        filepath=str(target),
        export_format='GLB',
        use_active_scene=True,
        export_image_format='JPEG',
        export_jpeg_quality=95,
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_extras=True,
        export_draco_mesh_compression_enable=True,
        export_draco_mesh_compression_level=4
    )

    raw = target.read_bytes()
    jlen = struct.unpack_from('<I', raw, 12)[0]
    doc = json.loads(raw[20:20 + jlen])
    binary = raw[20 + jlen:]
    for mat in doc.get('materials', []):
        if mat.get('name') in tints:
            mat.setdefault('pbrMetallicRoughness', {})['baseColorFactor'] = tints[mat['name']]
    doc['asset']['extras'] = {
        'cat_revision': REVISION,
        'source_blend': source.name,
        'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
        'cat_source_blend': REF_CAT.name,
        'cat_source_sha256': hashlib.sha256(REF_CAT.read_bytes()).hexdigest(),
        'cat_placement_blender': list(OFFSET)
    }
    payload = json.dumps(doc, separators=(',', ':')).encode()
    payload += b' ' * ((-len(payload)) % 4)
    target.write_bytes(struct.pack('<III', 0x46546c67, 2, 20 + len(payload) + len(binary)) + struct.pack('<II', len(payload), 0x4e4f534a) + payload + binary)
    print(f"Exported balcony environment {target} ({target.stat().st_size} bytes)")

if __name__ == '__main__':
    arm = setup_reference_sitting_cat()
    export_animated_cat_glb(arm)
    render_review_images()

    print("Installing animated cat in balcony authoring scenes...")
    bpy.ops.wm.open_mainfile(filepath=str(OUT / 'balcony_with_living_railway.blend'))
    original_digest = pose_digest(bpy.context.scene)

    combined = install_in_balcony('balcony_with_living_railway.blend', 'balcony_with_living_railway_sitting_cat.blend')
    new_digest = pose_digest(combined)
    assert original_digest == new_digest, "Railway motion poses must remain unchanged"

    install_in_balcony('cozy_tokyo_balcony_v3.blend', 'cozy_tokyo_balcony_sitting_cat.blend')
    export_balcony_environment(OUT / 'cozy_tokyo_balcony_sitting_cat.blend', 'cozy_tokyo_balcony_sitting_cat_web.glb')

    print("ALL ANIMATED CAT INTEGRATION TASKS COMPLETE!")
