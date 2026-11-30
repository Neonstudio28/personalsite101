"""Reference-only sleeping patchwork cat, authored in Blender metres/Z-up.

Evidence: the user's two multi-view sheets, supplied 2026-09-13. Absolute size
is inferred from the existing cedar rail; photos do not specify dimensions.
"""
import bpy, bmesh, math, json, random
from pathlib import Path
from mathutils import Vector, Matrix, Euler

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT/'cozy_tokyo_balcony_v3.blend'))
scene=bpy.context.scene
COL=next(c for c in scene.collection.children if c.name.startswith('05 • CAT'))
for obj in list(COL.objects): bpy.data.objects.remove(obj,do_unlink=True)

def material(name,rgb):
    m=bpy.data.materials.new('Reference cat | '+name);m.use_nodes=True
    m.diffuse_color=(*rgb,1)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*rgb,1);bs.inputs['Roughness'].default_value=.83
    return m

cream=material('warm ivory',(.68,.59,.51))
charcoal=material('charcoal patches',(.084,.074,.069))
taupe=material('muted taupe patches',(.18,.142,.116))
pink=material('dusty pink ears',(.43,.22,.19))
nosemat=material('rose nose',(.38,.16,.137))
ink=material('closed eyes',(.018,.013,.011))

def mesh(name,verts,faces,mat=cream):
    data=bpy.data.meshes.new(name);data.from_pydata(verts,[],faces);data.update()
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    obj=bpy.data.objects.new('Reference cat | '+name,data);COL.objects.link(obj);data.materials.append(mat)
    return obj

head_matrix=Matrix.Translation(Vector((.424,2.600,1.785))) @ Euler((-.08,-.30,-.18)).to_matrix().to_4x4()
def H(p): return head_matrix@Vector(p)

def volume(name,loc,scale,head=False):
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=20,v_segments=12,radius=1)
    for v in bm.verts:
        v.co=Vector(tuple(v.co[i]*scale[i]+loc[i] for i in range(3)))
        if head:v.co=H(v.co)
    data=bpy.data.meshes.new(name);bm.to_mesh(data);bm.free()
    obj=bpy.data.objects.new(name,data);COL.objects.link(obj);data.materials.append(cream)
    return obj

def sweep(name,points,radii,mat=cream,sides=7):
    # Rotation-minimizing frames, embedded start and closed tip.
    pts=[Vector(p) for p in points];verts=[];faces=[];frames=[]
    previous_tangent=None;normal=None
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if normal is None:
            axis=Vector((1,0,0)) if abs(tangent.x)<.8 else Vector((0,1,0))
            normal=(axis-tangent*axis.dot(tangent)).normalized()
        else:
            normal=previous_tangent.rotation_difference(tangent)@normal
            normal=(normal-tangent*normal.dot(tangent)).normalized()
        second=tangent.cross(normal).normalized()
        frames.append((tangent.copy(),normal.copy(),second.copy()))
        for j in range(sides):
            angle=math.tau*j/sides
            verts.append(p+radii[i]*(normal*math.cos(angle)+second*math.sin(angle)))
        if i:
            for j in range(sides):
                a=(i-1)*sides+j;b=(i-1)*sides+(j+1)%sides
                faces.extend([(a,b,b+sides),(a,b+sides,a+sides)])
        previous_tangent=tangent
    faces.extend([tuple(reversed(range(sides))),tuple(range((len(pts)-1)*sides,len(pts)*sides))])
    obj=mesh(name,verts,faces,mat)
    assert all(abs(t.dot(n))<1e-5 and abs(n.dot(b))<1e-5 and t.cross(n).dot(b)>.999 for t,n,b in frames)
    return obj

