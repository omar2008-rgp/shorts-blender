"""What If You Moved 10x Faster Than Everyone Else? — Blender Cycles scene.
Cafe interior, detailed toon-realistic character, 19 camera cuts synced to VO.
Run: blender -b -P speed10x_blender.py -- --frames A B --out-dir out --res 1080 1920 --samples 64
Frames 0..899 (30s @30fps). Captions/counter/audio added later in ffmpeg.
"""
import bpy, sys, os, math, argparse, random
from mathutils import Vector
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 899])
ap.add_argument('--out-dir', default='out')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920])
ap.add_argument('--samples', type=int, default=64)
ap.add_argument('--engine', default='CYCLES')
ap.add_argument('--hud-only', action='store_true')
ap.add_argument('--no-hud', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
FPS = 30
rnd = random.Random(7)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def mat(name, col, rough=0.45, metal=0.0, coat=0.0, emit=None, alpha=None, subsurf=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*[c**2.2 for c in col], 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if subsurf: b.inputs['Subsurface Weight'].default_value = subsurf
    if emit:
        b.inputs['Emission Color'].default_value = (*[c**2.2 for c in emit[0]], 1)
        b.inputs['Emission Strength'].default_value = emit[1]
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'DITHERED'
    return m

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True
    return o

def obj(kind, name, loc, scale=(1,1,1), material=None, rot=(0,0,0), parent=None, bevel=0.0, **kw):
    getattr(bpy.ops.mesh, f'primitive_{kind}_add')(location=loc, **kw)
    o = bpy.context.active_object; o.name = name; o.location = loc; o.scale = scale; o.rotation_euler = rot
    if material: o.data.materials.append(material)
    if bevel:
        bpy.ops.object.transform_apply(scale=True)
        md = o.modifiers.new('B', 'BEVEL'); md.width = bevel; md.segments = 4; md.limit_method = 'ANGLE'
    if parent: o.parent = parent
    return smooth(o)

def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    o.location = loc
    if parent: o.parent = parent
    return o

def capsule_between(name, material, radius=0.09):
    """Unit capsule along +X from origin, length 1; scaled/oriented per frame."""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=radius, location=(0,0,0))
    o = bpy.context.active_object; o.name = name
    for v in o.data.vertices:
        v.co.x = v.co.x + (0.5 if v.co.x > 0 else -0.5) + 0.5
    o.data.materials.append(material); return smooth(o)

def aim(o, a, b, thick=1.0):
    a, b = Vector(a), Vector(b); d = b - a
    o.location = a; o.scale = (max(d.length, 0.01), thick, thick)
    o.rotation_mode = 'QUATERNION'
    o.rotation_quaternion = Vector((1,0,0)).rotation_difference(d.normalized())

# ---------------- materials ----------------
SKIN  = mat('Skin', (0.96,0.62,0.42), 0.55, subsurf=0.25)
SKIN2 = mat('SkinPatron', (0.72,0.45,0.30), 0.55, subsurf=0.25)
HAIR  = mat('Hair', (0.10,0.06,0.04), 0.6)
HOOD  = mat('Hoodie', (0.02,0.45,0.48), 0.75)
TEE   = mat('Tee', (0.95,0.65,0.10), 0.7)
PANTS = mat('Pants', (0.13,0.16,0.28), 0.8)
SHOE  = mat('Shoe', (0.9,0.9,0.92), 0.5)
WHITE = mat('EyeWhite', (1,1,1), 0.15, coat=0.6)
IRIS  = mat('Iris', (0.16,0.08,0.03), 0.1, coat=0.8)
INK   = mat('Ink', (0.02,0.02,0.02), 0.6)
LIP   = mat('Lip', (0.62,0.25,0.22), 0.5)
WOOD  = mat('WoodDark', (0.32,0.18,0.09), 0.55, coat=0.25)
WOODL = mat('WoodLight', (0.55,0.36,0.20), 0.6)
WALL  = mat('Wall', (0.42,0.36,0.30), 0.9)
WALL2 = mat('WallTeal', (0.10,0.28,0.30), 0.9)
FLOOR = mat('Floor', (0.25,0.15,0.09), 0.4, coat=0.4)
CERAM = mat('Ceramic', (0.92,0.30,0.18), 0.18, coat=0.8)
COFFEE= mat('Coffee', (0.35,0.18,0.08), 0.25, coat=0.6)
GLASS = mat('Glass', (0.75,0.88,0.95), 0.05, alpha=0.18)
WATER = mat('Water', (0.65,0.82,0.95), 0.05, coat=1.0, alpha=0.75)
STEEL = mat('Steel', (0.75,0.78,0.82), 0.25, metal=1.0)
BRASS = mat('Brass', (0.72,0.5,0.2), 0.3, metal=1.0)
LEAF  = mat('Leaf', (0.12,0.42,0.18), 0.7)
BREAD = mat('Bread', (0.85,0.62,0.35), 0.8)
LETT  = mat('Lettuce', (0.35,0.75,0.3), 0.7)
TOM   = mat('Tomato', (0.85,0.15,0.1), 0.35, coat=0.5)
LAMP  = mat('LampGlow', (1,0.8,0.5), 0.4, emit=((1,0.72,0.38), 3.0))
NIGHT = mat('NightSky', (0.05,0.1,0.3), 1.0, emit=((0.1,0.2,0.55), 2.2))
FLY   = mat('FlyBody', (0.08,0.08,0.1), 0.3, coat=0.7)
WING  = mat('Wing', (0.9,0.95,1), 0.1, alpha=0.35)
GHOST = mat('Ghost', (0.4,0.85,0.9), 0.5, alpha=0.22, emit=((0.3,0.8,0.9), 0.7))

# ---------------- cafe set ----------------
obj('cube','Floor',(0,1.2,-0.06),(5,4.5,0.06),FLOOR)
for i in range(9):  # floor planks lines
    obj('cube',f'Plank{i}',(-4+i*1.0,1.2,0.005),(0.02,4.5,0.006),WOOD)
obj('cube','BackWall',(0,3.4,2.2),(5,0.15,2.4),WALL)
obj('cube','LeftWall',(-3.4,0.6,2.2),(0.15,3.2,2.4),WALL2)
obj('cube','Ceiling',(0,0.6,4.55),(5,3.4,0.12),WALL)
obj('cube','RightWall',(3.6,0.6,2.2),(0.15,3.2,2.4),WALL)
obj('cube','Wainscot',(0,3.22,0.55),(5,0.06,0.55),WOOD)
# window on back-left with night + rain beads
obj('cube','Night',(-1.7,3.28,2.15),(1.25,0.05,1.15),NIGHT)
for i in range(14):
    obj('uv_sphere',f'Star{i}',(-2.8+rnd.random()*2.2,3.24,1.3+rnd.random()*1.7),(0.02,0.01,0.02),
        mat(f'StarM{i}',(1,1,1),1,emit=((1,1,1),2)),segments=8,ring_count=6)
obj('uv_sphere','Moon',(-2.45,3.25,2.95),(0.22,0.03,0.22),mat('MoonM',(0.95,0.95,0.85),1,emit=((1,0.98,0.85),1.6)),segments=24,ring_count=16)
obj('cube','WinFrameT',(-1.7,3.14,3.32),(1.32,0.09,0.07),WOOD)
obj('cube','WinFrameB',(-1.7,3.14,0.98),(1.32,0.09,0.07),WOOD)
obj('cube','WinFrameL',(-3.0,3.14,2.15),(0.07,0.09,1.2),WOOD)
obj('cube','WinFrameR',(-0.4,3.14,2.15),(0.07,0.09,1.2),WOOD)
obj('cube','WinBarV',(-1.7,3.14,2.15),(0.035,0.06,1.17),WOOD)
obj('cube','WinBarH',(-1.7,3.14,2.15),(1.28,0.06,0.035),WOOD)
obj('cube','WinGlass',(-1.7,3.20,2.15),(1.26,0.015,1.14),GLASS)
RAIN=[]
for i in range(46):
    r=obj('uv_sphere',f'Rain{i}',(-2.9+rnd.random()*2.4,3.13,1.1+rnd.random()*2.1),
          (0.022,0.012,0.035),WATER,segments=12,ring_count=8)
    RAIN.append((r, r.location.z, 0.5+rnd.random()))
# counter right + espresso machine + shelves
obj('cube','Counter',(2.35,2.5,0.55),(1.15,0.75,0.55),WOOD,bevel=0.03)
obj('cube','CounterTop',(2.35,2.45,1.13),(1.25,0.85,0.05),WOODL,bevel=0.02)
obj('cube','Espresso',(2.5,2.75,1.5),(0.55,0.4,0.34),STEEL,bevel=0.04)
obj('cylinder','Boiler',(2.5,2.75,1.92),(0.3,0.3,0.1),STEEL,vertices=32)
obj('cube','DripTray',(2.5,2.32,1.2),(0.45,0.18,0.03),INK)
for i in range(3):
    obj('cylinder',f'CupStack{i}',(1.75,2.7,1.24+i*0.11),(0.09,0.09,0.055),WHITE,vertices=24)
for s in range(2):
    obj('cube',f'Shelf{s}',(2.2,3.28,2.35+s*0.55),(1.2,0.16,0.035),WOODL)
    for j in range(5):
        c=[CERAM,TEE,HOOD,LEAF,BRASS][(j+s)%5]
        obj('cylinder',f'Jar{s}_{j}',(1.35+j*0.42,3.28,2.52+s*0.55),(0.11,0.11,0.15),c,vertices=20)
        obj('cylinder',f'JarLid{s}_{j}',(1.35+j*0.42,3.28,2.69+s*0.55),(0.115,0.115,0.025),WOOD,vertices=20)
# menu board
obj('cube','Menu',(0.55,3.3,2.75),(0.75,0.05,0.5),mat('Chalk',(0.08,0.1,0.1),0.9),bevel=0.02)
for i in range(4):
    obj('cube',f'MenuLine{i}',(0.55,3.23,3.05-i*0.2),(0.55-i*0.06,0.01,0.025),mat(f'ChalkL{i}',(0.9,0.9,0.85),1))
# pendant lamps
LAMPS=[]
for i,x in enumerate((-1.2,0.4,2.0)):
    obj('cylinder',f'Cord{i}',(x,0.9,3.9),(0.015,0.015,0.7),INK,vertices=8)
    obj('cone',f'Shade{i}',(x,0.9,3.18),(0.34,0.34,0.22),BRASS,vertices=32)
    b=obj('uv_sphere',f'Bulb{i}',(x,0.9,3.02),(0.09,0.09,0.11),LAMP,segments=16,ring_count=12)
    LAMPS.append(b)
# hero table + patron table
def table(name,x,y):
    obj('cylinder',name+'Top',(x,y,0.78),(0.62,0.62,0.045),WOODL,vertices=40)
    obj('cylinder',name+'Leg',(x,y,0.38),(0.05,0.05,0.38),STEEL,vertices=16)
    obj('cylinder',name+'Base',(x,y,0.03),(0.34,0.34,0.03),STEEL,vertices=32)
table('HeroTable',-0.55,-0.15)
table('PatronTable',1.55,0.55)
def chair(name,x,y,ry):
    g=empty(name,(x,y,0)); g.rotation_euler=(0,0,ry)
    obj('cube',name+'Seat',(0,0,0.47),(0.26,0.25,0.035),WOOD,parent=g,bevel=0.02)
    obj('cube',name+'Back',(0,0.24,0.85),(0.26,0.035,0.4),WOOD,parent=g,bevel=0.02)
    for sx in (-1,1):
        for sy in (-1,1):
            obj('cylinder',name+'Leg',(sx*0.21,sy*0.2,0.23),(0.025,0.025,0.23),WOOD,parent=g,vertices=10)
    return g
chair('HeroChair',-0.55,0.55,math.pi)
chair('PatronChair',1.55,1.15,math.pi)
chair('Chair3',-2.2,0.9,2.6); table('Table3',-2.2,0.25)
# plant
obj('cylinder','Pot',(-2.9,-0.7,0.28),(0.3,0.3,0.28),CERAM,vertices=24)
for i in range(9):
    a=i/9*math.pi*2
    obj('uv_sphere',f'Leaf{i}',(-2.9+math.cos(a)*0.28,-0.7+math.sin(a)*0.28,0.85+ (i%3)*0.22),
        (0.09,0.04,0.3),LEAF,rot=(math.sin(a)*0.7,math.cos(a)*0.7,a),segments=12,ring_count=8)
# wall clock
clock=empty('Clock',(0.55,3.28,1.85))
obj('cylinder','ClockFace',(0,0,0),(0.34,0.34,0.035),WHITE,rot=(math.pi/2,0,0),parent=clock,vertices=40)
obj('torus','ClockRim',(0,-0.02,0),(0.34,0.34,0.34),WOOD,parent=clock,major_radius=1.0,minor_radius=0.09,major_segments=40,minor_segments=10)
for i in range(12):
    a=i/12*math.pi*2
    obj('cube',f'Tick{i}',(math.sin(a)*0.27,-0.045,math.cos(a)*0.27),(0.012,0.01,0.035),INK,rot=(0,a,0),parent=clock)
hourH=obj('cube','HourHand',(0,-0.05,0.07),(0.02,0.01,0.09),INK,parent=clock)
minH=obj('cube','MinHand',(0.1,-0.05,0.05),(0.015,0.01,0.13),INK,rot=(0,0.9,0),parent=clock)
secH=empty('SecHand',(0,-0.055,0),parent=clock)
obj('cube','SecNeedle',(0,0,0.11),(0.008,0.008,0.14),CERAM,parent=secH)

# ---------------- character builder ----------------
def character(name, skin, hair_col, top, bottom, hair_style=0):
    root=empty(name,(0,0,0))
    hips=empty(name+'Hips',(0,0,0.98),root)
    obj('uv_sphere',name+'Pelvis',(0,0,0.02),(0.21,0.15,0.14),bottom,parent=hips,segments=28,ring_count=18)
    torso=empty(name+'Torso',(0,0,0.08),hips)
    obj('uv_sphere',name+'Chest',(0,0,0.30),(0.26,0.18,0.34),top,parent=torso,segments=32,ring_count=20)
    obj('uv_sphere',name+'Belly',(0,-0.02,0.05),(0.23,0.17,0.2),top,parent=torso,segments=28,ring_count=18)
    head=empty(name+'Head',(0,0,0.78),torso)
    obj('cylinder',name+'Neck',(0,0,-0.06),(0.07,0.07,0.09),skin,parent=head,vertices=20)
    obj('uv_sphere',name+'Skull',(0,0,0.16),(0.205,0.19,0.24),skin,parent=head,segments=40,ring_count=28)
    obj('uv_sphere',name+'Jaw',(0,-0.045,0.015),(0.155,0.15,0.13),skin,parent=head,segments=28,ring_count=18)
    for sx in (-1,1):
        obj('uv_sphere',name+'Ear',(sx*0.2,0,0.14),(0.035,0.05,0.06),skin,parent=head,segments=14,ring_count=10)
        obj('uv_sphere',name+'EyeW',(sx*0.078,-0.16,0.20),(0.052,0.035,0.062),WHITE,parent=head,segments=20,ring_count=14)
    hm2=mat(name+'BrowM',hair_col,0.6)
    irisL=obj('uv_sphere',name+'IrisL',(-0.078,-0.19,0.20),(0.027,0.014,0.034),IRIS,parent=head,segments=16,ring_count=12)
    irisR=obj('uv_sphere',name+'IrisR',(0.078,-0.19,0.20),(0.027,0.014,0.034),IRIS,parent=head,segments=16,ring_count=12)
    browL=obj('uv_sphere',name+'BrowL',(-0.078,-0.185,0.272),(0.058,0.016,0.014),hm2,parent=head,segments=14,ring_count=8)
    browR=obj('uv_sphere',name+'BrowR',(0.078,-0.185,0.272),(0.058,0.016,0.014),hm2,parent=head,segments=14,ring_count=8)
    obj('uv_sphere',name+'Nose',(0,-0.20,0.115),(0.032,0.045,0.05),skin,parent=head,segments=16,ring_count=12)
    for sx in (-1,1):
        obj('uv_sphere',name+'Cheek',(sx*0.125,-0.155,0.075),(0.05,0.03,0.04),
            mat(name+'Blush',(0.95,0.5,0.42),0.7),parent=head,segments=14,ring_count=10)
    # mouth: torus arc scaled; animate scale for expressions
    mouth=obj('torus',name+'Mouth',(0,-0.175,0.035),(0.055,0.055,0.055),LIP,parent=head,
              major_radius=1.0,minor_radius=0.16,major_segments=24,minor_segments=8)
    mouth.rotation_euler=(0,0,math.pi)  # arc opening up = smile-ish; lower half hidden in jaw
    # hair cap + fringe blobs
    hm=mat(name+'HairM',hair_col,0.55)
    obj('uv_sphere',name+'HairCap',(0,0.055,0.285),(0.222,0.21,0.235),hm,parent=head,segments=36,ring_count=24)
    for i,(fx,fz,fs) in enumerate([(-0.16,0.36,0.055),(-0.09,0.415,0.07),(-0.01,0.44,0.078),(0.08,0.425,0.072),(0.155,0.38,0.06),(0.19,0.30,0.05),(-0.19,0.29,0.048)]):
        o=obj('uv_sphere',name+f'Fringe{i}',(fx,-0.125,fz),(fs*1.15,fs*0.75,fs*0.95),hm,parent=head,segments=16,ring_count=12)
        o.rotation_euler=(0.25,0,fx*1.6)
    if hair_style==1:  # bun
        obj('uv_sphere',name+'Bun',(0,0.16,0.42),(0.11,0.11,0.11),hm,parent=head,segments=20,ring_count=14)
    # legs (static-ish, posed per frame via rotation of thigh/shin groups)
    legs={}
    for side,sx in (('L',-1),('R',1)):
        thigh=empty(name+'Thigh'+side,(sx*0.11,0,-0.02),hips)
        obj('uv_sphere',name+'ThighM'+side,(0,0,-0.22),(0.095,0.1,0.26),bottom,parent=thigh,segments=20,ring_count=14)
        shin=empty(name+'Shin'+side,(0,0,-0.46),thigh)
        obj('uv_sphere',name+'ShinM'+side,(0,0,-0.2),(0.075,0.08,0.24),bottom,parent=shin,segments=20,ring_count=14)
        obj('cube',name+'Shoe'+side,(0,-0.06,-0.46),(0.085,0.16,0.055),SHOE,parent=shin,bevel=0.03)
        legs[side]=(thigh,shin)
    # arms: capsule segments aimed each frame + hand with fingers
    arms={}
    for side in ('L','R'):
        up=capsule_between(name+'Upper'+side,top,0.085)
        fo=capsule_between(name+'Fore'+side,skin,0.065)
        hand=empty(name+'Hand'+side,(0,0,0))
        obj('uv_sphere',name+'Palm'+side,(0,0,0),(0.065,0.035,0.085),skin,parent=hand,segments=18,ring_count=12)
        fingers=[]
        for fi in range(4):
            f=capsule_between(name+f'Finger{side}{fi}',skin,0.016)
            fingers.append(f)
        thumb=capsule_between(name+'Thumb'+side,skin,0.018)
        arms[side]=dict(up=up,fo=fo,hand=hand,fingers=fingers,thumb=thumb)
    return dict(root=root,hips=hips,torso=torso,head=head,legs=legs,arms=arms,
                iris=(irisL,irisR),brows=(browL,browR),mouth=mouth)

hero=character('Hero',SKIN,(0.23,0.13,0.07),HOOD,PANTS)
# hoodie details
obj('torus','HoodRim',(0,0.05,0.62),(0.16,0.16,0.16),HOOD,parent=hero['torso'],rot=(1.2,0,0),
    major_radius=1.0,minor_radius=0.28,major_segments=28,minor_segments=10)
obj('cube','Pocket',(0,-0.17,0.02),(0.14,0.03,0.09),HOOD,parent=hero['torso'],bevel=0.02)
obj('cube','TeeV',(0,-0.165,0.48),(0.07,0.02,0.1),TEE,parent=hero['torso'],bevel=0.015)
for sx in (-1,1):
    obj('cylinder','String',(sx*0.06,-0.185,0.42),(0.012,0.012,0.09),WHITE,parent=hero['torso'],vertices=8)
patron=character('Patron',SKIN2,(0.25,0.12,0.06),mat('PatronTop',(0.62,0.2,0.28),0.75),
                 mat('PatronPants',(0.2,0.2,0.22),0.8),hair_style=1)

# ghost copies for blur zip (simple translucent hero silhouette)
ghosts=[]
for i in range(4):
    g=empty(f'Ghost{i}',(0,0,0))
    obj('uv_sphere',f'GhostBody{i}',(0,0,1.15),(0.27,0.19,0.55),GHOST,parent=g,segments=20,ring_count=14)
    obj('uv_sphere',f'GhostHead{i}',(0,0,1.95),(0.21,0.2,0.24),GHOST,parent=g,segments=20,ring_count=14)
    ghosts.append(g)

# ---------------- props: mug, droplets, fly, sandwich ----------------
mug=empty('Mug',(0,0,0))
obj('cylinder','MugBody',(0,0,0),(0.085,0.085,0.11),CERAM,parent=mug,vertices=36)
obj('cylinder','MugCoffee',(0,0,0.095),(0.075,0.075,0.012),COFFEE,parent=mug,vertices=32)
obj('torus','MugHandle',(0.105,0,0),(0.055,0.055,0.055),CERAM,parent=mug,rot=(0,math.pi/2,0),
    major_radius=1.0,minor_radius=0.22,major_segments=24,minor_segments=10)
obj('cylinder','Saucer',(-0.55,-0.35,0.835),(0.14,0.14,0.015),WHITE,vertices=32)
DROPS=[]
for i in range(16):
    d=obj('uv_sphere',f'Drop{i}',(0,0,0),(0.016,0.016,0.024),COFFEE,segments=14,ring_count=10)
    DROPS.append((d, Vector((rnd.uniform(-0.14,0.14),rnd.uniform(-0.1,0.1),rnd.uniform(0,0.3)))))
fly=empty('Fly',(0,0,0))
obj('uv_sphere','FlyAbdomen',(0,0.035,0),(0.035,0.055,0.035),FLY,parent=fly,segments=18,ring_count=12)
obj('uv_sphere','FlyHead',(0,-0.045,0.01),(0.032,0.032,0.032),FLY,parent=fly,segments=16,ring_count=12)
for sx in (-1,1):
    obj('uv_sphere','FlyEye',(sx*0.02,-0.07,0.025),(0.016,0.012,0.018),mat('FlyEyeM',(0.7,0.1,0.1),0.2,coat=0.8),parent=fly,segments=12,ring_count=8)
wingL=obj('uv_sphere','WingL',(-0.07,0.01,0.045),(0.075,0.035,0.006),WING,parent=fly,segments=14,ring_count=8)
wingR=obj('uv_sphere','WingR',(0.07,0.01,0.045),(0.075,0.035,0.006),WING,parent=fly,segments=14,ring_count=8)
# patron sandwich + plate, hero sandwich
def sandwich(name,x,y,z):
    g=empty(name,(x,y,z))
    obj('cylinder',name+'Plate',(0,0,0.01),(0.17,0.17,0.015),WHITE,parent=g,vertices=32)
    obj('cube',name+'BreadB',(0,0,0.05),(0.11,0.09,0.025),BREAD,parent=g,bevel=0.02)
    obj('cube',name+'Lett',(0,0,0.085),(0.125,0.105,0.012),LETT,parent=g,bevel=0.01)
    obj('cylinder',name+'Tom',(0,0,0.105),(0.075,0.075,0.012),TOM,parent=g,vertices=24)
    obj('cube',name+'BreadT',(0,0,0.14),(0.11,0.09,0.03),BREAD,parent=g,bevel=0.025)
    return g
sandP=sandwich('SandP',1.55,0.42,0.83)
sandH=sandwich('SandH',-0.28,-0.42,0.83)
# steam wisps over hero mug spot
STEAM=[]
for i in range(6):
    s=obj('uv_sphere',f'Steam{i}',(0,0,0),(0.03,0.03,0.05),mat(f'SteamM{i}',(1,1,1),1,alpha=0.07),segments=12,ring_count=8)
    STEAM.append(s)

# ---------------- lights ----------------
def light(name,typ,loc,energy,color,size=1.0,rot=(0,0,0)):
    d=bpy.data.lights.new(name,typ); d.energy=energy; d.color=color
    if typ=='AREA': d.size=size
    o=bpy.data.objects.new(name,d); bpy.context.collection.objects.link(o)
    o.location=loc; o.rotation_euler=rot; return o
light('Key','AREA',(-1.6,-2.6,3.4),550,(1,0.86,0.7),2.2,(math.radians(55),0,math.radians(-18)))
light('Fill','AREA',(2.6,-2.2,2.2),260,(0.75,0.85,1),2.6,(math.radians(65),0,math.radians(25)))
light('WindowBlue','AREA',(-1.7,3.1,2.2),500,(0.45,0.65,1),2.4,(math.radians(90),0,math.pi))
light('LampWarm','POINT',(0.4,0.9,2.9),60,(1,0.75,0.45))
light('Rim','AREA',(0.8,2.8,3.2),420,(1,0.9,0.75),1.6,(math.radians(120),0,math.radians(160)))
world=bpy.data.worlds.new('W'); scene.world=world; world.use_nodes=True
world.node_tree.nodes['Background'].inputs[0].default_value=(0.05,0.07,0.12,1)
world.node_tree.nodes['Background'].inputs[1].default_value=0.3

# ---------------- camera ----------------
cd=bpy.data.cameras.new('Cam'); cd.sensor_fit='HORIZONTAL'; cd.lens=30
cd.dof.use_dof=True; cd.dof.aperture_fstop=4.5
focus=empty('Focus',(0,0,1.4)); cd.dof.focus_object=focus
cam=bpy.data.objects.new('Camera',cd); bpy.context.collection.objects.link(cam)
tc=cam.constraints.new('TRACK_TO'); tc.target=focus; tc.track_axis='TRACK_NEGATIVE_Z'; tc.up_axis='UP_Y'
scene.camera=cam
# cuts: (t_start, cam_pos, look_at, lens) — hero at (-0.55,0.1), patron (1.55,0.8)
CUTS=[
 (0.0,  (-0.25,-1.95,1.6), (-0.55,0.1,1.35), 30),
 (1.55, (-1.25,-1.15,1.5), (-0.5,-0.2,1.15), 38),   # mug catch macro-ish
 (3.0,  (-0.1,-1.7,1.95),  (-0.55,0.1,1.62), 42),   # face reaction
 (4.6,  (-1.5,-0.9,1.25),  (-0.45,-0.25,1.05), 40), # droplets
 (6.5,  (-0.9,-2.3,1.9),   (-1.4,1.6,1.9), 30),     # window rain wide
 (8.0,  (-2.15,1.1,2.2),   (-1.7,3.3,2.1), 44),     # rain beads macro
 (9.5,  (0.35,-2.1,1.8),   (-0.2,0.2,1.5), 34),     # fly approach
 (11.2, (0.15,-1.45,1.9),(-0.3,-0.05,1.68), 46),  # pinch macro
 (13.0, (-0.2,-1.8,2.0),   (-0.55,0.1,1.65), 40),   # smirk face
 (14.3, (0.5,-3.1,1.9),    (0.5,0.5,1.2), 27),      # blur zip wide
 (15.8, (2.5,-1.5,1.8),    (1.55,0.8,1.45), 40),    # patron frozen
 (17.7, (1.05,-0.75,1.7),  (1.55,0.85,1.5), 46),    # patron chew macro
 (19.5, (-0.05,-1.9,1.55), (-0.4,-0.3,1.0), 38),    # hero lunch
 (21.0, (-1.35,-1.3,1.95), (-0.55,0.1,1.6), 42),    # bored face
 (21.6, (0.55,0.9,2.05),   (0.55,3.28,1.85), 46),   # clock
 (23.2, (-0.15,-2.2,1.85), (-0.55,0.1,1.5), 33),    # hero waits
 (24.6, (-0.25,-1.95,1.6), (-0.55,0.1,1.35), 30),    # loop setup = cut1
 (26.2, (-1.25,-1.15,1.5), (-0.5,-0.2,1.15), 38),    # catch again
 (27.6, (-0.05,-1.65,1.95),(-0.55,0.1,1.62), 44),    # final calm face
]

# ---------------- animation helpers ----------------
def sm(x): x=max(0.0,min(1.0,x)); return x*x*(3-2*x)
def lerp(a,b,x): return a+(b-a)*max(0.0,min(1.0,x))
def pw(t,pts):
    if t<=pts[0][0]: return pts[0][1]
    for (t0,v0),(t1,v1) in zip(pts,pts[1:]):
        if t<=t1: return lerp(v0,v1,(t-t0)/(t1-t0))
    return pts[-1][1]
def pwv(t,pts):
    if t<=pts[0][0]: return Vector(pts[0][1])
    for (t0,v0),(t1,v1) in zip(pts,pts[1:]):
        if t<=t1: return Vector(v0).lerp(Vector(v1),sm((t-t0)/(t1-t0)))
    return Vector(pts[-1][1])

HERO_POS=Vector((-0.55,0.18,0))
def pose_char(ch,pos,ry,lean,head_rx,head_rz,handL,handR,grip=0.0,pinch=0.0,expr='smile',eye_look=(0,0),sit=1.0,bob=0.0):
    ch['root'].location=pos+Vector((0,0,bob)); ch['root'].rotation_euler=(0,0,ry)
    ch['hips'].location=(0,0,lerp(0.98,0.52,sit))
    ch['torso'].rotation_euler=(lean,0,0)
    ch['head'].rotation_euler=(head_rx,0,head_rz)
    for side in ('L','R'):
        thigh,shin=ch['legs'][side]
        thigh.rotation_euler=(lerp(0,-1.45,sit),0,0)
        shin.rotation_euler=(lerp(0,1.4,sit),0,0)
    bpy.context.view_layer.update()
    for side,hand_t in (('L',handL),('R',handR)):
        sx=-1 if side=='L' else 1
        shoulder=ch['torso'].matrix_world @ Vector((sx*0.27,0,0.52))
        hand_t=Vector(hand_t)
        elbow=shoulder.lerp(hand_t,0.5)+Vector((sx*0.14,0.1,-0.16))
        arm=ch['arms'][side]
        aim(arm['up'],shoulder,elbow); aim(arm['fo'],elbow,hand_t)
        arm['hand'].location=hand_t
        arm['hand'].rotation_euler=(0.4,0,sx*0.3)
        for fi,f in enumerate(arm['fingers']):
            base=hand_t+Vector(((fi-1.5)*0.032,-0.05,-0.03))
            curl=grip*0.09+pinch*(0.05 if fi<2 else 0.0)
            tip=base+Vector((0,-0.055+curl*0.4,-0.05+curl))
            aim(f,base,tip)
        tb=hand_t+Vector((-sx*0.055,-0.03,0.01))
        aim(arm['thumb'],tb,tb+Vector((-sx*0.03,-0.05,-0.03+grip*0.05)))
    # expression
    brows={'shock':(0.35,-0.35,0.03),'smile':(0.08,-0.08,0.0),'smirk':(0.28,-0.05,0.015),
           'bored':(-0.12,0.12,-0.02),'focus':(-0.3,0.3,-0.015),'calm':(0.05,-0.05,0.005)}[expr]
    ch['brows'][0].rotation_euler=(0,brows[0],0); ch['brows'][1].rotation_euler=(0,brows[1],0)
    for b in ch['brows']: b.location.z=0.272+brows[2]
    ms={'shock':(0.045,0.045,0.09),'smile':(0.06,0.06,0.035),'smirk':(0.06,0.06,0.02),
        'bored':(0.045,0.045,0.012),'focus':(0.04,0.04,0.02),'calm':(0.055,0.055,0.028)}[expr]
    ch['mouth'].scale=ms
    for i,iris in enumerate(ch['iris']):
        sx=-1 if i==0 else 1
        iris.location=(sx*0.078+eye_look[0],-0.19,0.20+eye_look[1])

def mug_state(t):
    """returns (pos, rot_euler, droplets_on)"""
    table=Vector((-0.55,-0.35,0.95))
    if t<1.2:  # resting, starts tipping at 1.2
        tip=sm((t-1.05)/0.35)*0.5
        return table+Vector((tip*0.06,0,tip*0.02)),(0,tip,0),0.0
    if t<1.55:  # falling slowly (his POV), hero hand incoming
        u=(t-1.2)/0.35
        return table+Vector((0.05+u*0.1,0,0.02-u*u*0.16)),(0,0.5+u*0.7,0.15*u),u
    if t<6.5:  # caught, held up, droplets frozen then settle back
        held=pwv(t,[(1.55,(-0.4,-0.32,0.86)),(2.2,(-0.38,-0.3,1.28)),(4.6,(-0.36,-0.28,1.22)),(6.5,(-0.5,-0.34,0.97))])
        return held,(0,lerp(1.2,0.08,sm((t-1.55)/0.8)),0),max(0.0,1-(t-2.6)/1.6)
    if t<24.6: return table,(0,0,0),0.0
    if t<25.9:  # slips again (loop)
        tip=sm((t-24.9)/0.5)*0.5
        return table+Vector((tip*0.06,0,tip*0.02)),(0,tip,0),0.0
    if t<26.3:
        u=(t-25.9)/0.4
        return table+Vector((0.05+u*0.1,0,0.02-u*u*0.16)),(0,0.5+u*0.7,0.15*u),u
    held=pwv(t,[(26.3,(-0.4,-0.32,0.86)),(27.2,(-0.38,-0.3,1.24)),(30.0,(-0.38,-0.3,1.24))])
    return held,(0,lerp(1.2,0.08,sm((t-26.3)/0.8)),0),max(0.0,1-(t-27.4)/1.6)

def set_state(t):
    if A.hud_only: return
    mpos,mrot,drop_on=mug_state(t)
    mug.location=mpos; mug.rotation_euler=mrot
    for d,off in DROPS:
        d.hide_render=drop_on<=0.01
        d.location=mpos+Vector((0.03,0,0.13))+off*drop_on
        s=0.5+0.5*drop_on; d.scale=(0.016*s,0.016*s,0.026*s)
    for i,s in enumerate(STEAM):
        ph=(t*0.25+i/6)%1.0
        s.location=mpos+Vector((math.sin(ph*9+i)*0.03,0,0.16+ph*0.35))
        s.scale=(0.02+ph*0.05,)*3; s.hide_render=drop_on>0.3
    # rain beads creep down extremely slowly
    for r,z0,sp in RAIN:
        r.location.z=z0-((t*0.008*sp)%0.5)
    # fly: enters 9.5, plucked at 12.2, held, released 13.4
    if t<9.5: fly.hide_render=True; fly.location=(1.6,-0.6,1.9)
    elif t<12.2:
        fly.hide_render=False
        u=sm((t-9.5)/2.7)
        fly.location=Vector((1.6,-0.6,1.9)).lerp(Vector((-0.28,-0.02,1.78)),u)+Vector((0,math.sin(t*7)*0.03,math.sin(t*9)*0.025))
        fly.rotation_euler=(0,0,1.2)
    elif t<13.4:
        fly.hide_render=False; fly.location=(-0.28,-0.06,1.76); fly.rotation_euler=(0.4,0,1.2)
    elif t<14.3:
        fly.hide_render=False; u=sm((t-13.4)/0.9)
        fly.location=Vector((-0.28,-0.06,1.76)).lerp(Vector((-1.9,1.8,2.5)),u)
    else: fly.hide_render=True
    flap=math.sin(t* (6 if 9.5<t<12.2 else 40))*0.7
    wingL.rotation_euler=(0,0,0.5+flap*0.4); wingR.rotation_euler=(0,0,-0.5-flap*0.4)
    # clock second hand barely moves (10x slower), tiny ticks
    secH.rotation_euler=(0,-(t*0.006+math.sin(t*6.28)*0.002),0)
    # hero hands/pose per beat
    catch_hand=mpos+Vector((-0.02,0.02,-0.13))
    if t<1.2:
        hR=Vector((-0.28,-0.3,0.88)); hL=Vector((-0.85,-0.28,0.86)); expr='calm'; grip=0.15; pinch=0
    elif t<6.5:
        hR=catch_hand; hL=Vector((-0.85,-0.28,0.86)); expr='shock' if t<2.6 else 'smile'; grip=0.85; pinch=0
    elif t<9.5:
        hR=Vector((-0.3,-0.25,0.9)); hL=Vector((-0.85,-0.28,0.86)); expr='awe' if False else 'smile'; grip=0.1; pinch=0
    elif t<13.4:
        hR=Vector((-0.28,-0.04,1.66)); hL=Vector((-0.85,-0.28,0.86)); expr='focus' if t<12.2 else 'smirk'; grip=0.2; pinch=sm((t-11.4)/0.8)
    elif t<17.7:  # zip around patron + back (blur)
        u=(t-14.3)/3.4
        hR=Vector((-0.3,-0.25,0.9)); hL=Vector((-0.85,-0.28,0.86)); expr='smirk'; grip=0.1; pinch=0
    elif t<21.5:  # eating lunch slowly, bored
        chew=math.sin(t*2.2)*0.03
        hR=Vector((-0.42,-0.38,1.05+chew)); hL=Vector((-0.8,-0.3,0.88)); expr='bored'; grip=0.5; pinch=0
    elif t<24.6:
        hR=Vector((-0.3,-0.28,0.88)); hL=Vector((-0.85,-0.28,0.86)); expr='bored'; grip=0.1; pinch=0
    elif t<26.3:
        hR=catch_hand if t>25.7 else Vector((-0.28,-0.3,0.88)); hL=Vector((-0.85,-0.28,0.86))
        expr='calm' if t<25.9 else 'smile'; grip=0.85 if t>25.7 else 0.15; pinch=0
    else:
        hR=catch_hand; hL=Vector((-0.85,-0.28,0.86)); expr='calm'; grip=0.85; pinch=0
    # hero root: zip during blur beat
    if 14.3<=t<17.7:
        u=(t-14.3)/3.4
        path=[Vector((-0.55,0.18,0)),Vector((0.5,-0.55,0)),Vector((1.55,-0.35,0)),
              Vector((2.35,0.7,0)),Vector((1.2,1.55,0)),Vector((-0.55,0.18,0))]
        seg=min(int(u*5),4); lu=sm(u*5-seg)
        hpos=path[seg].lerp(path[seg+1],lu)
        sit=1-sm(min(u*6,1))+sm(max(0,(u-0.86)/0.14))
        ry=math.atan2((path[seg+1]-path[seg]).x,-(path[seg+1]-path[seg]).y)
        bob=abs(math.sin(t*14))*0.05
        lean=0.28
        for i,g in enumerate(ghosts):
            gu=max(0.0,u-(i+1)*0.018); gseg=min(int(gu*5),4); glu=sm(gu*5-gseg)
            g.location=path[gseg].lerp(path[gseg+1],glu); g.hide_render=False
            for c in g.children: c.hide_render=False
        # hands trail
        hR=hpos+Vector((0.35,0.25,0.95)); hL=hpos+Vector((-0.35,0.25,0.95))
    else:
        hpos=HERO_POS; sit=1.0; ry=0.12; bob=math.sin(t*1.6)*0.008; lean=0.1+ (0.12 if expr=='shock' else 0)
        for g in ghosts:
            g.hide_render=True
            for c in g.children: c.hide_render=True
    look=(0.012,0.004) if t<6.5 else ((-0.012,0.006) if t<9.5 else (0.01,-0.004))
    pose_char(hero,hpos,ry,lean,0.06+ (0.1 if expr=='bored' else 0),0.05*math.sin(t*0.8),
              hL,hR,grip=grip,pinch=pinch,expr=expr,eye_look=look,sit=sit,bob=bob)
    # patron: frozen slow chew, sandwich rises glacially
    chew=math.sin(t*0.9)*0.012
    ppos=Vector((1.55,0.95,0))
    sand_y=0.42+sm((t-15)/9)*0.3; sand_z=0.83+sm((t-15)/9)*0.42
    sandP.location=(1.55,sand_y,sand_z); sandP.rotation_euler=(sm((t-15)/9)*-0.5,0,0)
    pose_char(patron,ppos,-0.15,0.14,0.16+chew,0.03,
              Vector((1.22,0.55,0.88)),Vector((1.72,sand_y-0.05,sand_z+0.02)),
              grip=0.6,expr='bored',eye_look=(0,-0.008),sit=1.0,bob=math.sin(t*0.7)*0.005)
    # camera cuts with drift
    cut=CUTS[0]
    for c in CUTS:
        if t>=c[0]: cut=c
    ct,cp,lk,lens=cut
    age=t-ct
    drift=Vector((math.sin(age*0.7)*0.05,-age*0.045,math.sin(age*0.55)*0.03))
    cam.location=Vector(cp)+drift
    focus.location=Vector(lk)
    cd.lens=lens+age*1.2
    cd.dof.aperture_fstop=3.2 if lens>=42 else 5.0

# ---------------- render setup ----------------
scene.render.engine=A.engine
scene.render.resolution_x,scene.render.resolution_y=A.res
scene.render.resolution_percentage=100
scene.render.fps=FPS
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
if A.engine=='CYCLES':
    cy=scene.cycles; cy.samples=A.samples; cy.use_denoising=True
    cy.denoiser='OPENIMAGEDENOISE'
    cy.max_bounces=6; cy.transmission_bounces=4; cy.transparent_max_bounces=8
    cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.03
    cy.device='CPU'
else:
    ee=scene.eevee; ee.taa_render_samples=64; ee.use_shadow=True
    ee.use_raytracing=True
scene.render.use_motion_blur=True
scene.render.motion_blur_shutter=0.35
def on_frame(scn,*a): set_state(scn.frame_current/FPS)
bpy.app.handlers.frame_change_pre.append(on_frame)
set_state(A.frames[0]/FPS)
scene.frame_start,scene.frame_end=A.frames
os.makedirs(A.out_dir,exist_ok=True)
if A.hud_only:
    for o in bpy.data.objects: o.hide_render=True
    scene.render.film_transparent=True
    if A.engine=='CYCLES': scene.cycles.samples=1; scene.cycles.use_denoising=False
    scene.render.filepath=os.path.join(A.out_dir,'h_')
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    bpy.ops.render.render(animation=True)
    print('DONE HUD',A.frames); sys.exit()
scene.render.filepath=os.path.join(A.out_dir,'f_')
scene.render.image_settings.file_format='PNG'
bpy.ops.render.render(animation=True)
print('DONE',A.frames,A.engine)
