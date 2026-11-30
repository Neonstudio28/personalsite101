"""Sculpt a connected sleeping cat; keep the existing balcony and city intact."""
import bpy, bmesh, math, json
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'balcony_output'
bpy.ops.wm.open_mainfile(filepath=str(OUT / 'cozy_tokyo_balcony_v3.blend'))
scene = bpy.context.scene
COL = next(c for c in scene.collection.children if c.name.startswith('05 • CAT'))
old_count = len(COL.objects)
for obj in list(COL.objects):
    bpy.data.objects.remove(obj, do_unlink=True)

def material(name, rgb, roughness=.78):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*rgb, 1)
    mat.use_nodes = True
    bs = mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*rgb, 1)
    bs.inputs['Roughness'].default_value = roughness
    return mat

ginger = material('Cat v4 | warm ginger fur', (.57, .245, .077))
cream = material('Cat v4 | ivory muzzle and socks', (.82, .73, .55))
stripe = material('Cat v4 | subtle tabby markings', (.29, .105, .031))
pink = material('Cat v4 | ear velvet', (.49, .22, .17))
nosemat = material('Cat v4 | terracotta nose', (.22, .065, .043), .53)
ink = material('Cat v4 | eyelids and mouth', (.035, .019, .014))
whisker = material('Cat v4 | warm pale whiskers', (.62, .56, .44))

def mesh(name, verts, faces, mat):
    data = bpy.data.meshes.new(name)
    data.from_pydata(verts, [], faces)
    data.update()
    obj = bpy.data.objects.new(name, data)
    COL.objects.link(obj)
    data.materials.append(mat)
    return obj

def volume(name, loc, size):
    data = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=1)
    for v in bm.verts:
        v.co = Vector((v.co.x*size[0]+loc[0], v.co.y*size[1]+loc[1], v.co.z*size[2]+loc[2]))
    bm.to_mesh(data)
    bm.free()
    obj = bpy.data.objects.new(name, data)
    COL.objects.link(obj)
    data.materials.append(ginger)
    return obj

def sweep(name, coords, radii, mat, sides=8):
    pts = [Vector(p) for p in coords]
    verts, faces = [], []
    for i, p in enumerate(pts):
        tangent = (pts[min(i+1, len(pts)-1)] - pts[max(0, i-1)]).normalized()
        normal = tangent.cross(Vector((1, 0, 0)))
        if normal.length < .01:
            normal = tangent.cross(Vector((0, 1, 0)))
        normal.normalize()
        second = tangent.cross(normal).normalized()
        for j in range(sides):
            angle = 2*math.pi*j/sides
            verts.append(p + radii[i]*(normal*math.cos(angle)+second*math.sin(angle)))
        if i:
            for j in range(sides):
                a = (i-1)*sides+j
                b = (i-1)*sides+(j+1)%sides
                faces.append((a, b, b+sides, a+sides))
    faces.extend([tuple(reversed(range(sides))), tuple(range((len(pts)-1)*sides, len(pts)*sides))])
    return mesh(name, verts, faces, mat)

def bezier_points(a, b, c, d, steps=12):
    a,b,c,d = map(Vector, (a,b,c,d))
    return [a*(1-t)**3 + b*(3*t*(1-t)**2) + c*(3*t*t*(1-t)) + d*t**3 for t in [i/steps for i in range(steps+1)]]

# Anatomical masses are fused into one watertight skin, then simplified. The
# chest, cheekbone, jaw and limbs form silhouettes rather than overlapping balls.
parts = [
    volume('torso', (1.025,2.715,1.79), (.54,.215,.21)),
    volume('rump', (1.34,2.735,1.79), (.24,.216,.215)),
    volume('shoulder', (.715,2.68,1.83), (.255,.20,.245)),
    volume('neck', (.59,2.655,1.925), (.169,.17,.215)),
    volume('skull', (.535,2.604,2.036), (.219,.181,.216)),
    volume('cheekbone', (.535,2.59,1.991), (.239,.182,.142)),
    volume('jaw', (.535,2.545,1.923), (.146,.145,.083)),
    volume('muzzle L', (.482,2.438,1.948), (.089,.067,.057)),
    volume('muzzle R', (.588,2.438,1.948), (.089,.067,.057)),
]
for x in (.485, .765):
    parts.append(volume('foreleg', (x,2.631,1.712), (.097,.14,.13)))
    parts.append(volume('paw', (x,2.535,1.63), (.100,.165,.046)))