# Low, elongated body. The near foreleg drapes off the rail, the other is a
# support under the cheek, and a compact hind paw tucks beside the rump.
parts=[
    volume('torso',(.999,2.71,1.789),(.60,.213,.198)),
    volume('rump',(1.367,2.72,1.775),(.183,.188,.172)),
    volume('shoulder',(.655,2.663,1.805),(.250,.194,.194)),
    volume('low neck',(.521,2.643,1.774),(.17,.167,.145)),
    volume('skull',(0,0,.010),(.221,.175,.172),True),
    volume('cheekbone',(0,-.016,-.057),(.223,.172,.114),True),
    volume('jaw',(0,-.083,-.112),(.14,.123,.055),True),
    volume('muzzle left',(-.052,-.159,-.083),(.080,.061,.047),True),
    volume('muzzle right',(.052,-.159,-.083),(.080,.061,.047),True),
    volume('supporting forepaw',(.276,2.558,1.63),(.143,.086,.049)),
    volume('tucked hind paw',(1.363,2.548,1.629),(.122,.085,.044)),
    sweep('draped foreleg',[(.647,2.636,1.81),(.631,2.553,1.73),(.602,2.473,1.627),(.571,2.459,1.492),(.548,2.457,1.378)],[.103,.092,.068,.047,.041]),
    volume('hanging paw',(.547,2.458,1.365),(.057,.063,.061)),
]
bpy.ops.object.select_all(action='DESELECT')
for obj in parts:obj.select_set(True)
bpy.context.view_layer.objects.active=parts[0]
bpy.ops.object.join();skin=bpy.context.object;skin.name='Reference cat | continuous low sleeping silhouette'
# Rotate the voxel grid relative to the anatomy so simplification produces
# broad irregular facets instead of rows of latitude bands on the torso.
grid=Matrix.Translation(Vector((.9,2.7,1.75))) @ Euler((.23,.19,.31)).to_matrix().to_4x4() @ Matrix.Translation(Vector((-.9,-2.7,-1.75)))
for v in skin.data.vertices:v.co=grid@v.co
mod=skin.modifiers.new('Connected skin','REMESH');mod.mode='VOXEL';mod.voxel_size=.008
bpy.ops.object.modifier_apply(modifier=mod.name)
mod=skin.modifiers.new('Relax junctions','SMOOTH');mod.factor=.65;mod.iterations=4
bpy.ops.object.modifier_apply(modifier=mod.name)
mod=skin.modifiers.new('Broad reference facets','DECIMATE');mod.ratio=.0065
bpy.ops.object.modifier_apply(modifier=mod.name)
for v in skin.data.vertices:v.co=grid.inverted()@v.co

# Restrained, large coat patches. No tabby streak texture: the reference is
# white-and-charcoal patchwork, with taupe on the back and tail.
skin.data.materials.clear()
for m in (cream,charcoal,taupe):skin.data.materials.append(m)
skin.data.update();inv_head=head_matrix.inverted()
for face in skin.data.polygons:
    p=face.center;x,y,z=p
    q=inv_head@p
    if x<.61 and z>1.64:
        if q.z>-.091 and q.y<.13 and (q.x<-.036 or q.x>.069):face.material_index=1
        if q.z>.105 and q.x>.045:face.material_index=2
    elif x>.70:
        if .87<x<1.205 and z>1.795+.035*math.sin((x-.82)*7) and y<2.91:face.material_index=1
        if .725<x<.93 and z>1.90:face.material_index=2
        if x>1.36 and y>2.70 and z>1.72:face.material_index=1
        if 1.22<x<1.40 and z>1.926:face.material_index=2
    face.use_smooth=False

# Solid pointed ears with roots inside the skull, each with a recessed pink
# inner triangle. Their tilt follows the relaxed head, as in the closeups.
for side in (-1,1):
    a=(side*.213,-.040,.103);b=(side*.071,-.051,.134);tip=(side*.199,.005,.322)
    back=(side*.151,.068,.143);fold=(side*.158,-.067,.192)
    ear=mesh('pointed ear '+str(side),[H(p) for p in (a,b,tip,back)],[(0,2,1),(0,3,2),(1,2,3),(0,1,3)],charcoal if side==-1 else taupe)
    center=(Vector(a)+Vector(b)+Vector(tip))/3
    inner=[H(center+(Vector(p)-center)*.67+Vector((0,-.010,0))) for p in (a,b,tip)]
    mesh('inner pink ear '+str(side),inner,[(0,2,1)],pink)

# Fine closed lids and a white split muzzle; facial features stay compact.
for side in (-1,1):
    x=side*.102
    pts=[H((x+u,-.170+abs(u)*.34,.022+.20*u*side+v)) for u,v in [(-.046,.010),(-.023,-.001),(0,-.006),(.023,-.001),(.046,.010)]]
    sweep('sleeping eyelid '+str(side),pts,[.002,.006,.007,.006,.002],ink,5)
    sweep('mouth '+str(side),[H((0,-.221,-.110)),H((side*.022,-.217,-.121)),H((side*.041,-.208,-.115))],[.0025,.0025,.0017],taupe,5)
mesh('small pink triangular nose',[H(p) for p in [(-.027,-.218,-.070),(.027,-.218,-.070),(0,-.230,-.098),(0,-.200,-.077)]],[(0,2,1),(0,3,2),(1,2,3),(0,1,3)],nosemat)
sweep('nose to mouth',[H((0,-.228,-.096)),H((0,-.221,-.110))],[.0024,.0024],taupe,5)

