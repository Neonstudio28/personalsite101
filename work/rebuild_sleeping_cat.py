"""Build a NEW compact sleeping cat on a broad rail. No existing cat is loaded.

Run with Blender --background --python work/rebuild_sleeping_cat.py
Units: metres. +X runs along the rail, -Y faces the balcony, Z=0 is rail top.
Only the near foreleg and the tail descend below Z=0.
"""
import bpy, bmesh, math, json
from pathlib import Path
from mathutils import Vector, Matrix, Euler

SCRIPT=Path(__file__).resolve()
ROOT=SCRIPT.parents[1] if SCRIPT.parent.name=='work' else SCRIPT.parent
OUT=ROOT/'balcony_output'
OUT.mkdir(exist_ok=True)
REVIEW=OUT/'sleeping_cat_review_v7'
REVIEW.mkdir(exist_ok=True)
M={};CAT=None;SCENE=None
HEAD=Matrix.Translation(Vector((-.234,-.010,.101))) @ Euler((.04,-.22,-.37)).to_matrix().to_4x4()
CAT_REVISION='sleeping-cat-rebuilt-v7'

def make_mesh(name,verts,faces,material,collection=None):
    data=bpy.data.meshes.new(name+' geometry');data.from_pydata(verts,[],faces);data.update()
    bm=bmesh.new();bm.from_mesh(data);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(data);bm.free()
    obj=bpy.data.objects.new(name,data);(collection or CAT).objects.link(obj)
    data.materials.append(material)
    for face in data.polygons:face.use_smooth=False
    return obj

def create_materials():
    colors={'Cream fur':(.70,.60,.51),'Charcoal fur':(.125,.114,.106),'Brown gray fur':(.15,.122,.107),'Pink inner ear':(.44,.23,.20),'Pink nose':(.39,.17,.15),'Closed eyelids':(.012,.010,.009),'Rail warm gray':(.105,.093,.081)}
    for name,color in colors.items():
        m=bpy.data.materials.new('Sleeping cat / '+name);m.diffuse_color=(*color,1);m.use_nodes=True
        bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=.83
        M[name]=m