# Triangular, slightly cupped ears. Broad bases penetrate the skull; tips have a
# clear feline outline and are not separate rounded nodes.
ears = [
    [(.306,2.585,2.143),(.465,2.563,2.177),(.306,2.614,2.389),(.383,2.703,2.164)],
    [(.605,2.563,2.177),(.764,2.585,2.143),(.764,2.614,2.389),(.687,2.703,2.164)],
]
for verts in ears:
    parts.append(mesh('ear base', verts, [(0,2,1),(0,3,2),(1,2,3),(0,1,3)], ginger))
bpy.ops.object.select_all(action='DESELECT')
for obj in parts: obj.select_set(True)
bpy.context.view_layer.objects.active = parts[0]
bpy.ops.object.join()
skin = bpy.context.object
skin.name = 'Cat v4 | connected body head ears and paws'
mod = skin.modifiers.new('Fuse anatomical volumes', 'REMESH')
mod.mode = 'VOXEL'
mod.voxel_size = .007
mod.use_smooth_shade = True
bpy.ops.object.modifier_apply(modifier=mod.name)
mod = skin.modifiers.new('Relax anatomical transitions', 'SMOOTH')
mod.factor = .65
mod.iterations = 5
bpy.ops.object.modifier_apply(modifier=mod.name)
mod = skin.modifiers.new('Readable low polygon silhouette', 'DECIMATE')
mod.ratio = .115
bpy.ops.object.modifier_apply(modifier=mod.name)
skin.data.materials.clear()
for mat in (ginger, cream, stripe): skin.data.materials.append(mat)
skin.data.update()
for face in skin.data.polygons:
    x,y,z = face.center
    # White muzzle, chest bib and two socks are color regions on the skin.
    if (z < 1.675 and x < .90) or (x < .70 and y < 2.496 and z < 1.982) or (.60 < x < .79 and y < 2.53 and z < 1.85):
        face.material_index = 1
    elif x > .87 and z > 1.84 and abs(math.sin((x-.81)*23 + (y-2.7)*2.2)) < .22:
        face.material_index = 2
    elif .385 < x < .685 and z > 2.13 and y < 2.60 and abs(math.sin((x-.38)*43)) < .25:
        face.material_index = 2
    face.use_smooth = True

# Inset ear velvet leaves a generous ginger border and follows the ear face.
for i, vv in enumerate(ears):
    a,b,c = [Vector(vv[j]) for j in (0,1,2)]
    center = (a+b+c)/3
    inset = [center+(p-center)*.65+Vector((0,-.008,0)) for p in (a,b,c)]
    mesh('Cat v4 | recessed ear velvet '+str(i), inset, [(0,2,1)], pink)

# A small triangular nose and split upper lip establish the face. No blush balls.
mesh('Cat v4 | triangular nose',[(.504,2.367,1.987),(.566,2.367,1.987),(.535,2.354,1.960),(.535,2.389,1.982)],[(0,2,1),(0,3,2),(1,2,3),(0,1,3)],nosemat)
sweep('Cat v4 | philtrum',[(.535,2.370,1.964),(.535,2.369,1.943)],[.0035,.003],ink)
for side in (-1,1):
    eye_x = .535 + side*.114
    coords = [(eye_x+u,2.425+abs(u)*.24,2.068+.31*u*side+v) for u,v in [(-.048,.013),(-.025,.001),(0,-.004),(.025,.001),(.048,.013)]]
    sweep('Cat v4 | closed almond eyelid '+str(side),coords,[.003,.006,.007,.006,.003],ink)
    mouth = [(.535,2.369,1.943),(.535+side*.021,2.374,1.932),(.535+side*.040,2.382,1.937)]
    sweep('Cat v4 | split mouth '+str(side), mouth, [.003,.003,.002],ink)
    # Three fine whiskers fan from each muzzle, with tapered ends.
    for j in range(3):
        a=(.535+side*.077,2.382,1.959-j*.015)
        b=(.535+side*.147,2.360,1.967-j*.022)
        c=(.535+side*.205,2.348,1.974-j*.028)
        d=(.535+side*.264,2.354,1.980-j*.034)
        pts=bezier_points(a,b,c,d,7)
        sweep('Cat v4 | whisker '+str(side)+' '+str(j), pts, [.0018*(1-i/9) for i in range(8)],whisker,5)
