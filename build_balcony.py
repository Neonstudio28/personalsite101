"""Build a fully modeled low-poly fourth-floor Japanese balcony in Blender.
Run: Blender --background --python build_balcony.py
Internet texture sources are recorded in TEXTURE_CREDITS.md and packed in the blend.
"""
import bpy
import bmesh
import math
import random
import os
import sys
from pathlib import Path
from mathutils import Vector

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'balcony_output'
TEX = OUT / 'textures'
OUT.mkdir(exist_ok=True)
random.seed(41)
# This script runs in a new background Blender process, leaving open work intact.
bpy.ops.object.select_all(action='SELECT')
bpy.ops.object.delete(use_global=False)
for c in list(bpy.data.collections):
    if c.name != 'Collection' and c.users == 0:
        bpy.data.collections.remove(c)
scene = bpy.context.scene
scene['description'] = 'Fourth-floor Tokyo balcony, street 9.6 m below. Low-poly, flat-shaded meshes.'
scene['floor_number'] = 4
scene['street_elevation_m'] = -9.6
COL = None

def collection(name):
    global COL
    COL = bpy.data.collections.new(name)
    scene.collection.children.link(COL)
    return COL

def put(o, name, mat=None):
    o.name = name
    for c in list(o.users_collection):
        c.objects.unlink(o)
    COL.objects.link(o)
    if mat: o.data.materials.append(mat)
    if o.type == 'MESH':
        for p in o.data.polygons: p.use_smooth = False
    return o

def material(name, color, rough=.75, metal=0, emission=0):
    m = bpy.data.materials.new(name)
    m.diffuse_color = (*color, 1)
    m.use_nodes = True
    bs = m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value = (*color, 1)
    bs.inputs['Roughness'].default_value = rough
    bs.inputs['Metallic'].default_value = metal
    if emission:
        bs.inputs['Emission Color'].default_value = (*color, 1)
        bs.inputs['Emission Strength'].default_value = emission
    return m

def image_material(name, file, tint, strength=.45, scale=1):
    m = material(name, tint)
    n = m.node_tree.nodes; l = m.node_tree.links
    img = n.new('ShaderNodeTexImage')
    img.image = bpy.data.images.load(str(TEX / file), check_existing=True)
    img.interpolation = 'Linear'
    img.projection = 'BOX'; img.projection_blend = .12
    coord = n.new('ShaderNodeTexCoord')
    mapping = n.new('ShaderNodeVectorMath'); mapping.operation = 'SCALE'
    mapping.inputs[3].default_value = scale
    l.new(coord.outputs['Generated'], mapping.inputs[0]); l.new(mapping.outputs['Vector'], img.inputs['Vector'])
    mix = n.new('ShaderNodeMixRGB'); mix.blend_type = 'MULTIPLY'
    mix.inputs[0].default_value = strength; mix.inputs[1].default_value = (*tint,1)
    l.new(img.outputs['Color'], mix.inputs[2]); l.new(mix.outputs[0], n.get('Principled BSDF').inputs['Base Color'])
    return m

def box(name, loc, size, mat, bevel=0):
    verts=[(x*size[0]/2,y*size[1]/2,z*size[2]/2) for x,y,z in [(-1,-1,-1),(-1,-1,1),(-1,1,-1),(-1,1,1),(1,-1,-1),(1,-1,1),(1,1,-1),(1,1,1)]]
    o=mesh(name,verts,[(0,4,6,2),(1,3,7,5),(0,1,5,4),(2,6,7,3),(0,2,3,1),(4,5,7,6)],mat)
    o.location=loc
    if bevel:
        mod = o.modifiers.new('Single-cut edges', 'BEVEL'); mod.width=bevel; mod.segments=1
    return o

def ico(name, loc, scale, mat, sub=1):
    d=bpy.data.meshes.new(name); bm=bmesh.new()
    bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
    bm.to_mesh(d); bm.free()
    o=bpy.data.objects.new(name,d); COL.objects.link(o); d.materials.append(mat)
    o.location=loc; o.scale=scale; return o

def cyl(name, loc, radius, depth, mat, vertices=12, r2=None):
    verts=[]
    for z,r in [(-depth/2,radius),(depth/2,radius if r2 is None else r2)]:
        verts.extend([(r*math.cos(i*2*math.pi/vertices),r*math.sin(i*2*math.pi/vertices),z) for i in range(vertices)])
    faces=[tuple(reversed(range(vertices))),tuple(range(vertices,vertices*2))]
    for i in range(vertices): faces.append((i,(i+1)%vertices,(i+1)%vertices+vertices,i+vertices))
    o=mesh(name,verts,faces,mat); o.location=loc; return o

def rod(name, a, b, radius, mat, vertices=6):
    a=Vector(a); b=Vector(b)
    o=cyl(name,(a+b)/2,radius,(b-a).length,mat,vertices)
    o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler(); return o

def mesh(name, verts, faces, mat):
    d=bpy.data.meshes.new(name); d.from_pydata(verts,[],faces); d.update()
    o=bpy.data.objects.new(name,d); COL.objects.link(o)
    if mat: d.materials.append(mat)
    return o

def tube(name, points, radius, mat):
    # Straight-sided six-sided segments deliberately retain a low-poly silhouette.
    for i in range(len(points)-1): rod(name+f' {i}',points[i],points[i+1],radius,mat)

