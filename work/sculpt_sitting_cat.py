"""Connected organic seated cat; replaces the stacked-volume version."""
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
source=(ROOT/'work/build_reference_sitting_cat.py').read_text()
definitions=source.split('\ncreate_materials()\n')[0]
definitions=definitions.replace('u=.029*math.cos(a);v=.021*','u=.024*math.cos(a);v=.017*').replace('u*.91,v*.88','u*.95,v*.92').replace('.007*math.cos(2*math.pi*j/N),.018*math.sin','.0055*math.cos(2*math.pi*j/N),.014*math.sin')
exec(compile(definitions,str(ROOT/'work/build_reference_sitting_cat.py'),'exec'))
from mathutils.bvhtree import BVHTree
REV='reference-sitting-orange-cat-v5'
create_materials()
for key,color in [('ginger',(.42,.18,.06)),('gold',(.45,.198,.073)),('light ginger',(.47,.214,.08)),('iris',(.13,.19,.055)),('iris gold',(.21,.27,.09))]:
    M[key].diffuse_color=(*color,1);M[key].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
def fuse(objects,name,target_faces):
    # Preserve material regions using a nearest-surface map across the union.
    verts=[];faces=[];materials=[];face_materials=[]
    for ob in objects:
        offset=len(verts);verts.extend(ob.matrix_world@v.co for v in ob.data.vertices)
        for face in ob.data.polygons:
            faces.append([offset+i for i in face.vertices]);m=ob.data.materials[face.material_index]
            if m not in materials:materials.append(m)
            face_materials.append(materials.index(m))
    tree=BVHTree.FromPolygons(verts,faces)
    bpy.ops.object.select_all(action='DESELECT')
    for ob in objects:ob.select_set(True)
    ob=objects[0];bpy.context.view_layer.objects.active=ob;bpy.ops.object.join()
    bpy.ops.object.transform_apply(location=True,rotation=True,scale=True)
    mod=ob.modifiers.new('Joined anatomical volume','REMESH');mod.mode='VOXEL';mod.voxel_size=.0025
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mod=ob.modifiers.new('Blend shoulders, wrists and hips','SMOOTH');mod.factor=1.0;mod.iterations=9
    bpy.ops.object.modifier_apply(modifier=mod.name)
    mod=ob.modifiers.new('Intentional irregular facets','DECIMATE');mod.ratio=min(1,target_faces/max(1,len(ob.data.polygons)*2))
    bpy.ops.object.modifier_apply(modifier=mod.name)
    ob.data.materials.clear()
    for m in materials:ob.data.materials.append(m)
    for face in ob.data.polygons:
        hit,no,idx,dist=tree.find_nearest(face.center)
        face.material_index=face_materials[idx];face.use_smooth=False
    ob.name=name;return ob
body=loft('Cat | organic torso',[(.004,0,.025,.06,.055),(.035,0,.026,.095,.077),(.09,0,.028,.123,.092),(.15,0,.023,.127,.095),(.21,0,.017,.116,.088),(.265,0,.006,.098,.08),(.31,0,-.003,.088,.075),(.36,0,-.015,.086,.069),(.405,0,-.021,.075,.059),(.449,0,-.023,.061,.048),(.474,0,-.025,.041,.036)],24,['ginger'])
parts=[body]
for s in [-1,1]:
    parts.append(ico('Cat | embedded folded haunch',(s*.075,.033,.108),(.065,.076,.100),'ginger',3))
    parts.append(loft('Cat | relaxed foreleg',[(.023,s*.041,-.082,.025,.029),(.075,s*.039,-.072,.021,.025),(.135,s*.043,-.059,.024,.029),(.195,s*.052,-.039,.028,.032),(.25,s*.057,-.014,.035,.036),(.30,s*.053,.002,.034,.034)],14,['ginger']))
body=fuse(parts,'Cat | unified torso shoulders haunches and forelegs',1250)
body.data.materials.clear()
for n in ['ginger','gold','cream','white','ginger shade']:body.data.materials.append(M[n])
for p in body.data.polygons:
    x,y,z=p.center;bib=(y<-.040 and z>.17 and abs(x)<.025+.24*(z-.17))
    socks=z<.145 and y<-.042 and abs(x)<.077
    p.material_index=3 if bib or socks else (1 if p.index%13==0 else 0)
    if not (bib or socks) and y>.018 and .14<z<.30 and math.sin(z*97+x*22)>.93:p.material_index=4
for s,side in [(-1,'left'),(1,'right')]:
    for label,x,y,rx,ry in [('front',s*.041,-.087,.031,.036),('hind',s*.091,-.024,.030,.032)]:
        loft('Cat | '+side+' '+label+' paw on rail',[(0,x,y,rx*.8,ry*.8),(.008,x,y,rx,ry),(.026,x,y,rx*.91,ry*.90),(.040,x,y+.004,rx*.55,ry*.6),(.044,x,y+.008,.004,.005)],14,['cream','white'],lambda c,i:1)
    for dx in [-.009,.009]:line('Cat | '+side+' toe fold',[(s*.041+dx,-.121,.009),(s*.041+dx,-.123,.018),(s*.041+dx,-.117,.028)],.0006,'cream')
head_start=set(CAT.objects)
HEAD=create_head()
headparts=[o for o in CAT.objects if o not in head_start and o.type=='MESH' and 'blaze' not in o.name]
HEAD=fuse(headparts,'Cat | blended skull cheeks and muzzle',650)
create_ears();create_eyes();create_face()
for ob in set(CAT.objects)-head_start:
    if 'pink triangular nose' in ob.name or 'philtrum' in ob.name or 'relaxed muzzle curve' in ob.name:ob.location.y+=.006
    pivot=Vector((0,-.012,.473));rotation=Matrix.Rotation(math.radians(9),4,'Z')@Matrix.Rotation(math.radians(-3),4,'Y')
    ob.matrix_world=Matrix.Translation(pivot)@rotation@Matrix.Translation(-pivot)@ob.matrix_world
create_tail()
for ob in CAT.objects:
    inv=ob.matrix_world.inverted()
    def settle(v):
        if v.z>=.42:v.z-=.0912
        elif v.z>.04:v.z=.04+(v.z-.04)*.76
        return v
    if ob.type=='MESH':
        for v in ob.data.vertices:v.co=inv@settle(ob.matrix_world@v.co)
        ob.data.update()
    elif ob.type=='CURVE':
        for sp in ob.data.splines:
            for p in sp.bezier_points:p.co=inv@settle(ob.matrix_world@p.co)
create_railing();setup_lighting();cams=setup_cameras()
CAT['revision']=REV;scene['cat_revision']=REV
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'reference_sitting_cat.blend'))
for name,cam in cams:
    scene.camera=cam;scene.render.filepath=str(REVIEW/(name+'.png'));bpy.ops.render.render(write_still=True)
scene.camera=cams[0][1];bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'reference_sitting_cat.blend'))
bpy.ops.object.select_all(action='DESELECT')
for ob in CAT.objects:ob.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'reference_sitting_cat.glb'),export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_extras=True)
print('CONNECTED_CAT_SAVED',REV,flush=True)