def box(name,center,dimensions,material,collection):
    c=Vector(center)
    verts=[c+Vector((x*dimensions[0]/2,y*dimensions[1]/2,z*dimensions[2]/2)) for x,y,z in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
    return make_mesh(name,verts,[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],material,collection)

def create_railing():
    col=bpy.data.collections.new('02 | Broad support rail');SCENE.collection.children.link(col)
    rail=box('Broad balcony top rail | 240mm deep, 110mm high',(0,0,-.055),(1.65,.24,.11),M['Rail warm gray'],col)
    for x in (-.57,.57):box('Railing upright',(x,.035,-.32),(.055,.055,.53),M['Rail warm gray'],col)
    rail['top_surface_z']=0.;rail['depth_m']=.24
    return rail

def create_torso():
    # Purpose-built cross sections: broad rib cage, gently indented waist,
    # full pelvis, flattened underside. Not a scaled sphere or a cylinder.
    stations=[(-.190,.002,.050,.076),(-.173,.003,.083,.124),(-.148,.004,.109,.171),(-.112,.006,.128,.198),(-.064,.010,.132,.204),(-.014,.013,.126,.197),(.040,.016,.120,.190),(.094,.017,.114,.184),(.145,.011,.126,.202),(.191,.007,.125,.199),(.230,.003,.108,.181),(.266,-.001,.070,.137),(.289,-.002,.026,.063)]
    profile=[(0,1),(-.383,.97),(-.707,.83),(-.924,.64),(-1,.42),(-.924,.22),(-.707,.07),(-.383,0),(0,0),(.383,0),(.707,.07),(.924,.22),(1,.42),(.924,.64),(.707,.83),(.383,.97)]
    verts=[];faces=[]
    for i,(x,cy,radius,height) in enumerate(stations):
        for j,(py,pz) in enumerate(profile):
            # Slight stagger avoids mechanical rectangular bands; all contact
            # vertices stay exactly on the rail's top plane.
            stagger=.0025*math.sin(i*2.4+j*1.9) if pz>.1 and 0<i<len(stations)-1 else 0
            verts.append((x+stagger,cy+py*radius,pz*height))
        if i:
            for j in range(16):
                a=(i-1)*16+j;b=(i-1)*16+(j+1)%16;c=i*16+(j+1)%16;d=i*16+j
                faces.extend([(a,b,d),(b,c,d)] if (i+j)%2 else [(a,b,c),(a,c,d)])
    faces.extend([tuple(reversed(range(16))),tuple(range(192,208))])
    obj=make_mesh('Cat | compact bean torso with compressed underside',verts,faces,M['Cream fur'])
    obj['contact_regions']='sternum, abdomen, pelvis';obj['contact_z']=0.
    obj['support_fraction_min']=min((min(cy+r,.12)-max(cy-r,-.12))/(2*r) for _,cy,r,_ in stations)
    return obj

def H(p):return HEAD@Vector(p)

def create_head():
    # Broad upper skull and a short tapered face. Six profile rings, 140 side
    # triangles. The lowest jaw sits directly on the folded supporting paw.
    rings=[(-.078,.035,.031,-.005),(-.059,.067,.053,-.011),(-.025,.086,.080,-.008),(.021,.098,.077,0),(.061,.085,.061,.009),(.082,.029,.024,.010)]
    verts=[];faces=[]
    for i,(z,rx,ry,cy) in enumerate(rings):
        for j in range(14):
            a=math.tau*j/14+[0,.08,-.06,.035,-.07,0][i]
            p=H((math.cos(a)*rx,math.sin(a)*ry+cy,z))
            p.z=max(p.z,.025)
            verts.append(p)
        if i:
            for j in range(14):
                a=(i-1)*14+j;b=(i-1)*14+(j+1)%14;c=i*14+(j+1)%14;d=i*14+j
                faces.extend([(a,b,c),(a,c,d)] if (i+j)%2 else [(a,b,d),(b,c,d)])
    faces.extend([tuple(reversed(range(14))),tuple(range(70,84))])
    obj=make_mesh('Cat | broad resting head and short muzzle',verts,faces,M['Cream fur'])
    obj['supported_by']='Cat | folded front paw on rail';obj['head_width_m']=.196;obj['head_height_m']=.16
    return obj

def create_ears():
    for side in (-1,1):
        a=(side*.087,-.010,.048);b=(side*.029,-.022,.065);tip=(side*.082,.006,.146);back=(side*.064,.041,.060)
        make_mesh('Cat | relaxed triangular ear '+str(side),[H(p) for p in (a,b,tip,back)],[(0,2,1),(0,3,2),(1,2,3),(0,1,3)],M['Charcoal fur'] if side==-1 else M['Brown gray fur'])
        center=(Vector(a)+Vector(b)+Vector(tip))/3
        verts=[H(center+(Vector(p)-center)*.65+Vector((0,-.0025,0))) for p in (a,b,tip)]
        make_mesh('Cat | dusty pink ear inset '+str(side),verts,[(0,2,1)],M['Pink inner ear'])

def rounded_volume(name,center,scale,segments=10,rings=5,flatten=0):
    # Small anatomical volumes for folded limbs/haunches; every supported
    # component has a compressed underside exactly at rail-top Z=0.
    bm=bmesh.new();bmesh.ops.create_uvsphere(bm,u_segments=segments,v_segments=rings,radius=1)
    for v in bm.verts:
        v.co=Vector(tuple(v.co[i]*scale[i]+center[i] for i in range(3)))
        if flatten is not None:v.co.z=max(v.co.z,flatten)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.remove_doubles(bm,verts=list(bm.verts),dist=.000001)
    data=bpy.data.meshes.new(name);bm.to_mesh(data);bm.free();data.update()
    obj=bpy.data.objects.new(name,data);CAT.objects.link(obj);data.materials.append(M['Cream fur'])
    return obj

def sweep(name,points,radii,material,sides=6):
    pts=[Vector(p) for p in points];verts=[];faces=[];last_tangent=None;normal=None
    for i,p in enumerate(pts):
        tangent=(pts[min(i+1,len(pts)-1)]-pts[max(i-1,0)]).normalized()
        if normal is None:
            axis=Vector((1,0,0)) if abs(tangent.x)<.8 else Vector((0,1,0))
            normal=(axis-tangent*axis.dot(tangent)).normalized()
        else:normal=last_tangent.rotation_difference(tangent)@normal;normal=(normal-tangent*normal.dot(tangent)).normalized()
        binormal=tangent.cross(normal).normalized()
        assert abs(tangent.dot(normal))<1e-6 and tangent.cross(normal).dot(binormal)>.999
        for j in range(sides):
            a=math.tau*j/sides;verts.append(p+radii[i]*(normal*math.cos(a)+binormal*math.sin(a)))
        if i:
            for j in range(sides):
                a=(i-1)*sides+j;b=(i-1)*sides+(j+1)%sides;c=b+sides;d=a+sides
                faces.extend([(a,b,c),(a,c,d)])
        last_tangent=tangent
    faces.extend([tuple(reversed(range(sides))),tuple(range((len(pts)-1)*sides,len(pts)*sides))])
    return make_mesh(name,verts,faces,material)

def create_front_legs():
    folded=rounded_volume('Cat | folded front paw on rail',(-.255,-.029,.023),(.064,.045,.031),8,4,0)
    folded['contact_z']=0.;folded['role']='supports resting cheek'
    leg=sweep('Cat | single short relaxed hanging foreleg',[(-.116,-.075,.104),(-.135,-.121,.047),(-.170,-.151,-.025),(-.167,-.157,-.087),(-.145,-.156,-.140)],[.039,.032,.026,.022,.020],M['Cream fur'])
    paw=rounded_volume('Cat | rounded hanging paw',(-.139,-.156,-.158),(.030,.028,.025),8,4,None)
    leg['embedded_shoulder_root']=[-.116,-.075,.104];leg['hang_below_rail_m']=.183
    return folded,leg,paw

def create_hind_legs():
    near=rounded_volume('Cat | broad supported rear thigh',(.181,-.050,.069),(.075,.069,.087),10,4,0)
    near['contact_z']=0.
    far=rounded_volume('Cat | tucked far rear thigh',(.180,.045,.059),(.068,.065,.075),8,4,0)
    far['contact_z']=0.
    for x,y in [(.235,-.067),(.230,.060)]:
        paw=rounded_volume('Cat | rear paw resting on rail', (x,y,.020),(.044,.032,.025),8,4,0)
        paw['contact_z']=0.

def create_tail():
    points=[(.266,-.055,.074),(.303,-.061,.076),(.323,-.120,.043),(.332,-.147,.003),(.339,-.151,-.068),(.338,-.150,-.143),(.319,-.145,-.196)]
    obj=sweep('Cat | seven-section curved tapered tail',points,[.026,.026,.024,.022,.020,.017,.010],M['Brown gray fur'],sides=8)
    obj.data.materials.append(M['Charcoal fur'])
    for face in obj.data.polygons:
        if face.center.z<-.120 or -.045<face.center.z<.040:face.material_index=1
    obj['length_m']=sum((Vector(b)-Vector(a)).length for a,b in zip(points,points[1:]));obj['embedded_pelvis_root']=points[0]
    return obj

def create_face(head):
    # Gentle closed curves, rather than downward brows that imply sadness.
    from mathutils.bvhtree import BVHTree
    tree=BVHTree.FromPolygons([v.co for v in head.data.vertices],[tuple(p.vertices) for p in head.data.polygons])
    direction=HEAD.to_3x3()@Vector((0,1,0))
    for side in (-1,1):
        x=side*.043
        points=[]
        for u,z in [(-.020,.002),(-.010,-.003),(0,-.005),(.010,-.003),(.020,.002)]:
            hit,normal,_,_=tree.ray_cast(H((x+u,-.3,.012+z)),direction)
            assert hit is not None
            points.append(hit-direction*.0016)
        sweep('Cat | peaceful closed eyelid '+str(side),points,[.0008,.0021,.0025,.0021,.0008],M['Closed eyelids'],5)
    for side in (-1,1):
        cheek=rounded_volume('Cat | subtle cream muzzle '+str(side),(side*.022,-.080,-.043),(.024,.014,.016),8,4,None)
        for v in cheek.data.vertices:v.co=H(v.co)
    make_mesh('Cat | small triangular pink nose',[H(p) for p in [(-.011,-.103,-.032),(.011,-.103,-.032),(0,-.110,-.044),(0,-.092,-.034)]],[(0,2,1),(0,3,2),(1,2,3),(0,1,3)],M['Pink nose'])
    for side in (-1,1):
        sweep('Cat | soft split mouth '+str(side),[H((0,-.106,-.045)),H((side*.008,-.098,-.054)),H((side*.015,-.098,-.052))],[.0008,.0009,.0005],M['Brown gray fur'],5)

def assign_fur_patches(torso,head):
    for obj in (torso,head):
        obj.data.materials.append(M['Charcoal fur']);obj.data.materials.append(M['Brown gray fur'])
        obj.data.update()
    for p in torso.data.polygons:
        x,y,z=p.center
        if -.03<x<.11 and z>.085 and y<.125:p.material_index=1
        elif -.13<x<-.065 and z>.16:p.material_index=2
        elif .17<x<.26 and z>.11 and y>.005:p.material_index=2
    inv=HEAD.inverted()
    for p in head.data.polygons:
        x,y,z=inv@p.center
        if z>-.020 and (x<-.013+z*.08 or x>.041+z*.12 or y>.015):p.material_index=1
        if z>.049 and x>.03:p.material_index=2
    # Muzzle, chest, all paws and broad belly remain warm cream.

def setup_lighting():
    world=bpy.data.worlds.new('Neutral gray studio');world.use_nodes=True
    world.node_tree.nodes['Background'].inputs[0].default_value=(.20,.215,.235,1)
    world.node_tree.nodes['Background'].inputs[1].default_value=.55;SCENE.world=world
    for name,loc,energy,size,color in [('Large warm area key',(-1.2,-1.5,2.1),95,2.5,(1,.86,.72)),('Weak cool fill',(1.4,.8,1.3),30,2,(.70,.81,1))]:
        data=bpy.data.lights.new(name,'AREA');data.energy=energy;data.shape='DISK';data.size=size;data.color=color
        obj=bpy.data.objects.new(name,data);SCENE.collection.objects.link(obj);obj.location=loc
        obj.rotation_euler=(Vector((0,0,.03))-obj.location).to_track_quat('-Z','Y').to_euler()
    SCENE.render.engine='CYCLES';SCENE.cycles.device='CPU';SCENE.cycles.samples=40
    SCENE.view_settings.view_transform='AgX'
    SCENE.render.resolution_x=1100;SCENE.render.resolution_y=800;SCENE.render.resolution_percentage=100
    SCENE.render.image_settings.file_format='PNG'

def setup_cameras():
    target=Vector((.005,0,.014))
    # Front = nose-facing end (-X). Left/right = the two long sides of the cat.
    views={'01_hero':((-1.10,-1.95,.49),False),'02_left_side':((0,-2.4,.035),True),'03_right_side':((0,2.4,.035),True),'04_front':((-2.4,0,.035),True),'05_rear':((2.4,0,.035),True),'06_top':((0,0,2.5),True),'07_low_angle':((-.7,-1.9,-.48),False)}
    cams=[]
    for name,(loc,ortho) in views.items():
        data=bpy.data.cameras.new(name);data.lens=70;data.clip_start=.01;data.clip_end=100
        if ortho:data.type='ORTHO';data.ortho_scale=.92
        obj=bpy.data.objects.new('Camera | '+name,data);SCENE.collection.objects.link(obj);obj.location=loc
        obj.rotation_euler=(target-obj.location).to_track_quat('-Z','Y').to_euler();cams.append((name,obj))
        if name=='06_top':obj.location=(.005,0,2.5);obj.rotation_euler=(0,0,0)
    SCENE.camera=cams[0][1]
    return cams

def validate(torso,head,tail):
    report={'revision':CAT_REVISION,'constructed_from_scratch':True,'reference_scope':'Only the two user-provided cat sheets and the latest dimensional/pose instructions.','rail_depth_m':.24,'rail_height_m':.11,'torso_support_fraction_min':torso['support_fraction_min'],'torso_height_m':max(v.co.z for v in torso.data.vertices),'torso_width_m':max(v.co.y for v in torso.data.vertices)-min(v.co.y for v in torso.data.vertices),'head_width_m':head['head_width_m'],'head_height_m':head['head_height_m'],'tail_length_m':tail['length_m'],'objects':{}}
    body_bounds=[v.co.x for o in CAT.objects if 'tail' not in o.name and o.type=='MESH' for v in o.data.vertices]
    report['cat_length_excluding_tail_m']=max(body_bounds)-min(body_bounds)
    hanging=[]
    for obj in CAT.objects:
        if obj.type!='MESH':continue
        bottom=min(v.co.z for v in obj.data.vertices)
        if bottom<-.001:hanging.append(obj.name)
        me=obj.data;me.calc_loop_triangles()
        report['objects'][obj.name]={'faces':len(me.polygons),'triangles':len(me.loop_triangles),'min_z':bottom}
        assert all(math.isfinite(c) for v in me.vertices for c in v.co)
    report['parts_below_rail_top']=hanging
    assert torso['support_fraction_min']>=.88
    assert abs(min(v.co.z for v in torso.data.vertices))<1e-7
    assert all(any(word in name for word in ('hanging foreleg','hanging paw','tapered tail')) for name in hanging)
    assert .59<report['cat_length_excluding_tail_m']<.68
    assert .33<report['tail_length_m']<.40
    assert .18<report['torso_height_m']<.23
    # Contact points at sternum, belly and pelvis remain exact Z=0 and are all
    # inside the rail footprint. Head support is confirmed in the side renders.
    contact=[v.co for v in torso.data.vertices if abs(v.co.z)<1e-7]
    assert all(abs(p.y)<=.12 for p in contact)
    report['torso_contact_vertices']=len(contact);report['passed_numeric_checks']=True
    return report

def main():
    global CAT,SCENE
    SCENE=bpy.data.scenes.new('Sleeping cat | rebuilt from scratch');bpy.context.window.scene=SCENE
    CAT=bpy.data.collections.new('01 | Compact sleeping reference cat');SCENE.collection.children.link(CAT)
    create_materials();create_railing();torso=create_torso();head=create_head();create_ears();create_front_legs();create_hind_legs();tail=create_tail();create_face(head);assign_fur_patches(torso,head)
    setup_lighting();cameras=setup_cameras();report=validate(torso,head,tail)
    CAT['revision']=CAT_REVISION;SCENE['cat_revision']=CAT_REVISION
    (OUT/'sleeping_cat_rebuilt_v7_report.json').write_text(json.dumps(report,indent=2))
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'sleeping_cat_rebuilt_v7.blend'))
    for name,camera in cameras:
        SCENE.camera=camera;SCENE.render.filepath=str(REVIEW/(name+'.png'));bpy.ops.render.render(write_still=True)
    SCENE.camera=cameras[0][1];bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'sleeping_cat_rebuilt_v7.blend'))
    print('REBUILT_CAT_READY',json.dumps({k:v for k,v in report.items() if k!='objects'}),flush=True)

if __name__=='__main__':main()