def light(name, loc, color, energy, size=1, target=None, kind='AREA'):
    d=bpy.data.lights.new(name,kind); d.energy=energy; d.color=color
    if kind=='AREA': d.shape='DISK'; d.size=size
    else: d.shadow_soft_size=size
    o=bpy.data.objects.new(name,d); COL.objects.link(o); o.location=loc
    if target: o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
    return o

fontpath = next(iter(Path('/System/Library/Fonts').glob('*角*W3*')),None)
jfont = bpy.data.fonts.load(str(fontpath)) if fontpath else None
def text(name, body, loc, size, mat, rot=(math.pi/2,0,0), font=None, align='CENTER'):
    d=bpy.data.curves.new(name,'FONT'); d.body=body; d.size=size; d.align_x=align; d.align_y='CENTER'
    d.extrude=.0007; d.resolution_u=2
    if font: d.font=font
    o=bpy.data.objects.new(name,d); COL.objects.link(o); o.location=loc; o.rotation_euler=rot; d.materials.append(mat)
    return o

wood=image_material('CC0 walnut • Poly Haven', 'wood.jpg',(.48,.24,.095),.62)
deck=image_material('CC0 timber • warm cedar', 'wood.jpg',(.37,.21,.12),.48)
blue=image_material('CC0 woven indigo linen','fabric.jpg',(.075,.13,.22),.3,2)
terra=image_material('CC0 woven terracotta linen','fabric.jpg',(.39,.10,.045),.3,2)
rugmat=image_material('CC0 woven cotton rug','fabric.jpg',(.095,.13,.15),.3,3)
plaster=material('Warm sand plaster',(.47,.38,.27))
concrete=material('Balcony slab',(.25,.28,.3))
iron=material('Charcoal painted steel',(.035,.054,.066),.4,.5)
cream=material('Ivory ceramics',(.86,.76,.56),.33)
paper=material('Rice paper amber glow',(1,.46,.09),.55,emission=2.1)
bulb=material('Honey light',(1,.43,.065),.35,emission=7)
gold=material('Brass fittings',(.4,.21,.07),.28,.65)
soil=material('Potting soil',(.065,.034,.02))
terracotta=material('Earthenware',(.45,.17,.075))
green=[material('Leaf tone '+str(i),c) for i,c in enumerate([(.055,.18,.09),(.095,.27,.115),(.16,.34,.12),(.045,.12,.072),(.24,.36,.12)])]
stem=material('Stems',(.12,.20,.063))
peb=material('Pebble grey',(.55,.53,.49),.9)
white=material('Soft ivory',(.85,.82,.7))
dark=material('Ink',(.011,.019,.03))
amber=material('Window amber',(1,.49,.15),emission=2)
coolwindow=material('Window cool blue',(.3,.57,.72),emission=.8)

collection('01 • FOURTH FLOOR / balcony architecture')
box('Structural balcony slab • floor 4',(0,0,-.16),(5.4,5.8,.28),concrete)
for i in range(24):
    box('Cedar decking %02d'%i,(-2.56+i*.222,0,.005),(.211,5.7,.055),deck,.007)
box('Apartment wall',(-2.72,0,1.75),(.18,5.8,3.65),plaster)
box('Fourth-floor front fascia',(0,2.84,-.3),(5.45,.12,.36),plaster)
# Window/door along left wall, glowing warm interior.
glass=material('Warm interior glow',(.96,.43,.12),.6,emission=.6)
for yi in [-2.03,-.69]:
    box('Sliding shoji panel',(-2.61,yi,1.55),(.025,1.26,2.96),glass)
    for z in [.09,.82,1.56,2.30,3.03]: box('Shoji horizontal wood',(-2.565,yi,z),(.075,1.3,.055),wood)
    for y in [yi-.65,yi,yi+.65]: box('Shoji vertical wood',(-2.555,y,1.55),(.08,.047,3),wood)
box('Upper cedar beam',(-2.46,0,3.55),(.5,5.8,.18),wood)
for y in [-2.6,-1.6,-.6,.4,1.4,2.4]: box('Overhead pergola rafters',(-1.97,y,3.54),(1.3,.1,.14),deck)
# Long railing wide enough for the resting cat.
for x in [-2.6,-1.3,0,1.3,2.6]: box('Railing upright',(x,2.7,.77),(.065,.065,1.55),iron)
for z in [.19,.72,1.42]: box('Railing horizontal',(0,2.7,z),(5.3,.055,.065),iron)
box('Broad cedar rail / cat perch',(0,2.7,1.53),(5.4,.28,.11),wood,.025)
for x in [i*.26-2.6 for i in range(21)]: box('Vertical safety bar',(x,2.7,.82),(.022,.024,1.28),iron)
for y in [-2.75,0,2.7]: box('Return railing post',(2.64,y,.74),(.065,.065,1.5),iron)
box('Right return top rail',(2.64,0,1.49),(.15,5.55,.10),wood)
for y in [i*.27-2.7 for i in range(21)]: box('Return safety bar',(2.64,y,.76),(.024,.024,1.35),iron)
# Visible building below balcony conveys height; kept below frame foreground.
box('Apartment facade below',(-2.78,0,-4.8),(.24,5.8,9.5),plaster)
for z in [-3.2,-6.4,-9.5]:
    box('Lower-floor balcony slab',(0,0,z),(5.4,5.8,.18),concrete)
    box('Lower-floor railing',(0,2.75,z+.95),(5.4,.06,.09),iron)