# Thick, gently bent hanging tail with broad alternating patches, exactly the
# reference's tail treatment. The embedded root has positive overlap with rump.
tail_points=[(1.443,2.714,1.783),(1.584,2.60,1.733),(1.661,2.48,1.607),(1.692,2.46,1.449),(1.722,2.455,1.277),(1.718,2.45,1.113),(1.676,2.44,1.034)]
tail=sweep('thick hanging patchwork tail',tail_points,[.082,.081,.076,.070,.064,.054,.030],taupe,8)
tail.data.materials.append(charcoal)
for face in tail.data.polygons:
    if face.center.z<1.20 or 1.44<face.center.z<1.60:face.material_index=1

# Structural proof: closed connected skin and tail; visible attachments and
# contact are also checked in the render views below.
checks={}
for obj in (skin,tail):
    bm=bmesh.new();bm.from_mesh(obj.data)
    checks[obj.name]={'boundary_edges':sum(e.is_boundary for e in bm.edges),'nonmanifold_edges':sum(not e.is_manifold for e in bm.edges),'degenerate_faces':sum(f.calc_area()<1e-10 for f in bm.faces),'signed_volume':bm.calc_volume(signed=True)}
    bm.free()
    assert checks[obj.name]['nonmanifold_edges']==0 and checks[obj.name]['degenerate_faces']==0
COL['revision']='reference-cat-v5'
scene['cat_revision']='reference-cat-v5'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'cozy_tokyo_balcony_reference_cat.blend'))
report={'revision':'reference-cat-v5','reference_images':['codex-clipboard-588e4bb9-7977-4a9d-8db8-9d4fff537ad9.png','codex-clipboard-b00ae45d-8e2f-4e56-9878-76e0c9e6b30d.png'],'evidence_readability':'readable','assumptions':['Absolute size inferred from the existing balcony rail.','The supplied sheets vary in foreleg length and head tilt; the low head pose follows the second sheet, with a moderately draped foreleg visible in both.'],'parts':len(COL.objects),'skin_polygons':len(skin.data.polygons),'structural_checks':checks}
(OUT/'reference_cat_report.json').write_text(json.dumps(report,indent=2))

preview=bpy.data.scenes.new('Reference cat review');bpy.context.window.scene=preview
for obj in COL.objects:preview.collection.objects.link(obj)
rail=next(o for o in scene.objects if o.name.startswith('Broad cedar rail'))
railcopy=rail.copy();railcopy.data=rail.data.copy();preview.collection.objects.link(railcopy)
railmat=material('neutral review rail',(.075,.070,.067));railcopy.data.materials.clear();railcopy.data.materials.append(railmat)
world=bpy.data.worlds.new('Reference review ambient');world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.27,.285,.31,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.7;preview.world=world
for name,loc,power,size,color in [('soft daylight',(-2,-1,5),330,4,(1,.88,.77)),('rim',(2,4,4),180,3,(.78,.85,1))]:
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    obj=bpy.data.objects.new(name,data);preview.collection.objects.link(obj);obj.location=loc
    obj.rotation_euler=(Vector((.9,2.7,1.8))-obj.location).to_track_quat('-Z','Y').to_euler()
data=bpy.data.cameras.new('Reference review camera');camera=bpy.data.objects.new('Reference review camera',data);preview.collection.objects.link(camera)
data.type='ORTHO';data.ortho_scale=2.06;preview.camera=camera
preview.render.engine='CYCLES';preview.cycles.device='CPU';preview.cycles.samples=24
preview.render.resolution_x=800;preview.render.resolution_y=600;preview.render.resolution_percentage=100
preview.render.image_settings.file_format='PNG'
views={'front':((.87,-2.5,2.40),(.87,2.62,1.68)),'side':((-3,-.5,2.2),(.88,2.63,1.70)),'rear':((2.5,6.8,2.7),(.88,2.65,1.7)),'top':((.89,2.70,6),(.89,2.70,1.70)),'bottom':((.8,-2.2,.15),(.89,2.66,1.60))}
for name,(loc,target) in views.items():
    camera.location=loc;camera.rotation_euler=(Vector(target)-camera.location).to_track_quat('-Z','Y').to_euler()
    preview.render.filepath=str(ROOT/'work'/('reference_cat_'+name+'.png'))
    bpy.ops.render.render(write_still=True)
print('REFERENCE_CAT_READY',json.dumps(report),flush=True)
