"""Fresh editable low-poly sitting cat, based only on the September 14 reference.

Metres; Z up; face toward -Y; rail top Z=0. Hidden back markings are inferred.
Run: Blender --background --threads 4 --python work/build_reference_sitting_cat.py
"""
import bpy, math, random, sys, json
from pathlib import Path
from mathutils import Vector, Matrix
ROOT=Path(__file__).resolve().parents[1];OUT=ROOT/'balcony_output'
REVIEW=OUT/'sitting_cat_review';REVIEW.mkdir(exist_ok=True)
REV='reference-sitting-orange-cat-v4'
random.seed(19)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
CAT=bpy.data.collections.new('01 | Compact sleeping reference cat');scene.collection.children.link(CAT)
M={}
def material(name,color,rough=.8):
    m=bpy.data.materials.new('Sitting cat / '+name);m.diffuse_color=(*color,1);m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
    M[name]=m;return m
def create_materials():
    for n,c in [('ginger',(.51,.235,.073)),('gold',(.65,.326,.112)),('light ginger',(.72,.390,.166)),('ginger shade',(.38,.153,.053)),('stripe',(.215,.093,.043)),('cream',(.86,.785,.66)),('white',(.94,.865,.742)),('pink',(.56,.274,.21)),('inner ear',(.64,.336,.263)),('nose',(.48,.228,.194)),('mouth',(.145,.078,.058)),('eye rim',(.074,.070,.025)),('iris',(.32,.39,.145)),('iris gold',(.44,.44,.20)),('pupil',(.012,.018,.009)),('shine',(.99,.98,.85)),('whisker',(.78,.72,.61))]:material(n,c,.22 if n in ('iris','iris gold','pupil','shine') else .82)
def mesh_obj(name,vs,fs,mats,selector=None,col=CAT):
    mesh=bpy.data.meshes.new(name);mesh.from_pydata(vs,[],fs);mesh.update()
    obj=bpy.data.objects.new(name,mesh);col.objects.link(obj)
    for m in mats:mesh.materials.append(M[m] if isinstance(m,str) else m)
    for p in mesh.polygons:
        p.use_smooth=False
        if selector:p.material_index=selector(p.center,p.index)
    # Recompute winding for every closed or explicit surfaced mesh.
    import bmesh
    bm=bmesh.new();bm.from_mesh(mesh);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(mesh);bm.free()
    return obj
def loft(name,sections,n,mats,selector=None):
    vs=[];fs=[]
    for i,(z,cx,cy,rx,ry) in enumerate(sections):
        phase=(.10 if i%2 else 0)
        for j in range(n):
            a=2*math.pi*j/n+phase
            vs.append((cx+rx*math.cos(a),cy+ry*math.sin(a),z))
    for i in range(len(sections)-1):
        for j in range(n):
            a=i*n+j;b=i*n+(j+1)%n;c=b+n;d=a+n
            fs.extend([(a,b,c),(a,c,d)] if (i+j)%2 else [(a,b,d),(b,c,d)])
    fs.extend([tuple(reversed(range(n))),tuple((len(sections)-1)*n+j for j in range(n))])
    return mesh_obj(name,vs,fs,mats,selector)
def ico(name,loc,scale,mat,sub=2):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub,radius=1,location=loc)
    o=bpy.context.object;o.name=name
    for c in list(o.users_collection):c.objects.unlink(o)
    CAT.objects.link(o)
    for v in o.data.vertices:v.co=Vector((v.co.x*scale[0],v.co.y*scale[1],v.co.z*scale[2]))
    o.data.materials.append(M[mat]);return o
def line(name,points,radius,mat,col=CAT):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=12;cu.bevel_depth=radius;cu.bevel_resolution=0
    sp=cu.splines.new('BEZIER');sp.bezier_points.add(len(points)-1)
    for b,co in zip(sp.bezier_points,points):b.co=co;b.handle_left_type='AUTO';b.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,cu);col.objects.link(o);cu.materials.append(M[mat]);return o