collection('02 • TEXTILES / faceted beanbags and rug')
box('Woven rug',(0,-.43,.045),(4.3,4.5,.034),rugmat,.015)
stripe=material('Rug ivory stitch',(.67,.59,.42))
for x in [-1.85,1.85]: box('Rug edge band',(x,-.43,.066),(.055,4.26,.006),stripe)
for y in [-2.46,1.6]: box('Rug end band',(0,y,.066),(3.73,.055,.006),stripe)
for xi in range(7):
    for yi in range(7):
        x=-1.6+xi*.52; y=-2.13+yi*.52
        pts=[(x,y+.22,.068),(x+.22,y,.068),(x,y-.22,.068),(x-.22,y,.068),(x,y+.22,.068)]
        tube('Rug diamond weave',pts,.008,stripe)

def beanbag(name, loc, mat, angle=0):
    verts=[]; faces=[]; segments=12
    rings=[(.63,.12),(.87,.30),(.83,.60),(.66,.83),(.35,.49)]
    for ri,(radius,z) in enumerate(rings):
        for i in range(segments):
            a=i*2*math.pi/segments + (ri%2)*.09
            rr=radius*(1+random.uniform(-.075,.075))
            # Raised back, sunken seat, pinched neck: a beanbag rather than a sphere.
            zz=z+(math.sin(a)*.26 if ri in [2,3,4] else 0)
            xx=math.cos(a)*rr; yy=math.sin(a)*rr
            verts.append((loc[0]+xx*math.cos(angle)-yy*math.sin(angle),loc[1]+xx*math.sin(angle)+yy*math.cos(angle),loc[2]+zz))
    verts.append((loc[0],loc[1]-.06,loc[2]+.40)); center=len(verts)-1
    for r in range(len(rings)-1):
        for i in range(segments):
            a=r*segments+i; b=r*segments+(i+1)%segments; c=(r+1)*segments+i; d=(r+1)*segments+(i+1)%segments
            faces.extend([(a,b,c),(b,d,c)])
    for i in range(segments): faces.append((48+i,48+(i+1)%segments,center))
    faces.append(tuple(reversed(range(12))))
    o=mesh(name,verts,faces,mat)
    return o
beanbag('Indigo linen beanbag',(-1.35,-.85,.08),blue,math.pi/5)
beanbag('Terracotta linen beanbag',(.64,-1.8,.08),terra,-.6)
pillow=ico('Small cream cushion',(-1.23,-1.17,.67),(.38,.16,.26),cream,1)
pillow.rotation_euler=(.25,0,.2)
for x in [-1.36,-1.14]:
    tube('Sleepy cushion eyes',[(x-.035,-1.331,.70),(x,-1.343,.68),(x+.035,-1.331,.70)],.007,dark)

collection('03 • COFFEE TABLE / laptop, coffee, reading')
tx,ty=.02,.00
cyl('Twelve-sided walnut coffee table',(tx,ty,.78),.99,.12,wood,16)
for a in [0,2.094,4.189]:
    rod('Splayed table leg',(tx+.70*math.cos(a),ty+.70*math.sin(a),.10),(tx+.54*math.cos(a),ty+.54*math.sin(a),.74),.063,wood,8)
# Laptop screen opens away from camera, facing -Y.
aluminum=material('Laptop warm aluminum',(.39,.43,.46),.3,.65)
box('Laptop base',(.0,.19,.868),(.77,.53,.035),aluminum,.015)
box('Keyboard recess',(.0,.26,.890),(.67,.28,.009),dark,.009)
keymat=material('Key caps',(.065,.084,.099),.45)
for row in range(4):
    for col in range(11): box('Laptop key',(-.292+col*.058,.163+row*.064,.898),(.043,.042,.009),keymat,.002)
box('Trackpad',(.0,.015,.891),(.26,.115,.006),keymat,.008)
lid=box('Open laptop lid',(.0,.49,1.13),(.77,.033,.50),dark,.015)
lid.rotation_euler.x=math.radians(-13)
screen=material('Laptop midnight screen',(.035,.07,.14),emission=.45)
display=box('Laptop display',(.0,.465,1.14),(.71,.007,.424),screen,.003)
display.rotation_euler.x=math.radians(-13)
text('Laptop caption','slow evening.',(0,.392,1.18),.064,white)
text('Laptop subcaption','TOKYO  /  18:42',(0,.415,1.08),.026,white)
for i in range(16):
    xx=-.325+i*.043; hh=random.uniform(.02,.085)
    box('Screen city silhouette',(xx,.423,1.005+hh/2),(.032,.005,hh),iron)
# Mug with actual hollow wall and dark coffee surface.
mx,my=-.62,-.18
N=12; verts=[]
for r,z in [(.125,.846),(.143,1.10),(.119,1.10),(.104,.877)]:
    for i in range(N):
        a=i*2*math.pi/N; verts.append((mx+r*math.cos(a),my+r*math.sin(a),z))
faces=[]
for j in range(3):
    for i in range(N): faces.append((j*N+i,j*N+(i+1)%N,(j+1)*N+(i+1)%N,(j+1)*N+i))
faces.append(tuple(reversed(range(N))))
mesh('Hand-thrown hollow coffee mug',verts,faces,cream)
coffee=material('Hot dark coffee',(.065,.018,.006),.2)
cyl('Coffee surface',(mx,my,1.075),.118,.005,coffee,12)
handle=[]
for i in range(9):
    a=math.pi/2+i*math.pi/8
    handle.append((mx-.123+.11*math.cos(a),my,.976+.093*math.sin(a)))