for x in (.485, .765):
    for dx in (-.028,.028):
        sweep('Cat v4 | toe separation',[(x+dx,2.385,1.638),(x+dx,2.411,1.658)],[.0023,.0016],stripe,5)

# One continuous curved tapered tail, with markings assigned along its surface.
pts = bezier_points((1.425,2.74,1.825),(1.69,2.76,1.83),(1.72,2.565,1.66),(1.73,2.53,1.40),14)
pts += bezier_points(pts[-1],(1.75,2.51,1.08),(1.72,2.46,.99),(1.59,2.45,1.08),16)[1:]
tail = sweep('Cat v4 | continuous tapered hanging tail',pts,[.052*(1-i/(len(pts)-1)*.90) for i in range(len(pts))],ginger,10)
tail.data.materials.append(cream)
tail.data.materials.append(stripe)
for p in tail.data.polygons:
    p.use_smooth=True
    if p.center.z < 1.11: p.material_index=1
    elif p.center.z < 1.62 and abs(math.sin(p.center.z*35))<.40:p.material_index=2

COL['revision']='cat-v4-connected-anatomy'
scene['cat_revision']='cat-v4-connected-anatomy'
scene['cat_description']='Connected sculpted skin, pointed cupped ears, closed almond eyes, split muzzle, paired white paws, continuous tapered tail.'
scene['cat_previous_parts']=old_count
scene['cat_parts']=len(COL.objects)
cat_triangles=sum(len(o.data.polygons) for o in COL.objects if o.type=='MESH')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'cozy_tokyo_balcony_v4.blend'))
(OUT/'cat_v4_report.json').write_text(json.dumps({'revision':scene['cat_revision'],'old_parts':old_count,'new_parts':len(COL.objects),'polygons':cat_triangles,'source':'cozy_tokyo_balcony_v3.blend','authoring':'cozy_tokyo_balcony_v4.blend'},indent=2))

# A close view makes eye placement, ear attachment and contact with the rail
# reviewable before exporting. It is an isolated preview scene, never saved over
# the authored balcony scene.
preview=bpy.data.scenes.new('Cat anatomy preview')
bpy.context.window.scene=preview
for obj in COL.objects: preview.collection.objects.link(obj)
rail=next(o for o in scene.objects if o.name.startswith('Broad cedar rail'))
preview.collection.objects.link(rail)
world=bpy.data.worlds.new('Cat preview ambient')
world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(.21,.24,.29,1)
world.node_tree.nodes['Background'].inputs[1].default_value=.6
preview.world=world
camdata=bpy.data.cameras.new('Cat detail camera')
camera=bpy.data.objects.new('Cat detail camera',camdata)
preview.collection.objects.link(camera)
camera.location=(-.25,-1.3,2.7)
camera.rotation_euler=(Vector((.94,2.65,1.77))-camera.location).to_track_quat('-Z','Y').to_euler()
camdata.type='ORTHO'
camdata.ortho_scale=2.20
preview.camera=camera
for name,loc,power,size,color in [('soft key',(-2,-1,5),380,4,(1,.82,.62)),('rim',(2,4,4),260,3,(.73,.84,1))]:
    data=bpy.data.lights.new(name,'AREA');data.energy=power;data.shape='DISK';data.size=size;data.color=color
    obj=bpy.data.objects.new(name,data);preview.collection.objects.link(obj);obj.location=loc
    obj.rotation_euler=(Vector((.9,2.7,1.8))-obj.location).to_track_quat('-Z','Y').to_euler()
preview.render.engine='CYCLES';preview.cycles.device='CPU';preview.cycles.samples=32
preview.render.resolution_x=1000;preview.render.resolution_y=750;preview.render.resolution_percentage=100
preview.render.image_settings.file_format='PNG'
preview.render.filepath=str(ROOT/'work/cat_v4_detail.png')
bpy.ops.render.render(write_still=True)
print('CAT_V4_READY', cat_triangles,flush=True)
