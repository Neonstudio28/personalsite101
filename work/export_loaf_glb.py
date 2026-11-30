import bpy
from pathlib import Path
OUT=Path(__file__).resolve().parents[1]/'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'supplied_tabby_loaf.blend'))
bpy.ops.object.select_all(action='DESELECT')
cat=next(o for o in bpy.context.scene.objects if o.type=='MESH' and o.name.startswith('Cat | supplied tabby'))
cat.select_set(True);bpy.context.view_layer.objects.active=cat
target=OUT/'supplied_tabby_loaf.glb'
bpy.ops.export_scene.gltf(filepath=str(target),export_format='GLB',use_selection=True,export_image_format='JPEG',export_jpeg_quality=95,export_animations=False,export_cameras=False,export_lights=False,export_draco_mesh_compression_enable=True,export_draco_mesh_compression_level=4,export_extras=True)
print('LOAF_GLB_EXPORTED',target.stat().st_size,flush=True)