tube('Mug handle',handle,.025,cream)
text('Mug lettering','休息',(mx,my-.14,.986),.068,iron,font=jfont)
cyl('Coffee saucer',(mx,my,.847),.19,.02,cream,16)
# Slim translucent angular steam ribbons, modeled in 3D.
steam=bpy.data.materials.new('Soft steam'); steam.use_nodes=True
nn=steam.node_tree.nodes; nn.clear(); ll=steam.node_tree.links
out=nn.new('ShaderNodeOutputMaterial'); tr=nn.new('ShaderNodeBsdfTransparent'); em=nn.new('ShaderNodeEmission'); em.inputs[0].default_value=(.72,.77,.82,1); em.inputs[1].default_value=.6
mix=nn.new('ShaderNodeMixShader'); mix.inputs[0].default_value=.24
ll.new(tr.outputs[0],mix.inputs[1]); ll.new(em.outputs[0],mix.inputs[2]); ll.new(mix.outputs[0],out.inputs[0])
for k in range(3):
    vs=[]
    for j in range(8):
        z=1.115+j*.057; x=mx+(k-1)*.052+math.sin(j*.8+k)*.032
        w=.013*(1-j/9); vs.extend([(x-w,my,z),(x+w,my,z)])
    mesh('Rising coffee steam',vs,[(2*j,2*j+1,2*j+3,2*j+2) for j in range(7)],steam)
book=box('Notebook',(.36,-.46,.867),(.49,.29,.035),blue,.006); book.rotation_euler.z=-.16
box('Notebook page edges',(.36,-.46,.887),(.47,.27,.008),cream)
rod('Brass pen',(.19,-.52,.904),(.55,-.44,.904),.012,gold)
box('Phone',(-.31,-.57,.864),(.17,.30,.023),iron,.014)
box('Phone sleeping screen',(-.31,-.57,.878),(.145,.259,.002),dark,.009)

collection('04 • PLANTS / hand-folded leaves')
def leaf(name, start, end, width, mat):
    a=Vector(start); b=Vector(end); d=b-a
    side=d.cross(Vector((0,0,1)))
    if side.length<.01: side=Vector((1,0,0))
    side.normalize(); mid=a+d*.47
    verts=[a,mid+side*width,b,mid-side*width,mid+Vector((0,0,width*.32))]
    return mesh(name,verts,[(0,1,4),(1,2,4),(2,3,4),(3,0,4)],mat)

def pot_details(name,x,y,z, pot,band_mat,peb_mat,pot_mat,soil_mat):
    # Saucer, painted rim band, soil mound, and pebbles. z = supporting surface.
    cyl(name+' saucer',(x,y,z+.018),pot*.82,.036,pot_mat,9)
    cyl(name+' rim band',(x,y,z+pot*1.3-.06),pot*1.005,min(.05,pot*.2),band_mat,9)
    ico(name+' soil mound',(x,y,z+pot*1.3+.02),(pot*.5,pot*.5,.035),soil_mat,1)
    for k in range(4):
        a=k*2.4+.7
        ico(name+' pebble',(x+math.cos(a)*pot*.32,y+math.sin(a)*pot*.32,z+pot*1.3+.035),(pot*.085,pot*.085,.025),peb_mat,1)

def plant(name,x,y,z,height=1,pot=.23):
    cyl(name+' faceted pot',(x,y,z+pot*.65),pot*.72,pot*1.3,terracotta,9,r2=pot)
    cyl(name+' rim',(x,y,z+pot*1.3),pot*1.06,.055,terracotta,9)
    cyl(name+' earth',(x,y,z+pot*1.3+.01),pot*.91,.017,soil,9)
    pot_details(name,x,y,z,pot,cream if pot<.2 else iron,peb,terracotta,soil)
    base=z+pot*1.3
    for j in range(8):
        a=j*2.399+random.random()*.35; r=height*.20
        top=(x+math.cos(a)*r,y+math.sin(a)*r,base+height*random.uniform(.60,1))
        rod(name+' stalk',(x,y,base),top,.014 if height>.8 else .008,stem)
        for k in range(4):
            t=.27+k*.23
            st=Vector((x,y,base)).lerp(Vector(top),t)
            aa=a+k*2.1
            en=st+Vector((math.cos(aa)*height*.40,math.sin(aa)*height*.40,height*.17))
            leaf(name+' folded leaf',st,en,height*.17,random.choice(green))
plant('Large monstera',1.94,1.55,.08,1.07,.36)
plant('Corner rubber plant',-1.99,2.05,.08,1.53,.32)
plant('Coffee-table pilea',.69,.30,.845,.26,.105)
plant('Small fern',-1.98,-1.93,.08,.60,.22)
plant('Railing planter',2.18,-.85,1.51,.39,.14)