def create_body():
    def pattern(c,i):
        # Chest bib follows the front surface, narrowing to a point above paws.
        w=.010+(c.z-.16)*.42
        if c.z>.16 and c.y<-.021 and abs(c.x)<w:return 4 if i%7 else 5
        if c.y>.04 and .16<c.z<.34 and math.sin(c.z*63+c.x*21)>.73:return 3
        return [0,0,0,1,2][i%5]
    return loft('Cat | continuous pear-shaped seated torso',[(.008,0,.030,.063,.051),(.035,.002,.031,.092,.073),(.075,.004,.034,.122,.089),(.12,.006,.033,.137,.099),(.17,.005,.029,.134,.098),(.215,.002,.023,.116,.085),(.255,-.002,.009,.103,.079),(.295,-.004,-.008,.109,.084),(.335,-.003,-.017,.120,.086),(.37,0,-.019,.116,.084),(.405,.002,-.017,.104,.075),(.44,.002,-.014,.085,.065),(.47,0,-.012,.069,.052),(.49,0,-.012,.055,.042)],20,['ginger','gold','light ginger','stripe','white','cream'],pattern)
def create_legs():
    for sign,side in [(-1,'left'),(1,'right')]:
        thigh=ico('Cat | '+side+' folded rear haunch',(sign*.099,.026,.122),(.076,.085,.111),'ginger',3)
        thigh.data.materials.append(M['gold']);thigh.data.materials.append(M['cream'])
        for p in thigh.data.polygons:
            p.material_index=2 if p.center.z<-.063 and p.center.y<0 else (p.index%5==0)
        loft('Cat | '+side+' planted front leg',[(.027,sign*.044,-.080,.027,.028),(.066,sign*.041,-.076,.024,.028),(.105,sign*.040,-.069,.024,.027),(.15,sign*.046,-.058,.029,.030),(.19,sign*.055,-.047,.033,.033),(.232,sign*.067,-.034,.037,.037),(.273,sign*.070,-.017,.039,.037),(.315,sign*.065,.004,.036,.034)],12,['white','cream','ginger','gold'],lambda c,i: (0 if i%4 else 1) if c.z<.19 else (2 if i%3 else 3))
        for label,cx,cy,rx,ry in [('front',sign*.044,-.092,.037,.042),('hind',sign*.099,-.034,.035,.037)]:
            loft('Cat | '+side+' '+label+' paw on rail',[(0,cx,cy,rx*.79,ry*.82),(.008,cx,cy,rx,ry),(.029,cx,cy,rx*.97,ry*.95),(.045,cx,cy+.004,rx*.65,ry*.63),(.05,cx,cy+.007,.006,.007)],9,['white','cream'],lambda c,i: i%7==0)
        for dx in (-.010,.009):
            line('Cat | '+side+' subtle toe crease',[(sign*.044+dx,-.130,.008),(sign*.044+dx,-.133,.018),(sign*.044+dx,-.128,.027)],.0007,'cream')
def create_head():
    def pattern(c,i):
        if c.y<-.050:
            blaze=.012+.020*max(0,min(1,(.554-c.z)/.064))
            if abs(c.x)<blaze or c.z<.472:return 4 if i%4 else 5
            if c.z>.558 and (.034<abs(c.x)<.054):return 3
            if abs(c.x)>.081 and .488<c.z<.526 and math.sin(c.z*150)>.55:return 3
        return [0,0,1,2][i%4]
    head=loft('Cat | broad feline skull and cheeks',[(.423,0,-.024,.038,.040),(.445,0,-.030,.070,.059),(.476,0,-.029,.104,.078),(.513,0,-.022,.115,.091),(.548,0,-.015,.106,.086),(.577,0,-.004,.078,.064),(.594,0,.000,.041,.037),(.598,0,0,.009,.012)],18,['ginger','gold','light ginger','stripe','white','cream'],pattern)
    for sign in [-1,1]:
        ico('Cat | cream muzzle '+str(sign),(sign*.025,-.115,.477),(.032,.027,.025),'white')
    ico('Cat | soft chin',(0,-.106,.448),(.031,.024,.017),'cream')
    # Broad forehead blaze, laid into the facial surface between the eyes.
    mesh_obj('Cat | angular white nose blaze',[(-.011,-.060,.580),(.011,-.060,.580),(-.019,-.093,.549),(.015,-.093,.549),(-.025,-.116,.512),(.022,-.116,.512),(0,-.139,.490)],[(0,1,3),(0,3,2),(2,3,5),(2,5,4),(4,5,6)],['white','cream'],lambda c,i:i%3==0)
    return head
