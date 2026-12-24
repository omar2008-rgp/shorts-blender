"""What If You Fell Through Earth? 28,000 km/h — Blender Cycles science scene.
No characters: hero = Earth / cutaway layers / core / capsule object.
Run: blender -b -P science_earth.py -- --frames A B --out-dir out --res 720 1280 --samples 24
Frames 0..899 (30s @30fps). Captions/counter/audio added later in ffmpeg.
NOTE: pushed as template/speed10x.py to trigger existing render-speed10x workflow.
"""
import bpy, sys, os, math, argparse, random
from mathutils import Vector
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 899])
ap.add_argument('--out-dir', default='out')
ap.add_argument('--res', type=int, nargs=2, default=[720, 1280])
ap.add_argument('--samples', type=int, default=24)
ap.add_argument('--engine', default='CYCLES')
ap.add_argument('--hud-only', action='store_true')
ap.add_argument('--no-hud', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
FPS = 30
# SCALE SYSTEM (v2 proportion fix): Earth radius R=2.25 units in EVERY shot.
# Real Earth ratios (R=6371km): inner core 1220km=.19R, outer core top 3480km=.55R,
# mantle top ~6340km=.995R (crust stylized to .97R so it reads), Moon .27R (shown .19R, farther).
# Capsule: 0.42 wide x 0.84 tall (0.19R wide) in every shot, never rescaled.
# Tunnel/hole diameter 0.60 (0.27R) everywhere: capsule fits with clearance.
# Atmosphere shell 1.018R, clouds 1.009R. Space & cutaway cameras matched distance/lens
# so Earth is the same screen size across the cut.
rnd = random.Random(11)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

def srgb(c): return tuple(v**2.2 for v in c)
def mat(name, col, rough=0.5, metal=0.0, coat=0.0, emit=None, alpha=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*srgb(col), 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    if emit:
        b.inputs['Emission Color'].default_value = (*srgb(emit[0]), 1)
        b.inputs['Emission Strength'].default_value = emit[1]
    if alpha is not None:
        b.inputs['Alpha'].default_value = alpha
        m.surface_render_method = 'DITHERED'
    return m

def noise_mat(name, stops, scale=2.2, detail=6.0, rough=0.55, emit_strength=0.0, bump=0.25):
    """Procedural noise -> color ramp material (continents / lava / core)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale
    nz.inputs['Detail'].default_value = detail
    nz.inputs['Roughness'].default_value = 0.65
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = stops[0][0]
    ramp.color_ramp.elements[0].color = (*srgb(stops[0][1]), 1)
    ramp.color_ramp.elements[1].position = stops[-1][0]
    ramp.color_ramp.elements[1].color = (*srgb(stops[-1][1]), 1)
    for pos, col in stops[1:-1]:
        e = ramp.color_ramp.elements.new(pos); e.color = (*srgb(col), 1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Base Color'])
    if emit_strength:
        nt.links.new(ramp.outputs['Color'], b.inputs['Emission Color'])
        b.inputs['Emission Strength'].default_value = emit_strength
    if bump:
        bp = nt.nodes.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = bump
        bp.inputs['Distance'].default_value = 0.08
        nt.links.new(nz.outputs['Fac'], bp.inputs['Height'])
        nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    b.inputs['Roughness'].default_value = rough
    return m

def alpha_noise_mat(name, col, scale=3.0, lo=0.52, hi=0.72, emit_strength=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    nz = nt.nodes.new('ShaderNodeTexNoise')
    nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = 7.0
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = lo; ramp.color_ramp.elements[0].color = (0,0,0,1)
    ramp.color_ramp.elements[1].position = hi; ramp.color_ramp.elements[1].color = (1,1,1,1)
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    nt.links.new(nz.outputs['Fac'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], b.inputs['Alpha'])
    b.inputs['Base Color'].default_value = (*srgb(col), 1)
    b.inputs['Roughness'].default_value = 0.9
    if emit_strength:
        b.inputs['Emission Color'].default_value = (*srgb(col), 1)
        b.inputs['Emission Strength'].default_value = emit_strength
    m.surface_render_method = 'DITHERED'
    return m

def fresnel_mat(name, col, strength=1.6):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    fr = nt.nodes.new('ShaderNodeFresnel'); fr.inputs['IOR'].default_value = 1.25
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Color'].default_value = (*srgb(col), 1); em.inputs['Strength'].default_value = strength
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    nt.links.new(fr.outputs['Fac'], mix.inputs['Fac'])
    nt.links.new(tr.outputs[0], mix.inputs[1]); nt.links.new(em.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs['Surface'])
    m.surface_render_method = 'DITHERED'
    return m

GROUPS = {}
def reg(group, o):
    GROUPS.setdefault(group, []).append(o); return o
def smooth(o):
    if o.type == 'MESH':
        for p in o.data.polygons: p.use_smooth = True
    return o
def obj(kind, name, loc, scale=(1,1,1), material=None, rot=(0,0,0), parent=None, group=None, **kw):
    getattr(bpy.ops.mesh, f'primitive_{kind}_add')(location=loc, **kw)
    o = bpy.context.active_object; o.name = name; o.location = loc
    o.scale = scale; o.rotation_euler = rot
    if material: o.data.materials.append(material)
    if parent: o.parent = parent
    if group: reg(group, o)
    return smooth(o)
def empty(name, loc, parent=None, group=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o)
    o.location = loc
    if parent: o.parent = parent
    if group: reg(group, o)
    return o

# ---------------- world / lights / camera ----------------
world = bpy.data.worlds.new('W'); scene.world = world; world.use_nodes = True
bg = world.node_tree.nodes['Background']
bg.inputs['Color'].default_value = (*srgb((0.015,0.03,0.09)), 1)
bg.inputs['Strength'].default_value = 0.55
def light(name, typ, loc, energy, col=(1,1,1), rot=(0,0,0), group=None):
    d = bpy.data.lights.new(name, typ); d.energy = energy; d.color = col
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o)
    o.location = loc; o.rotation_euler = rot
    if group: reg(group, o)
    return o
sun = light('Sun','SUN',(-4,-3,5),3.2,(1.0,0.93,0.82),(math.radians(52),0,math.radians(-38)))
fill = light('Fill','POINT',(3.5,-5,1.5),60,(0.55,0.7,1.0))
core_light = light('CoreLight','POINT',(0,-1.5,0),0,(1.0,0.45,0.12))
cam_d = bpy.data.cameras.new('Cam'); cam = bpy.data.objects.new('Cam', cam_d)
bpy.context.collection.objects.link(cam); scene.camera = cam
focus = empty('Focus',(0,0,0))
con = cam.constraints.new('TRACK_TO'); con.target = focus
con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
cam_d.dof.use_dof = True; cam_d.dof.focus_object = focus

# stars (always)
STAR_M = mat('Star',(1,1,1),1,emit=((1,1,1),2.4))
for i in range(260):
    th = rnd.uniform(0, math.tau); ph = math.acos(rnd.uniform(-1,1)); r = rnd.uniform(16,26)
    p = (r*math.sin(ph)*math.cos(th), abs(r*math.sin(ph)*math.sin(th))+6, r*math.cos(ph))
    s = rnd.uniform(0.02,0.06)
    obj('uv_sphere',f'Star{i}',p,(s,s,s),STAR_M,segments=6,ring_count=4,group='stars')

# ---------------- SPACE: Earth hero ----------------
EARTH_M = noise_mat('Earth',[(0.0,(0.02,0.10,0.38)),(0.42,(0.03,0.22,0.62)),(0.50,(0.10,0.42,0.72)),
    (0.535,(0.76,0.66,0.42)),(0.58,(0.16,0.48,0.22)),(0.72,(0.08,0.34,0.16)),(0.88,(0.45,0.36,0.24)),(1.0,(0.92,0.95,0.98))],
    scale=3.4, detail=7.0, rough=0.42, bump=0.35)
earth = obj('uv_sphere','Earth',(0,0,0.15),(2.25,2.25,2.25),EARTH_M,segments=64,ring_count=48,group='space')
clouds = obj('uv_sphere','Clouds',(0,0,0.15),(2.27,2.27,2.27),
    alpha_noise_mat('CloudM',(0.97,0.98,1.0),scale=3.2,lo=0.55,hi=0.75),segments=48,ring_count=32,group='space')
atmo = obj('uv_sphere','Atmo',(0,0,0.15),(2.29,2.29,2.29),
    fresnel_mat('AtmoM',(0.25,0.55,1.0),0.7),segments=48,ring_count=32,group='space')
atmo.visible_shadow = False
MOON_M = noise_mat('Moon',[(0,(0.32,0.32,0.34)),(0.5,(0.55,0.55,0.57)),(1,(0.78,0.78,0.80))],scale=5,detail=8,rough=0.9,bump=0.5)
moon = obj('uv_sphere','Moon',(4.4,7.5,3.1),(0.42,0.42,0.42),MOON_M,segments=32,ring_count=24,group='space')
# hole ring at north pole + dotted tunnel line down the front
GLOW_C = mat('GlowCyan',(0.2,0.9,1.0),0.3,emit=((0.15,0.85,1.0),3.2))
ring = obj('torus','HoleRing',(0,0,2.38),(1,1,1),GLOW_C,major_radius=0.27,minor_radius=0.032,
           major_segments=40,minor_segments=12,group='space')
hole = obj('circle','Hole',(0,0,2.39),(0.27,0.27,1),mat('HoleDark',(0.01,0.01,0.03),1),rot=(math.radians(72),0,0),vertices=32,fill_type='NGON',group='space')
DOTS=[]
for i in range(15):
    z = 2.1 - i*0.30
    y = -math.sqrt(max(0.05, 2.25**2 - (z-0.15)**2)) - 0.03
    d = obj('uv_sphere',f'Dot{i}',(0,y,z),(0.045,0.045,0.045),GLOW_C,segments=10,ring_count=8,group='space')
    DOTS.append(d)

# ---------------- CUTAWAY layers ----------------
def disc(name, r, y, material, group='cut'):
    return obj('cylinder',name,(0,y,0),(r,r,0.16),material,rot=(math.radians(90),0,0),
               vertices=64,group=group)
CRUST_M = noise_mat('Crust',[(0,(0.30,0.20,0.12)),(0.5,(0.48,0.34,0.20)),(1,(0.62,0.46,0.28))],scale=4,detail=6,rough=0.85,bump=0.3)
MANTLE_M = noise_mat('Mantle',[(0,(0.28,0.05,0.01)),(0.45,(0.62,0.16,0.03)),(0.75,(0.88,0.34,0.05)),(1,(0.98,0.58,0.14))],
                     scale=3.0,detail=6,rough=0.6,emit_strength=0.32,bump=0.3)
OUTER_M = noise_mat('OuterCore',[(0,(0.85,0.30,0.03)),(0.5,(1.0,0.55,0.08)),(1,(1.0,0.85,0.35))],
                    scale=2.4,detail=5,rough=0.35,emit_strength=0.65,bump=0.15)
INNER_M = noise_mat('InnerCore',[(0,(1.0,0.75,0.30)),(0.6,(1.0,0.92,0.60)),(1,(1.0,1.0,0.92))],
                    scale=2.0,detail=4,rough=0.25,emit_strength=1.05,bump=0.1)
disc('Crust',2.25,0.55,CRUST_M)
disc('Mantle',2.18,0.42,MANTLE_M)
disc('OuterCore',1.23,0.29,OUTER_M)
disc('InnerCore',0.50,0.16,INNER_M)
# ocean/land rim hint on crust edge + tunnel slot
obj('torus','CrustRim',(0,0.38,0),(1,1,1),mat('RimBlue',(0.08,0.35,0.75),0.4,emit=((0.05,0.25,0.7),0.5)),
    rot=(math.radians(90),0,0),major_radius=2.24,minor_radius=0.045,major_segments=64,minor_segments=10,group='cut')
obj('cube','Tunnel',(0,-0.02,0),(0.23,0.10,2.25),mat('TunnelDark',(0.015,0.015,0.04),1),group='cut')
for sx in (-1,1):
    obj('cube',f'TunnelEdge{sx}',(sx*0.255,-0.06,0),(0.02,0.03,2.25),GLOW_C,group='cut')
# layer label ticks (small glowing markers, no text)
for i,(r,col) in enumerate([(2.18,(0.4,0.8,1)),(1.65,(1,0.5,0.15)),(0.88,(1,0.75,0.25)),(0.50,(1,0.95,0.7))]):
    obj('uv_sphere',f'Tick{i}',(r*0.72,-0.10,r*0.72),(0.07,0.07,0.07),
        mat(f'TickM{i}',col,0.4,emit=(col,2.0)),segments=12,ring_count=8,group='cut')

# ---------------- MANTLE close-up ----------------
lava_bg = obj('uv_sphere','LavaBG',(0,6.5,0),(8,3.2,8),
    noise_mat('Lava',[(0,(0.05,0.01,0.0)),(0.4,(0.45,0.06,0.01)),(0.68,(0.9,0.28,0.03)),(0.88,(1.0,0.62,0.10)),(1,(1.0,0.9,0.45))],
              scale=1.6,detail=7,rough=0.7,emit_strength=0.8,bump=0.5),segments=40,ring_count=28,group='mantle')
ROCK_M = noise_mat('Rock',[(0,(0.10,0.05,0.04)),(0.6,(0.30,0.14,0.08)),(1,(0.55,0.25,0.12))],scale=3,detail=6,rough=0.9,bump=0.6)
ROCKS=[]
for i in range(16):
    x = rnd.choice([-1,1])*rnd.uniform(1.1,2.6); z = rnd.uniform(-3.2,3.2); s=rnd.uniform(0.22,0.62)
    r = obj('ico_sphere',f'Rock{i}',(x,rnd.uniform(-0.6,1.2),z),(s,s*rnd.uniform(0.7,1.1),s),
            ROCK_M,rot=(rnd.uniform(0,3),rnd.uniform(0,3),rnd.uniform(0,3)),subdivisions=2,group='mantle')
    ROCKS.append((r,z,rnd.uniform(0.25,0.6)))
EMBER_M = mat('Ember',(1,0.6,0.15),0.5,emit=((1,0.5,0.1),3.0))
EMBERS=[]
for i in range(70):
    e = obj('uv_sphere',f'Ember{i}',(rnd.uniform(-2.4,2.4),rnd.uniform(-1.2,0.6),rnd.uniform(-3.4,3.4)),
            (0.03,0.03,0.03),EMBER_M,segments=6,ring_count=4,group='mantle')
    EMBERS.append((e,e.location.x,e.location.z,rnd.uniform(0.5,1.4)))

# ---------------- CORE close-up ----------------
core = obj('uv_sphere','Core',(0,1.9,-0.2),(1.85,1.85,1.85),
    noise_mat('CoreM',[(0,(0.55,0.13,0.01)),(0.45,(0.85,0.32,0.03)),(0.8,(0.98,0.60,0.10)),(1,(1.0,0.85,0.40))],
              scale=1.8,detail=6,rough=0.3,emit_strength=0.55,bump=0.35),segments=48,ring_count=36,group='core')
core_atmo = obj('uv_sphere','CoreAtmo',(0,1.9,-0.2),(1.98,1.98,1.98),
    fresnel_mat('CoreAtmoM',(1.0,0.55,0.12),1.8),segments=40,ring_count=28,group='core')
core_atmo.visible_shadow = False
PART_M = mat('Particle',(1,0.85,0.5),0.5,emit=((1,0.8,0.4),2.2))
PARTS=[]
for i in range(60):
    p = obj('uv_sphere',f'Part{i}',(rnd.uniform(-2.6,2.6),rnd.uniform(-1.6,-0.4),rnd.uniform(-3.2,3.2)),
            (0.035,0.035,0.035),PART_M,segments=6,ring_count=4,group='core')
    PARTS.append((p,p.location.copy(),rnd.uniform(0,6.28)))
# speed lines (thin glowing streaks beside capsule path)
LINE_M = mat('SpeedLine',(0.6,0.9,1.0),0.4,emit=((0.4,0.85,1.0),2.6),alpha=0.75)
LINES=[]
for i in range(14):
    x = rnd.choice([-1,1])*rnd.uniform(0.45,1.15)
    ln = obj('cube',f'Line{i}',(x,-1.0,rnd.uniform(-3,3)),(0.010,0.010,rnd.uniform(0.30,0.65)),
             LINE_M,group='core')
    LINES.append((ln,ln.location.z,rnd.uniform(2.2,3.6)))

# ---------------- OCEAN exit ----------------
OCEAN_M = noise_mat('Ocean',[(0,(0.02,0.18,0.48)),(0.5,(0.04,0.36,0.72)),(1,(0.25,0.65,0.92))],
                    scale=2.6,detail=6,rough=0.16,bump=0.45)
ocean = obj('circle','Ocean',(0,1.8,-1.75),(4.4,4.4,1),OCEAN_M,rot=(math.radians(-90),0,0),vertices=48,fill_type='NGON',group='ocean')
sun_ball = obj('uv_sphere','SunBall',(-3.4,7,2.8),(0.85,0.85,0.85),
    mat('SunM',(1,0.85,0.5),1,emit=((1,0.8,0.45),4.0)),segments=24,ring_count=16,group='ocean')
RING_M = mat('SplashRing',(0.85,0.95,1.0),0.3,emit=((0.6,0.85,1.0),0.7),alpha=0.85)
RINGS=[]
for i in range(3):
    r = obj('torus',f'Ring{i}',(0,0.2,-1.50),(1,1,1),RING_M,
            major_radius=0.5,minor_radius=0.035,major_segments=48,minor_segments=8,group='ocean')
    RINGS.append(r)
DROP_M = mat('Drop',(0.65,0.85,1.0),0.08,coat=1.0,alpha=0.8)
DROPS=[]
for i in range(36):
    d = obj('uv_sphere',f'Drop{i}',(0,0.2,-1.5),(0.045,0.045,0.07),DROP_M,segments=10,ring_count=8,group='ocean')
    DROPS.append((d,rnd.uniform(0,math.tau),rnd.uniform(0.25,0.95),rnd.uniform(0.7,1.5)))

# ---------------- CAPSULE (object hero) ----------------
cap = empty('Capsule',(0,0,3.2))
cap.scale=(0.62,0.62,0.62)  # 0.42 wide x 0.84 tall, same in every shot
BODY_M = mat('CapsuleBody',(0.92,0.94,0.96),0.22,metal=0.35,coat=0.7)
ORANGE_M = mat('CapsuleOrange',(0.98,0.42,0.08),0.3,coat=0.6)
DARK_M = mat('CapsuleDark',(0.10,0.12,0.18),0.35,metal=0.6)
WIN_M = mat('Window',(0.25,0.85,1.0),0.08,coat=1.0,emit=((0.2,0.8,1.0),0.85))
obj('uv_sphere','CapBody',(0,0,0.05),(0.34,0.34,0.46),BODY_M,parent=cap,segments=36,ring_count=26)
obj('cone','CapTop',(0,0,0.55),(0.20,0.20,0.22),ORANGE_M,parent=cap,vertices=32)
obj('uv_sphere','CapTip',(0,0,0.80),(0.07,0.07,0.07),GLOW_C,parent=cap,segments=14,ring_count=10)
obj('torus','CapStripe',(0,0,-0.16),(1,1,1),ORANGE_M,parent=cap,major_radius=0.335,minor_radius=0.045,
    major_segments=36,minor_segments=10)
obj('cylinder','CapShield',(0,0,-0.44),(0.36,0.36,0.07),DARK_M,parent=cap,vertices=36)
heat = obj('cylinder','CapHeat',(0,0,-0.52),(0.30,0.30,0.03),
    mat('HeatGlow',(1,0.5,0.1),0.4,emit=((1,0.45,0.08),3.4)),parent=cap,vertices=32)
obj('uv_sphere','CapWindow',(0,-0.30,0.16),(0.15,0.09,0.15),WIN_M,parent=cap,segments=24,ring_count=16)
obj('torus','CapWinRing',(0,-0.335,0.16),(1,1,1),DARK_M,parent=cap,rot=(math.radians(90),0,0),
    major_radius=0.155,minor_radius=0.028,major_segments=28,minor_segments=8)
for i in range(4):
    a = i*math.tau/4 + math.pi/4
    obj('cube',f'CapFin{i}',(math.cos(a)*0.33,math.sin(a)*0.33,-0.36),(0.025,0.11,0.17),ORANGE_M,
        parent=cap,rot=(0,0,a))
cap_light = light('CapLight','POINT',(0,-1.2,0),25,(0.7,0.85,1.0))
cap_light.parent = cap

# ---------------- animation ----------------
def sm(u): u=max(0.0,min(1.0,u)); return u*u*(3-2*u)
def lerp(a,b,u): return a+(b-a)*u
def pw(t,pts):
    if t<=pts[0][0]: return pts[0][1]
    for (t0,v0),(t1,v1) in zip(pts,pts[1:]):
        if t<=t1: return lerp(v0,v1,sm((t-t0)/(t1-t0)))
    return pts[-1][1]
# shots: (start, group, cam_pos, look, lens)
SHOTS=[
 (0.0,'space',(0,-9.3,1.6),(0,0,0.55),40),
 (4.5,'cut',(0,-9.3,0.55),(0,0,0.1),40),
 (12.0,'mantle',(0,-7.4,0.5),(0,0,0.1),42),
 (17.5,'core',(0,-8.4,0.6),(0,0,0.1),42),
 (23.0,'ocean',(0,-8.2,0.9),(0,0.2,-0.5),40),
 (27.5,'space',(0,-9.3,1.6),(0,0,0.55),40),
]
def capsule_pos(t):
    if t<4.5:   # drop into hole
        return Vector((0,-0.15,pw(t,[(0,3.20),(1.2,2.95),(2.6,2.68),(4.5,2.35)])))
    if t<12:    # cutaway descent
        return Vector((0,-0.55,pw(t,[(4.5,2.25),(7,1.45),(9.5,0.70),(12,0.05)])))
    if t<17.5:  # mantle
        return Vector((math.sin(t*0.9)*0.12,-0.9,pw(t,[(12,1.7),(15,0.2),(17.5,-1.5)])))
    if t<23:    # core crossing
        return Vector((math.sin(t*0.7)*0.10,-1.55,pw(t,[(17.5,1.9),(20,0.0),(23,-2.1)])))
    if t<27.5:  # ocean pop + fall back
        return Vector((0,0.2,pw(t,[(23,-2.3),(24.3,-0.55),(25.2,0.05),(26.2,-0.5),(27.5,-2.2)])))
    return Vector((0,-0.15,pw(t,[(27.5,3.20),(29,2.88),(30,2.52)])))  # loop
def set_state(t):
    if A.hud_only: return
    shot = SHOTS[0]
    for s in SHOTS:
        if t>=s[0]: shot=s
    _,group,cp,lk,lens = shot
    for g,objs in GROUPS.items():
        vis = (g==group) or (g=='stars' and group in ('space','core'))
        for o in objs: o.hide_render = not vis
    age = t-shot[0]
    cam.location = Vector(cp)+Vector((math.sin(age*0.6)*0.10,-age*0.16,math.sin(age*0.5)*0.05))
    focus.location = Vector(lk); cam_d.lens = lens+age*1.4
    cam_d.dof.aperture_fstop = 4.0
    # capsule
    cap.location = capsule_pos(t)
    cap.rotation_euler = (math.sin(t*1.7)*0.05, math.sin(t*1.3)*0.06, math.sin(t*0.9)*0.04)
    heat_on = 1.0 if 12<=t<23 else (0.35 if 4.5<=t<12 else 0.0)
    heat.scale = (0.30*heat_on+0.001,)*2+(0.03,)
    heat.hide_render = heat_on<=0.01
    core_light.data.energy = 260 if group in ('mantle','core','cut') else 0
    core_light.location = (0,-2.2,0.3)
    # earth/cloud rotation + tunnel dots pulse
    earth.rotation_euler = (0,0,t*0.045); clouds.rotation_euler=(0,0,t*0.062)
    ring.scale = (1+0.06*math.sin(t*4),)*2+(1,)
    for i,d in enumerate(DOTS):
        s = 0.034*(1+0.4*math.sin(t*5-i*0.7)); d.scale=(s,s,s)
    # mantle rocks drift up past capsule, embers rise
    for r,z0,sp in ROCKS:
        r.location.z = ((z0 + t*sp + 3.4) % 6.8) - 3.4
        r.rotation_euler = (t*0.12*sp, t*0.09*sp, 0)
    for e,x0,z0,sp in EMBERS:
        e.location.z = ((z0 + t*sp + 3.4) % 6.8) - 3.4
        e.location.x = x0 + math.sin(t*1.4+z0)*0.08
    # core particles float, speed lines streak upward (capsule falls down)
    for p,p0,ph in PARTS:
        p.location = p0 + Vector((math.sin(t*0.8+ph)*0.14,0,math.cos(t*0.6+ph)*0.14))
    for ln,z0,sp in LINES:
        ln.location.z = ((z0 + t*sp + 3.2) % 6.4) - 3.2
    core.rotation_euler = (0,0,t*0.03)
    # ocean splash at pop-out ~24.3
    for i,r in enumerate(RINGS):
        u = max(0.0,min(1.0,(t-24.25-i*0.28)/1.6))
        sc = 0.4+u*2.6; r.scale=(sc,sc,1); r.hide_render = u<=0 or u>=1
    for d,ang,rad,up in DROPS:
        u = (t-24.25)/1.15
        if 0<=u<=1:
            d.hide_render=False
            d.location=(math.cos(ang)*rad*u, 0.2+math.sin(ang)*rad*u*0.55,
                        -1.45 + up*1.5*u - 1.7*u*u)
        else:
            d.hide_render=True

# ---------------- render setup ----------------
scene.render.engine = A.engine
scene.render.resolution_x, scene.render.resolution_y = A.res
scene.render.resolution_percentage = 100
scene.render.fps = FPS
scene.view_settings.view_transform = 'AgX'
scene.view_settings.look = 'AgX - Medium High Contrast'
if A.engine=='CYCLES':
    cy=scene.cycles; cy.samples=A.samples; cy.use_denoising=True
    cy.denoiser='OPENIMAGEDENOISE'
    cy.max_bounces=6; cy.transmission_bounces=4; cy.transparent_max_bounces=8
    cy.use_adaptive_sampling=True; cy.adaptive_threshold=0.03; cy.device='CPU'
else:
    ee=scene.eevee; ee.taa_render_samples=64; ee.use_shadow=True; ee.use_raytracing=True
scene.render.use_motion_blur=True; scene.render.motion_blur_shutter=0.35
def on_frame(scn,*a): set_state(scn.frame_current/FPS)
bpy.app.handlers.frame_change_pre.append(on_frame)
set_state(A.frames[0]/FPS)
scene.frame_start, scene.frame_end = A.frames
os.makedirs(A.out_dir, exist_ok=True)
if A.hud_only:
    for o in bpy.data.objects: o.hide_render=True
    scene.render.film_transparent=True
    if A.engine=='CYCLES': scene.cycles.samples=1; scene.cycles.use_denoising=False
    scene.render.filepath=os.path.join(A.out_dir,'h_')
    scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'
    bpy.ops.render.render(animation=True); print('DONE HUD',A.frames); sys.exit()
scene.render.filepath=os.path.join(A.out_dir,'f_')
scene.render.image_settings.file_format='PNG'
bpy.ops.render.render(animation=True)
print('DONE',A.frames,A.engine)