def monstera_leaf(name,top,angle,size,mat):
    # One coherent blade: broad heart silhouette, pointed drooping tip, two
    # moderate side slits per edge, cupped section with raised midrib.
    L=size; W=size*.72
    nu=11; nv=5
    ca=math.cos(angle); sa=math.sin(angle)
    slits={4:.62,6:.55}
    verts=[]; faces=[]
    for i in range(nu):
        t=i/(nu-1)
        prof=math.sin(math.pi*min(1,.08+.92*t)**.6)**.7
        hw=max(.004,W*.5*prof)
        cx=top[0]+ca*L*t; cy=top[1]+sa*L*t
        cz=top[2]-(t*t)*.30*size+math.sin(t*math.pi)*.05*size
        for j in range(nv):
            s=j/(nv-1)*2-1
            m=abs(s)
            if i in slits and m>.42: m*=(1-slits[i])
            sgn=1 if s>=0 else -1
            back=(0.25-t)*.5*size*(1-m) if t<.25 else 0
            vx=cx+(-sa)*sgn*m*hw-ca*back
            vy=cy+(ca)*sgn*m*hw-sa*back
            vz=cz+m*m*.085*size+(1-m)*.025*size+math.sin(i*12.9+j*78.2)*.006*size
            verts.append((vx,vy,vz))
    for i in range(nu-1):
        for j in range(nv-1):
            a=i*nv+j; b=a+1; c=a+nv; d=c+1
            faces.extend([(a,c,b),(b,c,d)])
    return mesh(name,verts,faces,mat)

def monstera_deliciosa(name,x,y,z, greens,stem_mat,pot_mat,soil_mat,band_mat,peb_mat):
    # Big Swiss-cheese plant: whole blades with notched splits + one furled spike.
    pot=.34
    cyl(name+' pot',(x,y,z+pot*.65),pot*.72,pot*1.3,pot_mat,10,r2=pot)
    cyl(name+' rim',(x,y,z+pot*1.3),pot*1.06,.06,pot_mat,10)
    cyl(name+' soil',(x,y,z+pot*1.3+.01),pot*.9,.02,soil_mat,10)
    pot_details(name,x,y,z,pot,band_mat,peb_mat,pot_mat,soil_mat)
    base=(x,y,z+pot*1.3)
    for j,(ang,sz,hh) in enumerate([(.1,1.0,.85),(.7,1.0,.8),(1.25,.9,1.0),(-1.05,.85,.9),(1.7,.8,.85),(-.2,.7,.75),(2.0,.75,.8)]):
        top=(x+math.cos(ang)*sz*.42,y+math.sin(ang)*sz*.42,base[2]+hh)
        rod(name+' petiole',base,top,.024 if sz>=1 else .018,stem_mat,6)
        monstera_leaf(name+' blade',top,ang,sz,greens[j%len(greens)])
    rod(name+' furled spike',(x+.1,y+.05,base[2]),(x+.22,y+.12,base[2]+.85),.035,greens[3],7)
    cyl(name+' spike tip',(x+.22,y+.12,base[2]+.92),.035,.16,greens[3],7,r2=.008)
monstera_deliciosa('Big monstera deliciosa',-2.05,-2.3,.08,green,stem,terracotta,soil,iron,peb)
# Shelf across the far end of left wall, with books and plants.
for zz in [.25,.70,1.15]: box('Plant bookshelf',(-2.17,1.30,zz),(.67,1.46,.055),wood)
for yy in [.60,2.0]:
    for xx in [-2.43,-1.9]: box('Shelf upright',(xx,yy,.68),(.055,.055,1.27),wood)
bookcolors=[terra,blue,cream,green[1]]
for i in range(7):
    o=box('Shelf book',(-2.07,.79+i*.115,.91),(.28,.079,.35+random.uniform(-.05,.04)),bookcolors[i%4]); o.rotation_euler.x=random.uniform(-.1,.1)
for i in range(3): box('Stacked journal',(-2.14,1.44,.315+i*.055),(.35,.42,.045),bookcolors[i])
plant('Shelf pothos',-2.13,1.55,1.18,.47,.15)
plant('Shelf bonsai',-2.1,.82,1.18,.32,.12)
# Hanging vines framing the wall and overhead beam.
for yy in [.5,1.7,2.43,-.7]:
    pts=[]
    for k in range(16):
        z=3.49-k*.122; x=-2.40+math.sin(k*.7+yy)*.075; y=yy+math.sin(k*.6)*.095
        pts.append((x,y,z))
        if k%2==0:
            leaf('Trailing ivy leaf',(x,y,z),(x+.12,y+(.17 if k%4 else -.17),z-.15),.115,random.choice(green))
    tube('Ivy trailing stem',pts,.008,stem)

collection('05 • CAT / sleeping calico on cedar railing')
ginger=material('Cat ginger',(.63,.25,.077))
catcream=material('Cat cream',(.86,.78,.60))
catbrown=material('Cat dark patches',(.17,.068,.031))
pink=material('Cat ear rose',(.46,.21,.15))
body=ico('Cat • curled faceted body',(1.04,2.70,1.80),(.56,.235,.255),ginger,2)
body.data.materials.append(catcream); body.data.materials.append(catbrown)
for p in body.data.polygons:
    co=p.center
    if co.z<-.20 or (co.x>.32 and co.y<-.1): p.material_index=1
    elif co.x<.0 and co.z>.3 and co.y>.15: p.material_index=2
ico('Cat shoulder',(.62,2.69,1.83),(.29,.21,.24),catcream,1)
head=ico('Cat head • resting',(.49,2.64,1.98),(.25,.22,.225),ginger,2)
for p in head.data.polygons: p.use_smooth=False
for xx,tilt in [(.345,-.18),(.62,.18)]:
    # Half-buried chunky ears: no floating gap, short and cute.
    ear=ico('Cat triangular ear',(xx,2.65,2.075),(.098,.062,.112),ginger,1)
    ear.rotation_euler=(.10,tilt,0)
    for p in ear.data.polygons: p.use_smooth=False
    inner=ico('Cat pink inner ear',(xx+tilt*.12,2.60,2.078),(.050,.022,.064),pink,1)
    inner.rotation_euler=(.10,tilt,0)
    for p in inner.data.polygons: p.use_smooth=False
