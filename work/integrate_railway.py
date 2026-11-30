import bpy,math,json
from mathutils import Vector
from pathlib import Path
ROOT=Path('/Users/harshit/Documents/ChatGPT/Blender MCp personal website')
SOURCE='/Users/harshit/Documents/Codex/2026-09-12/bl-basically-using-blender-and-in/outputs/tokyo_railway_living_neighborhood.blend'
# Load the balcony as a new scene so its current version and source file remain intact.
with bpy.data.libraries.load(str(ROOT/'balcony_output/cozy_tokyo_balcony_v3.blend'),link=False) as (a,b):b.scenes=['Scene']
s=b.scenes[0];s.name='Balcony / living Tokyo railway';bpy.context.window.scene=s
# Replace the balcony's original simplified distant neighborhood in this combined scene.
for c in list(s.collection.children):
 if c.name.startswith(('08 •','09 •','10 •')):s.collection.children.unlink(c)
# Append the original railway model in isolated copies, with its native animations.
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/"work/balcony_integration_working.blend"))
with bpy.data.libraries.load(SOURCE,link=False) as (a,b):
 b.collections=[n for n in a.collections if n.startswith(('01 Ground','02 Facades','03 Catenary','04 Trains','05 Narrow','06 Fragmented','07 Wind'))]
imported=b.collections
rootcol=bpy.data.collections.new('13 • LIVING RAILWAY / reference neighborhood');s.collection.children.link(rootcol)
anchor=bpy.data.objects.new('Railway placement | street 9.6 m below balcony',None);rootcol.objects.link(anchor);anchor.location=(0,28,-9.6)
for c in imported:
 rootcol.children.link(c)
 for o in c.objects:
  if o.parent is None:o.parent=anchor
# Delete neither the balcony contents nor its authored source files.
s.frame_start=1;s.frame_end=4320;s.render.fps=24;s.frame_set(34)
# Add a camera at the railing for a clear outside view.
cdata=bpy.data.cameras.new('Balcony railway lookout');cdata.lens=31;cdata.clip_end=600
cam=bpy.data.objects.new('CAMERA • railway lookout from balcony',cdata);s.collection.objects.link(cam);cam.location=(.1,.4,2.3)
cam.rotation_euler=(Vector((0,36,-1.5))-cam.location).to_track_quat('-Z','Y').to_euler()
hero=s.camera
hero.name='CAMERA • balcony and living railway';hero.location=(-1.7,-3.5,2.35);hero.rotation_euler=(Vector((.55,1.85,.7))-hero.location).to_track_quat('-Z','Y').to_euler();hero.data.lens=24;hero.data.clip_end=600
# Retain the balcony's dusk mood, while lighting the outside facades legibly.
ld=bpy.data.lights.new('Neighborhood soft evening fill','AREA');ld.energy=3800;ld.color=(.7,.78,1);ld.shape='DISK';ld.size=38
lo=bpy.data.objects.new('Neighborhood soft evening fill',ld);s.collection.objects.link(lo);lo.location=(0,11,23);lo.rotation_euler=(Vector((0,39,-1))-lo.location).to_track_quat('-Z','Y').to_euler()
s['Outside neighborhood']='Original nine-building animated railway environment, placed at (0,28,-9.6). Three ten-car liveries, native 4320-frame animation.'
s['Lookout camera']=cam.name;s['Source balcony']=str(ROOT/'balcony_output/cozy_tokyo_balcony_v3.blend')
s.render.filepath=str(ROOT/'balcony_output/balcony_with_living_railway.png');s.cycles.samples=48
s.render.resolution_x=1500;s.render.resolution_y=1200;s.render.resolution_percentage=100
for w in bpy.context.window_manager.windows:
 for a in w.screen.areas:
  if a.type=='VIEW_3D':a.spaces.active.region_3d.view_perspective='CAMERA';a.spaces.active.overlay.show_overlays=False
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'balcony_output/balcony_with_living_railway.blend'))
print(json.dumps({'scene':s.name,'objects':len(s.objects),'imported_collections':len(imported),'anchor':list(anchor.location),'camera':s.camera.name}))
