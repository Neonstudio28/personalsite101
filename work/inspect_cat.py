import bpy, json, sys

path = sys.argv[sys.argv.index('--') + 1]
bpy.ops.wm.open_mainfile(filepath=path)
rows = []
for o in bpy.data.objects:
    if o.name.startswith('Cat'):
        rows.append({
            'name': o.name,
            'type': o.type,
            'loc': [round(v, 4) for v in o.location],
            'scale': [round(v, 4) for v in o.scale],
            'collections': [c.name for c in o.users_collection],
            'parent': o.parent.name if o.parent else None,
        })
print(json.dumps({'file': path, 'scene': bpy.context.scene.name, 'collections': [c.name for c in bpy.context.scene.collection.children], 'objects': rows}, indent=2))