ico('Cat cream muzzle',(.48,2.449,1.948),(.15,.055,.079),catcream,1)
ico('Cat nose',(.479,2.391,1.981),(.024,.017,.017),pink,1)
for xx in [.39,.575]:
    tube('Cat closed sleepy eye',[(xx-.038,2.447,2.029),(xx,2.435,2.01),(xx+.037,2.447,2.022)],.008,dark)
for xx in [.55,.80]: ico('Cat front paw',(xx,2.54,1.66),(.17,.125,.07),catcream,1)
tailpts=[(1.46,2.70,1.82),(1.64,2.67,1.71),(1.71,2.58,1.50),(1.74,2.55,1.25),(1.77,2.52,1.02),(1.71,2.47,.82),(1.60,2.45,.79)]
for i in range(len(tailpts)-1): rod('Cat draped tail segment',tailpts[i],tailpts[i+1],.061 if i<4 else .047,catcream if i in [2,5] else ginger,7)

collection('06 • LANTERNS / warm practical lighting')
def lantern(name,x,y,z,s=1):
    box(name+' base',(x,y,z+.025*s),(.24*s,.24*s,.05*s),iron,.009*s)
    box(name+' luminous paper',(x,y,z+.20*s),(.175*s,.175*s,.29*s),paper)
    for dx in [-.105,.105]:
        for dy in [-.105,.105]: rod(name+' frame',(x+dx*s,y+dy*s,z+.04*s),(x+dx*s,y+dy*s,z+.37*s),.015*s,iron)
    box(name+' cap',(x,y,z+.38*s),(.28*s,.28*s,.055*s),iron,.012*s)
    rod(name+' handle left',(x-.055*s,y,z+.41*s),(x-.055*s,y,z+.49*s),.012*s,iron)
    rod(name+' handle top',(x-.055*s,y,z+.49*s),(x+.055*s,y,z+.49*s),.012*s,iron)
    rod(name+' handle right',(x+.055*s,y,z+.49*s),(x+.055*s,y,z+.41*s),.012*s,iron)
    light(name+' warm pool',(x,y,z+.21*s),(1,.38,.10),30*s,.13*s,kind='POINT')
lantern('Table lantern',.69,-.20,.85,.85)
lantern('Shelf lantern',-2.15,1.08,1.18,.65)
lantern('Floor lantern',1.88,-1.05,.09,1.25)
# Hanging low-poly paper lantern, ribbed but not smoothed.
cyl('Pendant cable',(-1.80,1.20,3.2),.012,.56,iron,6)
bpy.ops.mesh.primitive_uv_sphere_add(segments=12, ring_count=8, radius=1, location=(-1.80,1.20,2.82))
o=put(bpy.context.object,'Faceted glowing paper lantern',paper); o.scale=(.27,.27,.39)
for j in range(1,8):
    a=math.pi*j/8; z=2.82+.391*math.cos(a); r=.272*math.sin(a)
    pts=[(-1.80+r*math.cos(i*2*math.pi/12),1.20+r*math.sin(i*2*math.pi/12),z) for i in range(13)]
    tube('Paper lantern bamboo rib',pts,.008,terracotta)
for z in [2.44,3.20]: cyl('Pendant cap',(-1.80,1.20,z),.105,.038,iron,12)
text('Pendant Japanese lettering','や\nす\nら\nぎ',(-1.8,.925,2.83),.103,iron,font=jfont)
light('Paper lantern warm light',(-1.80,1.16,2.80),(1,.43,.15),110,.32,kind='POINT')
points=[]
for i in range(31):
    x=-2.43+i*.168; z=3.25-.37*math.sin(math.pi*i/30)
    points.append((x,2.54,z))
    if i%3==0:
        rod('Fairy light drop',(x,2.54,z),(x,2.54,z-.08),.008,iron)
        ico('Fairy light bulb',(x,2.54,z-.115),(.035,.035,.05),bulb,1)
tube('Draped festoon cable',points,.009,iron)

collection('07 • WALL ART / Tokyo and Mount Fuji')
# Artwork faces +X, attached to the apartment wall.
box('Tokyo print frame',(-2.577,2.04,2.56),(.045,.57,.77),wood)
box('Tokyo print paper',(-2.55,2.04,2.56),(.008,.52,.71),cream)
text('Tokyo kanji print','東\n京',(-2.54,2.04,2.65),.20,iron,(math.pi/2,0,math.pi/2),jfont)
text('Tokyo small caption','TOKYO',(-2.54,2.04,2.29),.052,iron,(math.pi/2,0,math.pi/2))
box('Fuji art frame',(-2.578,2.04,1.89),(.048,.57,.44),wood)
box('Fuji art paper',(-2.55,2.04,1.89),(.008,.52,.40),cream)
sunmat=material('Print vermilion',(.68,.19,.085))
sun=cyl('Fuji print sunset',(-2.54,2.04,1.94),.135,.003,sunmat,16); sun.rotation_euler.y=math.pi/2
mesh('Fuji print mountain',[(-2.531,1.80,1.70),(-2.531,2.04,2.01),(-2.531,2.27,1.70)],[(0,1,2)],blue)
mesh('Fuji snowcap',[(-2.529,1.969,1.916),(-2.529,2.04,2.01),(-2.529,2.11,1.916),(-2.529,2.06,1.93),(-2.529,2.02,1.90)],[(0,1,2,3,4)],white)