def create_ears():
    for s,name in [(-1,'left'),(1,'right')]:
        vs=[(s*.028,-.009,.568),(s*.111,-.008,.546),(s*.104,.027,.660),(s*.033,.045,.564),(s*.107,.054,.552),(s*.104,.042,.661),(s*.075,.014,.603)]
        mesh_obj('Cat | '+name+' tapered triangular ear',vs,[(0,1,6),(1,2,6),(2,0,6),(3,5,4),(0,3,4,1),(1,4,5,2),(2,5,3,0)],['ginger shade','ginger','gold'],lambda c,i:i%3)
        mesh_obj('Cat | '+name+' dusty pink inner ear',[(s*.041,-.011,.577),(s*.100,-.010,.561),(s*.102,.021,.648),(s*.080,-.004,.598)],[(0,1,3),(1,2,3),(2,0,3)],['inner ear','pink'],lambda c,i:i==2)
def create_eyes():
    for s,name in [(-1,'left'),(1,'right')]:
        center=Vector((s*.056,-.101,.529));normal=Vector((s*.29,-.955,.070)).normalized()
        right=Vector((.955,s*.29,0)).normalized();up=normal.cross(right).normalized()
        if up.z<0:up=-up
        def point(u,v,d):
            p=center+right*u+up*v
            hit,co,no,idx=HEAD.ray_cast(Vector((p.x,-1,p.z)),Vector((0,1,0)))
            if hit:p.y=co.y-.0012-d*.32
            else:p+=normal*d*.32
            return p
        N=24;outline=[]
        for j in range(N):
            a=2*math.pi*j/N;u=.029*math.cos(a);v=.021*math.sin(a)*(abs(math.sin(a))**.25)
            outline.append((u,v))
        vs=[point(u,v,0) for u,v in outline]+[point(u*.91,v*.88,.0018) for u,v in outline]
        fs=[(j,(j+1)%N,(j+1)%N+N,j+N) for j in range(N)]
        mesh_obj('Cat | '+name+' almond eyelid',vs,fs,['eye rim'])
        vs=[point(0,0,.009)]+[point(u*.91,v*.88,.002) for u,v in outline]
        eye=mesh_obj('Cat | '+name+' green almond eye',vs,[(0,j+1,(j+1)%N+1) for j in range(N)],['iris','iris gold'],lambda c,i:i>12)
        for p in eye.data.polygons:p.use_smooth=True
        vs=[point(0,0,.0105)]+[point(.007*math.cos(2*math.pi*j/N),.018*math.sin(2*math.pi*j/N),.0095) for j in range(N)]
        mesh_obj('Cat | '+name+' vertical pupil',vs,[(0,j+1,(j+1)%N+1) for j in range(N)],['pupil'])
        ico('Cat | '+name+' eye catchlight',point(-.004,.010,.012),(.003,.002,.004),'shine',2)
        ico('Cat | '+name+' tiny eye glint',point(.005,-.006,.012),(.0014,.001,.0015),'shine',1)
def create_face():
    # Project the tabby stripes onto the actual skull facets, keeping them flush.
    for s in [-1,1]:
        for j in range(2):
            points=[]
            for k in range(8):
                t=k/7;z=.584-j*.008-t*.034;x=s*(.023+j*.025+t*.014);w=.004*(1-.65*t)
                for xx in (x-w,x+w):
                    hit,co,no,idx=HEAD.ray_cast(Vector((xx,-1,z)),Vector((0,1,0)))
                    points.append((xx,co.y-.0015 if hit else -.075,z))
            mesh_obj('Cat | forehead tabby stripe %s %s'%(s,j),points,[(k*2,k*2+1,k*2+3,k*2+2) for k in range(7)],['stripe'])
    mesh_obj('Cat | pink triangular nose',[(-.013,-.144,.494),(.013,-.144,.494),(0,-.151,.479),(-.007,-.153,.491),(.007,-.153,.491),(0,-.157,.485)],[(0,1,4,3),(3,4,5),(0,3,5,2),(1,2,5,4)],['nose','pink'],lambda c,i:i==1)
    line('Cat | philtrum',[(0,-.144,.481),(0,-.145,.469)],.0011,'mouth')
    for s in [-1,1]:
        line('Cat | relaxed muzzle curve '+str(s),[(0,-.145,.469),(s*.011,-.141,.462),(s*.023,-.132,.466)],.00085,'mouth')
        for j in range(4):
            line('Cat | fine whisker %s %s'%(s,j),[(s*.036,-.133,.479-j*.005),(s*.083,-.148,.485-j*.009),(s*(.132+.01*(j%2)),-.152,.499-j*.020)],.00042,'whisker')