collection('08 • TOKYO / modeled skyline at street level')
street=material('Blue-hour asphalt',(.035,.044,.067))
box('Street nine point six metres below',(0,27,-9.72),(180,170,.20),street)
bldgmats=[material('City facade '+str(i),c) for i,c in enumerate([(.15,.17,.235),(.21,.235,.29),(.27,.27,.30),(.13,.19,.22),(.32,.29,.285),(.22,.20,.27)])]
windowoff=material('Unlit windows',(.047,.07,.12),.32,.15)
def building(name,x,y,w,d,h):
    base=-9.6
    box(name,(x,y,base+h/2),(w,d,h),random.choice(bldgmats),.055)
    box(name+' roof lip',(x,y,base+h+.08),(w+.12,d+.12,.17),concrete)
    rows=int(h/2.5); cols=max(2,int(w/.95))
    for row in range(rows):
        zz=base+1.25+row*2.5
        for col in range(cols):
            xx=x-w/2+(col+.5)*w/cols
            m=random.choices([amber,windowoff,coolwindow],[.46,.45,.09])[0]
            box(name+' front window',(xx,y-d/2-.012,zz),(.48,.022,.91),m)
            if m==amber: box('Window mullion',(xx,y-d/2-.03,zz),(.025,.02,.94),iron)
        box(name+' floor seam',(x,y-d/2-.033,zz-.75),(w,.05,.09),concrete)
        for col in range(max(2,int(d/1.15))):
            yy=y-d/2+.57+col*1.15
            box(name+' side window',(x+w/2+.012,yy,zz),(.025,.52,.89),random.choice([amber,windowoff,windowoff]))
    for i in range(random.randint(1,3)):
        box(name+' rooftop HVAC',(x+random.uniform(-w*.25,w*.25),y+random.uniform(-d*.25,d*.25),base+h+.43),(.8,.7,.65),concrete)
    if random.random()<.6:
        rod(name+' rooftop antenna',(x,y,base+h),(x,y,base+h+2),.035,iron)
        rod('Antenna crossbar',(x-.5,y,base+h+1.6),(x+.5,y,base+h+1.6),.02,iron)
    return base+h
for row,y in enumerate([15,25,39,57]):
    x=-34
    while x<40:
        w=random.uniform(3,6.3); dep=random.uniform(3.5,5.8)
        h=random.uniform(*[(7,13),(10,17),(12,22),(14,25)][row])
        building('Tokyo block %d / %.1f'%(row,x),x,y,w,dep,h)
        x+=w+random.uniform(.55,1.6)
# Japanese lit signs, sized as architectural signage rather than UI.
signpink=material('Sign faded coral',(.61,.10,.13),emission=.35)
signblue=material('Sign teal',(.06,.31,.33),emission=.3)
for x,y,z,words,col in [(-5,11.93,3.4,'喫茶\nこもれび',signpink),(7,11.8,3.5,'本\nと\n珈\n琲',signblue),(16,21.7,6.8,'東 京\nTOKYO',iron),(-14,21.8,5.4,'ホテル',signblue)]:
    box('Japanese shop sign',(x,y,z),(1.2,.18,2.55),col)
    text('Japanese sign lettering',words,(x,y-.105,z),.38,white,font=jfont)
# Elevated suburban train across the middle distance.
collection('09 • RAILWAY / green commuter train')
box('Elevated viaduct',(0,8.7,-3.0),(68,2.0,.45),concrete)
for x in range(-30,34,6): box('Railway concrete pier',(x,8.7,-6.4),(.55,1.4,6),concrete)
for yy in [8.2,9.2]: box('Steel train track',(0,yy,-2.73),(68,.08,.10),iron)
trainmetal=material('Commuter train silver',(.43,.49,.51),.5,.35)
trainstripe=material('Commuter train green',(.18,.40,.12))
for x in [-13,-6.4,.2,6.8,13.4]:
    box('Low-poly commuter carriage',(x,8.65,-1.78),(6.3,1.68,1.65),trainmetal,.16)
    box('Green train stripe',(x,7.793,-1.81),(6.14,.025,.26),trainstripe)
    for i in range(8):
        xx=x-2.72+i*.77
        box('Train warm window',(xx,7.79,-1.30),(.54,.028,.55),amber)
        if i in [2,5]: box('Train door outline',(xx,7.777,-1.75),(.63,.027,1.35),iron)
    for xx in [x-2,x+2]:
        wheel=cyl('Train wheel',(xx,8.1,-2.60),.24,1.1,iron,10); wheel.rotation_euler.x=math.pi/2
    box('Train rooftop AC',(x,8.65,-.83),(1.3,.78,.20),concrete)
for x in range(-30,35,8):
    rod('Catenary mast',(x,9.3,-3),(x,9.3,1.35),.045,iron)
    rod('Catenary arm',(x,7.8,1.24),(x,9.35,1.24),.045,iron)
for yy in [8.0,8.6,9.3]: rod('Overhead train wire',(-34,yy,1.12),(34,yy,1.12),.017,iron)

collection('10 • SKYTREE / stylized distant landmark')
tower=material('Skytree muted steel',(.26,.29,.42),.5,.35)
towerglow=material('Skytree blue illumination',(.25,.48,1),emission=2.3)
cx,cy=-.5,49
for a in [0,2.094,4.188]:
    rod('Skytree tapering leg',(cx+2*math.cos(a),cy+2*math.sin(a),-9.6),(cx+.23*math.cos(a),cy+.23*math.sin(a),15),.105,tower)
for z in range(-6,16,2):
    r=2.0*(15-z)/24+.20
    pts=[(cx+r*math.cos(a),cy+r*math.sin(a),z) for a in [0,2.094,4.188,6.283]]
    tube('Skytree triangular bracing',pts,.042,towerglow if z%4==0 else tower)
for z,r in [(13.4,.92),(14.2,.67),(17.5,.36)]:
    cyl('Skytree observation deck',(cx,cy,z),r,.36,tower,12,r2=r*.80)
    cyl('Skytree observation lights',(cx,cy,z+.20),r*.90,.06,towerglow,12)
rod('Skytree antenna',(cx,cy,14),(cx,cy,22),.09,tower)
ico('Skytree beacon',(cx,cy,22),(.10,.10,.14),signpink,1)

collection('11 • BLUE HOUR / sky and lighting')
world=bpy.data.worlds.new('Indigo dusk'); world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.18,.22,.39,1)
world.node_tree.nodes.get('Background').inputs[1].default_value=.32
scene.world=world
sky=material('Dusk gradient',(.23,.21,.34),emission=.65)
n=sky.node_tree.nodes; l=sky.node_tree.links
coord=n.new('ShaderNodeTexCoord'); sep=n.new('ShaderNodeSeparateXYZ'); ramp=n.new('ShaderNodeValToRGB')
ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
for i,(p,c) in enumerate([(0,(.43,.25,.26,1)),(.22,(.30,.23,.35,1)),(.55,(.12,.15,.29,1)),(1,(.055,.08,.18,1))]):
    e=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(p); e.position=p; e.color=c
l.new(coord.outputs['Generated'],sep.inputs[0]); l.new(sep.outputs['Z'],ramp.inputs[0]); l.new(ramp.outputs[0],n.get('Principled BSDF').inputs['Base Color']); l.new(ramp.outputs[0],n.get('Principled BSDF').inputs['Emission Color'])
box('Endless dusk sky',(0,100,22),(240,1,95),sky)
cloudmat=material('Polygon dusk clouds',(.16,.17,.28),emission=.22)
for i in range(18):
    ico('Faceted high cloud',(random.uniform(-65,65),85,random.uniform(9,25)),(random.uniform(4,9),.45,random.uniform(.25,.8)),cloudmat,1)
light('Cool evening fill',(1,5,8),(.44,.58,1),380,9,(0,0,.5))
light('Warm apartment spill',(-2.2,-1.2,2.1),(1,.52,.25),230,3,(0,-.2,.4))
light('Soft photographer fill',(3,-4,4),(.72,.78,1),95,5,(0,.5,1))
light('Soft city ambient',(0,18,19),(.48,.55,1),1600,22,(0,20,-1))

collection('12 • CAMERAS')
bpy.ops.object.camera_add(location=(6.1,-9.4,5.6))
cam=put(bpy.context.object,'Balcony hero camera')
cam.rotation_euler=(Vector((-.15,.85,1.1))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='PERSP'; cam.data.lens=43; cam.data.clip_end=300
cam.name='Alternate camera • architectural overview'
bpy.ops.object.camera_add(location=(1.65,-4.3,2.8))
cam=put(bpy.context.object,'Hero camera • cozy evening')
cam.rotation_euler=(Vector((-.25,1.7,1.55))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=27; cam.data.clip_end=300
scene.camera=cam
cam.data.dof.use_dof=False
scene.render.engine='CYCLES'
scene.cycles.samples=48 if '--preview' in sys.argv else 80
scene.cycles.use_denoising=True
scene.render.resolution_x=1500; scene.render.resolution_y=1200
scene.render.resolution_percentage=65 if '--preview' in sys.argv else 100
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(OUT/('balcony_preview.png' if '--preview' in sys.argv else 'cozy_tokyo_balcony.png'))
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.view_settings.exposure=.30
# Render compositor is kept minimal; local lights carry the warmth.
for area in bpy.context.screen.areas if bpy.context.screen else []:
    if area.type=='VIEW_3D':
        area.spaces.active.region_3d.view_perspective='CAMERA'
        area.spaces.active.shading.type='MATERIAL'
        area.spaces.active.shading.use_scene_world=True
        area.spaces.active.shading.use_scene_lights=True
        area.spaces.active.overlay.show_overlays=False
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.file.pack_all()
scene['texture_sources']='Poly Haven CC0: fine_grained_wood; fabric_pattern_07. Images packed.'
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'cozy_tokyo_balcony.blend'))
print('BALCONY_SAVED',len(scene.objects),'objects',flush=True)
bpy.ops.render.render(write_still=True)
print('BALCONY_RENDERED',scene.render.filepath,flush=True)
if '--preview' not in sys.argv:
    render_image=bpy.data.images.load(scene.render.filepath,check_existing=True)
    render_image.name='FINISHED • Cozy Tokyo Balcony'
    render_image.pack()
    for screen_layout in bpy.data.screens:
        if 'Rendering' in screen_layout.name:
            for area in screen_layout.areas:
                if area.type=='IMAGE_EDITOR': area.spaces.active.image=render_image
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'cozy_tokyo_balcony.blend'))