def create_tail():
    controls=[Vector(p) for p in [(-.097,.066,.115),(-.146,.011,.069),(-.177,-.067,.043),(-.187,-.143,.033),(-.183,-.181,-.018),(-.166,-.187,-.073),(-.132,-.186,-.109),(-.097,-.180,-.109),(-.076,-.174,-.092)]]
    pts=[]
    for j in range(33):
        t=j/32;u=t*(len(controls)-1);i=min(len(controls)-2,int(u));f=u-i
        a=controls[max(0,i-1)];b=controls[i];c=controls[i+1];d=controls[min(len(controls)-1,i+2)]
        p=.5*((2*b)+(-a+c)*f+(2*a-5*b+4*c-d)*f*f+(-a+3*b-3*c+d)*f*f*f)
        pts.append((p,.0015+.027*(1-t)**.80))
    vs=[];fs=[];n=10
    for i,(p,r) in enumerate(pts):
        p=Vector(p);t=(Vector(pts[min(i+1,len(pts)-1)][0])-Vector(pts[max(0,i-1)][0])).normalized()
        u=t.cross(Vector((0,1,0))).normalized();v=t.cross(u).normalized()
        for j in range(n):vs.append(p+r*(u*math.cos(2*math.pi*j/n)+v*math.sin(2*math.pi*j/n)))
    for i in range(len(pts)-1):
        for j in range(n):a=i*n+j;b=i*n+(j+1)%n;fs.extend([(a,b,b+n),(a,b+n,a+n)])
    fs.extend([tuple(reversed(range(n))),tuple((len(pts)-1)*n+j for j in range(n))])
    tail=mesh_obj('Cat | smoothly curved tapered tail',vs,fs,['ginger','ginger shade','stripe','cream'],lambda c,i:3 if i//(2*n)>=27 else (1 if i//(2*n) in (8,9,16,17,23,24) else 0))
    tail['base_radius_m']=pts[0][1];tail['tip_radius_m']=pts[-1][1]
    assert all(pts[i+1][1]<pts[i][1] for i in range(len(pts)-1))
    return tail
def create_railing():
    col=bpy.data.collections.new('02 | Supporting balcony rail');scene.collection.children.link(col)
    railmat=material('rail charcoal',(.095,.087,.078),.6)
    def box(name,loc,scale):
        bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=bpy.context.object;o.name=name
        for c in list(o.users_collection):c.objects.unlink(o)
        col.objects.link(o)
        for v in o.data.vertices:v.co=Vector((v.co.x*scale[0],v.co.y*scale[1],v.co.z*scale[2]))
        o.data.materials.append(railmat)
        bevel=o.modifiers.new('Tiny finished metal edges','BEVEL');bevel.width=.002;bevel.segments=1
        return o
    box('Railing | broad top, cat contact at Z zero',(0,0,-.05),(1.55,.25,.10))
    for x in [-.65,-.32,0,.32,.65]:box('Railing | vertical baluster',(x,.025,-.36),(.028,.03,.54))
def setup_lighting():
    scene.world=bpy.data.worlds.new('Soft warm gray studio');scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.30,.32,.36,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.45
    for name,loc,energy,size,color in [('Warm afternoon key',(-1,-1.6,1.8),95,1.25,(1,.81,.61)),('Cool sky fill',(1.6,-.5,1),45,1.8,(.70,.82,1)),('Soft rim',(.4,1,1.6),105,1,(1,.71,.43))]:
        d=bpy.data.lights.new(name,'AREA');d.energy=energy;d.shape='DISK';d.size=size;d.color=color
        o=bpy.data.objects.new(name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(Vector((0,0,.3))-o.location).to_track_quat('-Z','Y').to_euler()
    scene.render.engine='CYCLES';scene.cycles.device='CPU';scene.cycles.samples=40
    scene.view_settings.view_transform='AgX';scene.render.resolution_x=1100;scene.render.resolution_y=1100;scene.render.resolution_percentage=100
def setup_cameras():
    views={'01_hero':(-.94,-1.9,.86),'02_front':(0,-2.3,.34),'03_side':(-2.3,0,.34),'04_rear':(0,2.3,.34),'05_top':(0,0,2.6)}
    cams=[];target=Vector((0,0,.285))
    for name,loc in views.items():
        d=bpy.data.cameras.new(name);d.type='ORTHO';d.ortho_scale=.96;d.lens=72
        o=bpy.data.objects.new('Camera | '+name,d);scene.collection.objects.link(o);o.location=loc;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler();cams.append((name,o))
    scene.camera=cams[0][1];return cams
create_materials()
for key,color in [('ginger',(.40,.157,.041)),('gold',(.45,.189,.055)),('light ginger',(.49,.214,.073)),('iris',(.14,.20,.049)),('iris gold',(.24,.28,.077))]:
    M[key].diffuse_color=(*color,1);M[key].node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(*color,1)
create_body();create_legs()
head_start=set(CAT.objects)
HEAD=create_head();create_ears();create_eyes();create_face()
for o in CAT.objects:
    if any(label in o.name for label in ('pink triangular nose','philtrum','relaxed muzzle curve')):
        o.location.y+=.006
# A slight upward/rightward gaze, as in the reference, without a visible neck.
head_objects=set(CAT.objects)-head_start
pivot=Vector((0,-.012,.473));rot=Matrix.Rotation(math.radians(13),4,'Z')
for o in head_objects:
    o.matrix_world=Matrix.Translation(pivot)@rot@Matrix.Translation(-pivot)@o.matrix_world
create_tail()
# Compress the long column-like chest while leaving head proportions intact.
# Bake the deformation through world space so face attachments stay together.
for o in CAT.objects:
    def relax(p):
        p.z=p.z*.84 if 0<p.z<.40 else (p.z-.064 if p.z>=.40 else p.z)
        return p
    inv=o.matrix_world.inverted()
    if o.type=='MESH':
        for v in o.data.vertices:v.co=inv@relax(o.matrix_world@v.co)
    elif o.type=='CURVE':
        for sp in o.data.splines:
            for bp in sp.bezier_points:bp.co=inv@relax(o.matrix_world@bp.co)
# Small freckles are embedded in the muzzle, not painted across the face.
from mathutils.bvhtree import BVHTree
for s,side in [(-1,'left'),(1,'right')]:
    thigh=next(o for o in CAT.objects if o.name=='Cat | '+side+' folded rear haunch')
    tree=BVHTree.FromPolygons([thigh.matrix_world@v.co for v in thigh.data.vertices],[list(p.vertices) for p in thigh.data.polygons])
    for j in range(2):
        vertices=[]
        for k in range(9):
            t=k/8;x=s*(.155-.047*t);z=.098+j*.030+.009*math.sin(t*math.pi)
            for dz in [-.0025*(1-t*.7),.0025*(1-t*.7)]:
                hit,normal,index,dist=tree.ray_cast(Vector((x,-1,z+dz)),Vector((0,1,0)))
                if hit:vertices.append(hit+Vector((0,-.001,0)))
        if len(vertices)==18:
            mesh_obj('Cat | '+side+' soft haunch stripe '+str(j),vertices,[(k*2,k*2+1,k*2+3,k*2+2) for k in range(8)],['ginger shade'])
for s in (-1,1):
    for k,(x,z) in enumerate([(.028,.477),(.036,.470),(.025,.464)]):
        p=Matrix.Translation(pivot)@rot@Matrix.Translation(-pivot)@Vector((s*x,-.139,z))
        p.z-=.064
        ico('Cat | whisker follicle %s %s'%(s,k),p,(.0012,.001,.0011),'ginger shade',1)
create_railing();setup_lighting();cams=setup_cameras()
CAT['revision']=REV;CAT['reference']='codex-clipboard-558a29ec-03e8-4f9c-99db-47a91cba69ff.png'
scene['cat_revision']=REV
report={'revision':REV,'source':'fresh procedural geometry','reference':CAT['reference'],'hidden_surface_assumption':'Rounded orange back with restrained tabby stripes','paw_contact_z':{},'mesh_faces':0}
for o in CAT.objects:
    if o.type=='MESH':
        report['mesh_faces']+=len(o.data.polygons)
        if 'paw on rail' in o.name:
            z=min((o.matrix_world@v.co).z for v in o.data.vertices);assert abs(z)<1e-7;report['paw_contact_z'][o.name]=z
assert len(report['paw_contact_z'])==4
(REVIEW/'model_report.json').write_text(json.dumps(report,indent=2))
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'reference_sitting_cat.blend'))
for name,cam in cams:
    scene.camera=cam;scene.render.filepath=str(REVIEW/(name+'.png'));bpy.ops.render.render(write_still=True)
scene.camera=cams[0][1];bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'reference_sitting_cat.blend'))
bpy.ops.object.select_all(action='DESELECT')
for o in CAT.objects:o.select_set(True)
bpy.ops.export_scene.gltf(filepath=str(OUT/'reference_sitting_cat.glb'),export_format='GLB',use_selection=True,export_cameras=False,export_lights=False,export_extras=True)
print('REFERENCE_SITTING_CAT_READY',json.dumps(report),flush=True)
