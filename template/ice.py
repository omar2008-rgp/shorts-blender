"""Short 1: ice cube melting, USB stick frozen inside. Builds the whole scene and animation from code.
Run (any chunk of frames):  blender -b -P template/ice.py -- --frames 0 1349 --out-dir out/frames --res 1080 1920 --samples 96
Timeline (30 fps, 45 s): stage cuts at 5, 15, 27, 38 s. LED blink schedule comes from audio/icecube_short1_timing.json
(identical to the sound design: on at 25.0 s, every 1.0 s, 0.12 s long).
"""
import bpy, sys, os, math, json, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 1349]); ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920]); ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--device', default='CPU'); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--timing', default=os.path.join(HERE, '..', 'audio', 'icecube_short1_timing.json'))
ap.add_argument('--save-blend', default=''); ap.add_argument('--no-hud', action='store_true'); ap.add_argument('--hud-only', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res; S.A.device = A.device
FPS = 30; CUTS = [5.0, 15.0, 27.0, 38.0]; STAGES = ['1S', '1M', '10M', '1H']
T = json.load(open(A.timing)) if os.path.exists(A.timing) else {'blink_times': [25.0 + k for k in range(20)], 'blink_on': 0.12}
BLINKS, BON = T['blink_times'], T['blink_on']
sm = lambda x: x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * max(0, min(1, x))
def pw(t, pts):                                  # piecewise-linear
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1: return lerp(v0, v1, (t - t0) / (t1 - t0))
    return pts[-1][1]
BURN = [(0.6, 1.8), (5.2, 14.0), (15.2, 26.0), (27.2, 37.0)]      # torch on-windows (same as the audio)
def melt(t): return pw(t, [(0, 0), (5.2, 0), (14.0, 0.10), (15.2, 0.10), (26.0, 0.5), (27.2, 0.5), (37.0, 1.0), (38, 1.0)])   # ice only melts while heated

S.clear(); scene = bpy.context.scene
S.build_backdrop(); S.build_props(extras=False)
for o_ in bpy.data.objects:
    if o_.name in ('Table', 'Backdrop', 'Cove'): o_.location.z -= 1.4
for n_ in bpy.data.materials['BackdropMat'].node_tree.nodes:
    if n_.bl_idname == 'ShaderNodeValToRGB': n_.color_ramp.elements[0].color = (0.22, 0.23, 0.25, 1); n_.color_ramp.elements[1].color = (0.03, 0.033, 0.04, 1)
wm_ = bpy.data.materials['Wood'].node_tree.nodes
for n_ in wm_:
    if n_.bl_idname == 'ShaderNodeValToRGB': n_.color_ramp.elements[0].color = (0.025, 0.01, 0.005, 1); n_.color_ramp.elements[1].color = (0.15, 0.07, 0.03, 1)
tgt0 = None
tgt = bpy.data.objects.new('LightTarget', None); bpy.context.collection.objects.link(tgt); tgt.location = (0, 0, 0.4)
S.build_lights(tgt)
for l_ in bpy.data.lights:
    if l_.name == 'Key': l_.energy *= 1.3; l_.size = 3.0
    if l_.name == 'Fill': l_.energy *= 0.5

# ---- materials
def glass(name, ior=1.31, tint=(0.9, 0.97, 1.0)):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    b = n.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (*tint, 1)
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = ior; b.inputs['Roughness'].default_value = 0.03
    tr = n.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.8, 0.88, 0.92, 1)
    lp = n.new('ShaderNodeLightPath'); mx = n.new('ShaderNodeMixShader'); o = n.new('ShaderNodeOutputMaterial')
    l.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    return m
def ice_mat():
    m = bpy.data.materials.new('Ice'); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    tc_ = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (1, 1, 1)
    l.new(tc_.outputs['Object'], mp.inputs[0])
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 5.0; nz.inputs['Detail'].default_value = 8; nz.inputs['Roughness'].default_value = 0.65
    l.new(mp.outputs[0], nz.inputs['Vector'])
    nz2 = n.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 40.0; nz2.inputs['Detail'].default_value = 4
    l.new(mp.outputs[0], nz2.inputs['Vector'])
    lw = n.new('ShaderNodeLayerWeight'); lw.inputs['Blend'].default_value = 0.35
    rr = n.new('ShaderNodeMapRange'); rr.inputs['From Min'].default_value = 0.35; rr.inputs['From Max'].default_value = 0.75; rr.inputs['To Min'].default_value = 0.04; rr.inputs['To Max'].default_value = 0.42
    l.new(nz.outputs['Fac'], rr.inputs[0])
    ad = n.new('ShaderNodeMath'); ad.operation = 'ADD'; l.new(rr.outputs[0], ad.inputs[0]); l.new(lw.outputs['Facing'], ad.inputs[1]); ad.inputs[1].default_value = 0
    sc = n.new('ShaderNodeMath'); sc.operation = 'MULTIPLY'; sc.inputs[1].default_value = 0.35; l.new(lw.outputs['Facing'], sc.inputs[0])
    ad2 = n.new('ShaderNodeMath'); ad2.operation = 'ADD'; l.new(rr.outputs[0], ad2.inputs[0]); l.new(sc.outputs[0], ad2.inputs[1])
    bm = n.new('ShaderNodeBump'); bm.inputs['Strength'].default_value = 0.25; bm.inputs['Distance'].default_value = 0.02; l.new(nz2.outputs['Fac'], bm.inputs['Height'])
    b = n.new('ShaderNodeBsdfPrincipled'); b.inputs['Base Color'].default_value = (0.9, 0.96, 1.0, 1)
    b.inputs['Transmission Weight'].default_value = 1.0; b.inputs['IOR'].default_value = 1.31
    l.new(ad2.outputs[0], b.inputs['Roughness']); l.new(bm.outputs[0], b.inputs['Normal'])
    b.inputs['Coat Weight'].default_value = 0.6; b.inputs['Coat Roughness'].default_value = 0.02       # wet film
    tr = n.new('ShaderNodeBsdfTransparent'); tr.inputs['Color'].default_value = (0.8, 0.88, 0.92, 1)
    lp = n.new('ShaderNodeLightPath'); mx = n.new('ShaderNodeMixShader'); o = n.new('ShaderNodeOutputMaterial')
    l.new(lp.outputs['Is Shadow Ray'], mx.inputs[0]); l.new(b.outputs[0], mx.inputs[1]); l.new(tr.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0])
    # cloudy interior: uneven scatter, densest in the middle
    vs = n.new('ShaderNodeVolumeScatter'); vs.inputs['Color'].default_value = (0.86, 0.93, 1.0, 1); vs.inputs['Anisotropy'].default_value = 0.3
    nz3 = n.new('ShaderNodeTexNoise'); nz3.inputs['Scale'].default_value = 3.0; nz3.inputs['Detail'].default_value = 6; l.new(mp.outputs[0], nz3.inputs['Vector'])
    r3 = n.new('ShaderNodeMapRange'); r3.inputs['From Min'].default_value = 0.4; r3.inputs['From Max'].default_value = 0.7; r3.inputs['To Min'].default_value = 0.0; r3.inputs['To Max'].default_value = 2.0
    l.new(nz3.outputs['Fac'], r3.inputs[0]); l.new(r3.outputs[0], vs.inputs['Density']); l.new(vs.outputs[0], o.inputs['Volume'])
    return m
ICE = ice_mat(); WATER = glass('Water', 1.33, (0.95, 0.99, 1.0))
cm = bpy.data.materials.new('Frost'); cm.use_nodes = True; n = cm.node_tree.nodes; l = cm.node_tree.links
for x in list(n): n.remove(x)
fb = n.new('ShaderNodeBsdfPrincipled'); fb.inputs['Base Color'].default_value = (0.92, 0.96, 1.0, 1); fb.inputs['Roughness'].default_value = 0.55
fb.inputs['Transmission Weight'].default_value = 0.35; fb.inputs['Emission Color'].default_value = (0.75, 0.88, 1.0, 1); fb.inputs['Emission Strength'].default_value = 0.0
ft = n.new('ShaderNodeBsdfTransparent'); FMIX = n.new('ShaderNodeMixShader'); fo = n.new('ShaderNodeOutputMaterial')
l.new(ft.outputs[0], FMIX.inputs[1]); l.new(fb.outputs[0], FMIX.inputs[2]); l.new(FMIX.outputs[0], fo.inputs[0])

# ---- objects
def cube(name, mat, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    S.smooth(o); b = o.modifiers.new('B', 'BEVEL'); b.width = bevel; b.segments = 6; b.limit_method = 'ANGLE'; return o
ice = cube('IceCube', ICE, 0.08); core = cube('FrostCore', cm, 0.1)
def sph(name, mat, r=1.0, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=12, radius=r); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat); S.smooth(o); return o
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=1, depth=1); pud = bpy.context.active_object; pud.name = 'Puddle'; pud.data.materials.append(WATER); S.smooth(pud)
PED = S.mat('Pedestal', (0.035, 0.035, 0.04), 0.22, metal=0.6, coat=0.8, coat_rough=0.04)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=0.46, depth=1.4, location=(0, 0, -0.7)); ped = bpy.context.active_object; ped.name = 'Pedestal'; ped.data.materials.append(PED); S.smooth(ped)
pb = ped.modifiers.new('B', 'BEVEL'); pb.width = 0.03; pb.segments = 5
LBL = S.mat('LabelWhite', (1, 1, 1), 0.3); LBL.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 1, 1, 1); LBL.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.6
fnt = bpy.data.fonts.load(os.path.join(HERE, 'fonts', 'NotoSans-Bold.ttf')); LBLS = {}
for s_ in ['1S', '1M', '10M', '1H']:
    cu = bpy.data.curves.new('Lbl' + s_, 'FONT'); cu.body = s_.lower(); cu.font = fnt; cu.size = 0.5; cu.extrude = 0.01; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    ob = bpy.data.objects.new('Lbl' + s_, cu); bpy.context.collection.objects.link(ob); ob.data.materials.append(LBL)
    ob.location = (0, -0.49, -0.5); ob.rotation_euler = (math.pi / 2, 0, 0); ob.scale = ((0.78 if len(s_) < 3 else 0.66), 1.2, 1.0); LBLS[s_] = ob
# USB stick: metal body, black plastic cap, silver plug, LED
steel = S.mat('Gunmetal', (0.18, 0.19, 0.21), 0.28, metal=1.0, coat=0.15); cap = S.mat('CapPlastic', (0.02, 0.02, 0.025), 0.3, coat=0.6)
plug = S.mat('Plug', (0.85, 0.86, 0.9), 0.2, metal=1.0)
stick = bpy.data.objects.new('USB', None); bpy.context.collection.objects.link(stick)
def part(name, mat, size, loc, bev=0.012):
    c = cube(name, mat, bev); c.scale = size; c.location = loc; c.parent = stick; return c
part('Body', steel, (0.19, 0.10, 0.045), (0.0, 0, 0)); part('Cap', cap, (0.09, 0.108, 0.052), (0.23, 0, 0), 0.016)
part('Plug', plug, (0.06, 0.085, 0.016), (0.355, 0, 0), 0.004)
LEDM = bpy.data.materials.new('LED'); LEDM.use_nodes = True; lb = LEDM.node_tree.nodes['Principled BSDF']
lb.inputs['Base Color'].default_value = (0.02, 0.08, 0.1, 1); lb.inputs['Emission Color'].default_value = (0.1, 1.0, 0.85, 1); lb.inputs['Emission Strength'].default_value = 0.0
led = sph('LEDdot', LEDM, 0.024, 16); led.parent = stick; led.location = (-0.115, 0, 0.0452); led.scale = (1, 1, 0.5)
ld = bpy.data.lights.new('LEDlight', 'POINT'); ld.energy = 0; ld.color = (0.1, 1.0, 0.85); ld.shadow_soft_size = 0.02
ll = bpy.data.objects.new('LEDlight', ld); bpy.context.collection.objects.link(ll); ll.parent = stick; ll.location = (-0.115, 0, 0.07)
import random; R = random.Random(5)
bubm = S.mat('Bubble', (0.95, 0.98, 1.0), 0.05, spec=0.9); FRAC = bpy.data.materials.new('Fracture'); FRAC.use_nodes = True
_n = FRAC.node_tree.nodes; _l = FRAC.node_tree.links
for x in list(_n): _n.remove(x)
_d = _n.new('ShaderNodeBsdfDiffuse'); _d.inputs['Color'].default_value = (0.95, 0.98, 1.0, 1); _t = _n.new('ShaderNodeBsdfTransparent'); _m = _n.new('ShaderNodeMixShader'); _m.inputs[0].default_value = 0.14; _o = _n.new('ShaderNodeOutputMaterial')
_l.new(_t.outputs[0], _m.inputs[1]); _l.new(_d.outputs[0], _m.inputs[2]); _l.new(_m.outputs[0], _o.inputs[0])
INNER = []
for i in range(220):
    r_ = R.choice([0.008, 0.010, 0.012, 0.016, 0.024]); s_ = sph('Bub%d' % i, bubm, 1.0, 10); s_.parent = ice
    s_.location = (R.gauss(0, 0.35), R.gauss(0, 0.35), R.gauss(0, 0.4)); s_.location = tuple(max(-0.88, min(0.88, v)) for v in s_.location)
    s_.scale = (r_ / 0.45 * 0.9, r_ / 0.45 * 0.9, r_ / 0.45 * 0.9); INNER.append(s_)
for i in range(7):
    bpy.ops.mesh.primitive_plane_add(size=1); f_ = bpy.context.active_object; f_.name = 'Frac%d' % i; f_.data.materials.append(FRAC); f_.parent = ice
    f_.location = (R.uniform(-.35, .35), R.uniform(-.35, .35), R.uniform(-.4, .4)); f_.rotation_euler = (R.uniform(0, 3), R.uniform(0, 3), R.uniform(0, 3))
    f_.scale = (R.uniform(.3, .7), R.uniform(.2, .5), 1); f_.visible_shadow = False; INNER.append(f_)
drops = []
for i in range(30):
    d = sph('Drop%d' % i, WATER, 1.0, 12); d.hide_render = True
    drops.append(dict(o=d, tb=5.4 + i * 0.31, x=R.uniform(-0.38, 0.38), z=R.uniform(0.15, 0.8), r=R.uniform(0.018, 0.04), v=R.uniform(0.02, 0.05)))

# ---- torch (hand-held, enters from the right, flame points at the ice)
tm = S.mat('TorchMetal', (0.75, 0.55, 0.12), 0.3, metal=0.9, coat=0.3); tb = S.mat('TorchBlack', (0.03, 0.03, 0.035), 0.4, coat=0.4)
torch = bpy.data.objects.new('Torch', None); bpy.context.collection.objects.link(torch)
def tcyl(name, mat, r, d, x):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=d, location=(x, 0, 0), rotation=(0, math.pi / 2, 0)); o = bpy.context.active_object
    o.name = name; o.data.materials.append(mat); S.smooth(o); o.parent = torch; return o
hose = S.mat('Hose', (0.72, 0.6, 0.22), 0.55, metal=0.1); disc = bpy.data.materials.new('NozzleDisc'); disc.use_nodes = True
_e = disc.node_tree.nodes.new('ShaderNodeEmission'); _e.inputs['Strength'].default_value = 25.0; disc.node_tree.links.new(_e.outputs[0], disc.node_tree.nodes['Material Output'].inputs[0])
for i_ in range(9): tcyl('Rib%d' % i_, hose, 0.026 if i_ % 2 == 0 else 0.021, 0.055, 0.05 + 0.06 * i_)
tcyl('NozzleDisc', disc, 0.03, 0.012, -0.005)
glove = S.mat('Glove', (0.015, 0.015, 0.018), 0.45); sleeveM = S.mat('SleeveBlue', (0.02, 0.06, 0.4), 0.5); skinM = S.mat('ArmYellow', (0.95, 0.72, 0.05), 0.42, coat=0.25)
def tbox(name, mat, size, loc):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.active_object; o.name = name; o.scale = size; o.data.materials.append(mat); S.smooth(o)
    b_ = o.modifiers.new('B', 'BEVEL'); b_.width = 0.25; b_.segments = 5; o.parent = torch; return o
tbox('Glove', glove, (0.1, 0.12, 0.12), (0.62, 0, 0.1)); tbox('Forearm', skinM, (0.9, 0.42, 0.42), (1.45, 0.0, 0.18)); tbox('Wrist', sleeveM, (0.35, 0.46, 0.46), (2.1, 0.12, -0.05))
def flame_mat(name, col, strength, alpha):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = strength
    tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha; o = n.new('ShaderNodeOutputMaterial')
    l.new(tr.outputs[0], mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0]); return m
def flame(name, mat, sx, sy):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(-0.12, 0, 0)); o = bpy.context.active_object; o.name = name
    o.data.materials.append(mat); S.smooth(o); o.parent = torch; o.scale = (sx, sy, sy); o.visible_shadow = False; return o
def cone(name, mat, rr):
    bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.0, radius2=0.08, depth=1.0, rotation=(0, -math.pi / 2, 0)); o = bpy.context.active_object
    bpy.ops.object.transform_apply(rotation=True)
    for v in o.data.vertices: v.co.x -= 0.5
    o.name = name; o.data.materials.append(mat); S.smooth(o); o.parent = torch; o.location = (-0.02, 0, 0); o.visible_shadow = False; return o
fl_out = cone('FlameOuter', flame_mat('FOut', (0.3, 0.45, 1.0), 14.0, 0.55), 1); fl_in = cone('FlameInner', flame_mat('FIn', (0.85, 0.92, 1.0), 40.0, 0.9), 1)
fld = bpy.data.lights.new('FlameLight', 'SPOT'); fld.color = (1.0, 0.62, 0.3); fld.shadow_soft_size = 0.05; fld.spot_size = math.radians(55); fld.spot_blend = 0.9
fli = bpy.data.objects.new('FlameLight', fld); bpy.context.collection.objects.link(fli); fli.parent = torch; fli.location = (-0.2, 0, 0.0); fli.rotation_euler = (0, math.pi / 2, 0)
# blocky hand + forearm (Roblox style), parented to the torch so it travels with it
skin = S.mat('BlockSkin', (0.95, 0.72, 0.05), 0.42, coat=0.25); shirt = S.mat('BlockShirt', (0.05, 0.25, 0.8), 0.5); black = S.mat('FaceInk', (0.01, 0.01, 0.012), 0.5)
white_ = S.mat('EyeWhite', (0.95, 0.95, 0.95), 0.4)
legm = S.mat('BlockLegs', (0.18, 0.42, 0.2), 0.6)
def addbump(m, sc, st):
    n = m.node_tree.nodes; l = m.node_tree.links; b = n.get('Principled BSDF')
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = sc; nz.inputs['Detail'].default_value = 5; bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = st; bp.inputs['Distance'].default_value = 0.01
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
addbump(skin, 220, 0.12); addbump(shirt, 400, 0.3); addbump(legm, 400, 0.3); shirt.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value = 0.8; skin.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value = 0.1
CY = 0.75                                                                 # character stands behind the ice
def blk(name, mat, size, loc, bev=0.025, par=None):
    c = cube(name, mat, bev); c.scale = size; c.location = loc
    if par: c.parent = par
    return c
body = bpy.data.objects.new('CharRig', None); bpy.context.collection.objects.link(body); body.location = (0, CY, -1.4)
blk('Torso', shirt, (0.55, 0.28, 0.55), (0, 0, 0.62), 0.2, body); blk('Legs', legm, (0.5, 0.25, 0.34), (0, 0, -0.3), 0.15, body)
headrig = bpy.data.objects.new('HeadRig', None); bpy.context.collection.objects.link(headrig); headrig.parent = body; headrig.location = (0, 0, 1.15)
head = blk('Head', skin, (0.36, 0.3, 0.33), (0, 0, 0.35), 0.4, headrig)
# face on the front (-y) side of the head, local coords (head scale 0.3): put face parts as children of the rig instead
FACE = {}
def fpart(name, mat, size, loc, sph_=False):
    if sph_: o = sph(name, mat, 1.0, 16)
    else:
        bpy.ops.mesh.primitive_cube_add(); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    o.scale = size; o.location = loc; o.parent = headrig; FACE[name] = o; return o
FZ = 0.35; FY = -0.305
fpart('EyeL', white_, (0.075, 0.012, 0.095), (-0.14, FY, FZ + 0.02), True); fpart('EyeR', white_, (0.075, 0.012, 0.095), (0.14, FY, FZ + 0.02), True)
fpart('PupL', black, (0.03, 0.008, 0.04), (-0.13, FY - 0.011, FZ + 0.015), True); fpart('PupR', black, (0.03, 0.008, 0.04), (0.15, FY - 0.011, FZ + 0.015), True)
fpart('BrowL', black, (0.1, 0.008, 0.02), (-0.14, FY, FZ + 0.15)); fpart('BrowR', black, (0.1, 0.008, 0.02), (0.14, FY, FZ + 0.15))
fpart('Mouth', black, (0.05, 0.008, 0.012), (0.0, FY, FZ - 0.14), True)
fpart('Tongue', S.mat('Tongue', (0.85, 0.1, 0.12), 0.4), (0.0001, 0.0001, 0.0001), (0.0, FY - 0.012, FZ - 0.19), True)
# arms: one box each, origin at the shoulder, extends along +X, aimed at a hand target by a Track-To constraint
def arm(name, shoulder, target_loc, parent_t=None):
    tg = bpy.data.objects.new(name + 'Hand', None); bpy.context.collection.objects.link(tg)
    if parent_t: tg.parent = parent_t
    tg.location = target_loc
    bpy.ops.mesh.primitive_cube_add(); a = bpy.context.active_object; a.name = name; S.smooth(a)
    for v in a.data.vertices: v.co.x += 1.0; v.co.x *= 0.5          # spans x 0..1
    a.data.materials.append(skin)
    bv = a.modifiers.new('B', 'BEVEL'); bv.width = 0.2; bv.segments = 5
    a.location = shoulder; c = a.constraints.new('TRACK_TO'); c.target = tg; c.track_axis = 'TRACK_X'; c.up_axis = 'UP_Z'
    a.scale = (1, 0.22, 0.22); return a, tg
armR, handR = arm('ArmR', (0.58, CY, 0.05), (0.75, CY - 0.45, -0.55), None)
armL, handL = arm('ArmL', (-0.58, CY, 0.05), (-0.8, CY - 0.4, -0.55))


def build_hand(emp, sign):
    emp.scale = (2.0 * sign, 2.0, 2.0)
    def hb(name, size, loc, rot=(0, 0, 0)):
        o = cube(name + ('R' if sign > 0 else 'L'), skin, 0.3); o.scale = size; o.location = loc; o.rotation_euler = rot; o.parent = emp; return o
    hb('Palm', (0.03, 0.07, 0.09), (0, 0, 0))
    for i_, z_ in enumerate((-0.06, -0.02, 0.02, 0.06)):
        hb('Fing%d' % i_, (0.024, 0.075, 0.017), (0.0, -0.15, z_)); hb('Tip%d' % i_, (0.02, 0.03, 0.017), (0.012, -0.23, z_), (0, 0, 0.5))
    hb('Thumb', (0.022, 0.05, 0.022), (0.0, 0.1, 0.05), (0, 0, -0.4))
build_hand(handR, 1); build_hand(handL, -1)
HV = dict(grip=0.0, face=0.45, zc=0.45)
CHAR_KEYS = [armR, armL, handR, handL] + list(FACE.values())
def face(t):
    # smirk, curious, scream, angry, sad/blank; (left brow, right brow, mouth w, mouth h, eye scale)
    if t < 5: br = (0.0, 0.35); mo = (0.07, 0.012); ey = 1.0
    elif t < 15: br = (-0.25, -0.25); mo = (0.04, 0.012); ey = 1.15
    elif t < 16.5: br = (-0.3, -0.3); mo = (0.04, 0.03); ey = 1.3
    elif t < 19: br = (-0.45, -0.45); mo = (0.11, 0.14); ey = 1.55
    elif t < 27: br = (-0.35, -0.35); mo = (0.05, 0.03); ey = 1.35
    elif t < 38: br = (0.55, -0.55); mo = (0.1, 0.022); ey = 0.8
    else: br = (-0.15, -0.15); mo = (0.03, 0.012); ey = 1.1
    FACE['BrowL'].rotation_euler = (0, 0, -abs(br[0]) if br[0] > 0 else abs(br[0])); FACE['BrowR'].rotation_euler = (0, 0, -br[1] if br[1] < 0 else -abs(br[1]))
    FACE['BrowL'].location.z = FZ + 0.15 + (0.04 if br[0] < 0 else 0); FACE['BrowR'].location.z = FZ + 0.15 + (0.04 if br[1] < 0 else 0)
    for s_ in 'LR':
        FACE['Eye' + s_].scale = (0.075 * ey, 0.012, 0.095 * ey); FACE['Pup' + s_].scale = (0.03, 0.008, 0.04)
    FACE['Mouth'].scale = (mo[0], 0.01, mo[1]); FACE['Tongue'].scale = (mo[0] * 0.6, 0.008, mo[1] * 0.55) if mo[1] > 0.1 else (0.0001, 0.0001, 0.0001)
SMKM = bpy.data.materials.new('Smoke'); SMKM.use_nodes = True; _n = SMKM.node_tree.nodes
for x in list(_n): _n.remove(x)
_d = _n.new('ShaderNodeBsdfDiffuse'); _d.inputs['Color'].default_value = (0.7, 0.72, 0.75, 1); _tr = _n.new('ShaderNodeBsdfTransparent'); _mx = _n.new('ShaderNodeMixShader'); _mx.inputs[0].default_value = 0.16; _oo = _n.new('ShaderNodeOutputMaterial')
SMKM.node_tree.links.new(_tr.outputs[0], _mx.inputs[1]); SMKM.node_tree.links.new(_d.outputs[0], _mx.inputs[2]); SMKM.node_tree.links.new(_mx.outputs[0], _oo.inputs[0])
SMK = []
for i_ in range(9):
    s2 = sph('Smoke%d' % i_, SMKM, 1.0, 16); s2.hide_render = True; s2.visible_shadow = False; SMK.append(s2)
WROW = []
for i_, (x_, s_) in enumerate(zip([-0.95, -0.32, 0.32, 0.95], ['1S', '1M', '10M', '1H'])):
    p_ = ped.copy(); p_.data = ped.data; bpy.context.collection.objects.link(p_); p_.scale = (0.5, 0.5, 0.5); p_.location = (x_, -0.1, -1.05); WROW.append(p_)
    l_ = LBLS[s_].copy(); l_.data = LBLS[s_].data; bpy.context.collection.objects.link(l_); l_.scale = (LBLS[s_].scale[0] * 0.5, 0.6, 1); l_.location = (x_, -0.33, -0.95); WROW.append(l_)
    if i_ < 2:
        c_ = ice.copy(); c_.data = ice.data; bpy.context.collection.objects.link(c_); c_.scale = (0.2, 0.2, 0.22); c_.location = (x_, -0.1, -0.7 + 0.22); WROW.append(c_)
rl_ = bpy.data.lights.new('CharRim', 'AREA'); rl_.energy = 250; rl_.size = 1.5; rl_.color = (0.9, 0.95, 1.0)
rlo = bpy.data.objects.new('CharRim', rl_); bpy.context.collection.objects.link(rlo); rlo.location = (-1.6, 2.4, 0.4); rlo.rotation_euler = (math.radians(100), 0, math.radians(-30))
# ---- camera
cd = bpy.data.cameras.new('Cam'); cd.sensor_fit = 'HORIZONTAL'; cd.lens = 50; cd.dof.use_dof = True
ft_ = bpy.data.objects.new('Focus', None); bpy.context.collection.objects.link(ft_); cd.dof.focus_object = ft_
cam = bpy.data.objects.new('Camera', cd); bpy.context.collection.objects.link(cam)
tc = cam.constraints.new('TRACK_TO'); tc.target = ft_; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'; scene.camera = cam
S.setup_render(scene, A.res, A.samples); scene.cycles.transmission_bounces = 10; scene.cycles.transparent_max_bounces = 16; scene.cycles.max_bounces = 12
scene.cycles.use_adaptive_sampling = True
hud = S.build_hud_scene(A.res, STAGES, 1, 'A'); S.composite(scene, hud)
# HUD materials for active / inactive swap
def hm(c, a, s=1.0):
    m = bpy.data.materials.new('hm'); m.use_nodes = True; n = m.node_tree.nodes
    for x in list(n): n.remove(x)
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*c, 1); e.inputs['Strength'].default_value = s
    t = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = a; o = n.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(t.outputs[0], mx.inputs[1]); m.node_tree.links.new(e.outputs[0], mx.inputs[2]); m.node_tree.links.new(mx.outputs[0], o.inputs[0]); return m
GOLDM, DIM, RDIM, RGOLD = hm((1, 0.56, 0.03), 1.0), hm((1, 1, 1), 0.42), hm((1, 1, 1), 0.22), hm((1, 0.56, 0.03), 1.0)

GOLD_T = {}
for s_ in STAGES:
    o_ = hud.objects['T' + s_]; g_ = o_.copy(); g_.data = o_.data.copy(); g_.name = 'G' + s_
    g_.data.materials.clear(); g_.data.materials.append(GOLDM); hud.collection.objects.link(g_); GOLD_T[s_] = g_; o_.data.materials[0] = DIM
# ---- state per frame
def arm_len(*arms):
    bpy.context.view_layer.update(); th = 0.22 * body.scale.x
    for a_, h_, rs, rh, sg in ((armR, handR, (0.58, 0, 1.05), (0.85, -0.45, 0.85), 1), (armL, handL, (-0.58, 0, 1.05), (-0.85, -0.45, 0.85), -1)):
        a_.location = body.matrix_world @ Vector(rs); rest = body.matrix_world @ Vector(rh)
        g = HV['grip']; gp = Vector((sg * (HV['face'] + 0.07), 0.0, HV['zc']))
        h_.location = rest.lerp(gp, g)
        bpy.context.view_layer.update(); a_.scale = ((h_.matrix_world.translation - a_.location).length, th, th)
SHOTS = [(0, 1.5, 'wide'), (1.9, 4.9, 'handle'), (16.8, 18.2, 'char'), (26.0, 27.2, 'handle'), (36.2, 37.4, 'char'), (42.5, 45.5, 'end')]
def hsm(x): return sm(max(0.0, min(1.0, x)))
def handle_vals(t):                       # (grip 0..1, lift dz, turn rz) for the two handling beats
    if 1.9 <= t < 4.9:
        grip = hsm((t - 1.9) / 0.6) * (1 - hsm((t - 4.4) / 0.5)); dz = 0.38 * hsm((t - 2.5) / 0.8) * (1 - hsm((t - 3.9) / 0.6))
        rz = math.radians(70) * hsm((t - 3.0) / 0.7) * (1 - hsm((t - 3.7) / 0.5)); return grip, dz, rz
    if 26.0 <= t < 27.2:
        grip = hsm((t - 26.0) / 0.35) * (1 - hsm((t - 26.85) / 0.35)); dz = 0.26 * hsm((t - 26.25) / 0.35) * (1 - hsm((t - 26.7) / 0.3)); return grip, dz, 0.0
    return 0.0, 0.0, 0.0
def cur_stage(t): return 1 + sum(t >= c for c in CUTS[:3])
def set_state(t):
    m = melt(t); sxy = 1 - 0.88 * m ** 1.15; sz = 1 - 0.95 * m; W = 0.9
    ice.scale = (W / 2 * sxy, W / 2 * sxy, W / 2 * sz); ice.location = (0, 0, W / 2 * sz); ice.hide_render = m > 0.985
    fr = pw(t, [(0, 0.3), (15, 0.28), (27, 0.2), (33, 0.08), (38, 0.0)])          # frost clears as the cube thins
    FMIX.inputs[0].default_value = fr
    core.scale = (W / 2 * sxy * 0.7, W / 2 * sxy * 0.7, W / 2 * sz * 0.7); core.location = ice.location; core.hide_render = ice.hide_render or fr < 0.01
    pr = min(0.48, 0.1 + 0.5 * m ** 0.7); pud.scale = (pr, pr, 0.006); pud.location = (0.02, -0.02, 0.006); pud.hide_render = m < 0.02
    zs = 0.05 + 0.33 * max(0.0, min(1.0, (0.95 - m) / 0.5))
    stick.location = (0.0, 0.0, zs); stick.rotation_euler = (0, 0, math.radians(18 + 10 * m)); stick.scale = (1.3, 1.3, 1.3)
    grip, dzl, rzl = handle_vals(t); HV['grip'] = grip; HV['face'] = W / 2 * sxy; HV['zc'] = ice.location.z + dzl
    if dzl > 0 or grip > 0:
        ice.location.z += dzl; ice.rotation_euler = (0, 0, rzl); stick.location.z += dzl; stick.rotation_euler = (0, 0, math.radians(18 + 10 * m) + rzl)
    else: ice.rotation_euler = (0, 0, 0)
    on = any(b <= t < b + BON for b in BLINKS)
    lb.inputs['Emission Strength'].default_value = 60.0 if on else 0.0; ld.energy = 6.0 if on else 0.0
    for d in drops:
        o = d['o']; age = t - d['tb']
        if age < 0 or m > 0.9 or dzl > 0.01: o.hide_render = True; continue
        if dzl > 0.01: o.hide_render = True; continue
        r = d['r'] * min(1, age / 2.0) * (1 - 0.4 * m); z0 = d['z'] * W * sz; z = max(0.03, z0 - d['v'] * max(0, age - 2.5) ** 1.4)
        if z <= 0.031 or z0 < 0.04: o.hide_render = True; continue
        o.hide_render = False; o.scale = (r, r * 0.8, r); o.location = (d['x'] * sxy, -W / 2 * sxy - r * 0.5, z)
    # torch: slides in at the start of each burn, flickers while on, slides out before the cut
    on_t = [b for b in BURN if b[0] - 0.5 <= t <= b[1] + 0.5]
    tipx = (W / 2) * sxy + 0.12
    if on_t:
        b0, b1 = on_t[0]; slide = sm(max(0, min(1, (t - (b0 - 0.5)) / 0.5))) * sm(max(0, min(1, ((b1 + 0.5) - t) / 0.5)))
        burning = b0 <= t <= b1
    else: slide = 0.0; burning = False
    tx = 0.45 * sxy + 0.04; tz = 0.9 * sz * 0.8 + 0.05
    torch.location = (tx + 0.1 + 1.0 * (1 - slide), -0.6, tz + 0.2 + 0.7 * (1 - slide)); torch.rotation_euler = (0, math.radians(-42), 0); torch.scale = (1.9, 1.9, 1.9)
    face(t)
    arm_len(armR, armL)
    core.hide_render = True
    for q in INNER: q.hide_render = ice.hide_render
    jit = 1 + 0.12 * math.sin(t * 61) + 0.08 * math.sin(t * 97 + 1) + 0.05 * math.sin(t * 143)
    k = (1.0 if burning else 0.0)
    fl_out.scale = (0.2 * jit * max(k, 1e-3), 0.026 * max(k, 1e-3), 0.026 * max(k, 1e-3)); fl_in.scale = (0.12 * jit * max(k, 1e-3), 0.015 * max(k, 1e-3), 0.015 * max(k, 1e-3))
    fld.energy = 40.0 * jit * k
    # camera: slow push in, then rack to the stick, then close on the LED
    c0 = pw(t, [(0, 3.3), (27, 2.8), (38, 2.2), (45, 1.5)]); h = pw(t, [(0, 0.95), (27, 0.9), (38, 0.55), (45, 0.42)])
    fx = pw(t, [(0, 0.0), (27, 0.0), (38, 0.0), (45, -0.1)]); fz = pw(t, [(0, 0.4), (27, 0.35), (33, zs + 0.04), (45, zs + 0.04)])
    ft_.location = (0.0, 0.0 if t < 38 else -0.02, fz)
    cam.location = (-0.25 - 0.1 * sm(min(1, t / 45)), -c0, h); cd.dof.aperture_fstop = pw(t, [(0, 2.0), (38, 1.8), (45, 1.6)])
    shot = 'macro'; f0_ = 0; f1_ = 1
    for (f0, f1, k_) in SHOTS:
        if f0 <= t < f1: shot = k_; f0_ = f0; f1_ = f1
    pedvis = shot != 'char'
    ped.hide_render = False
    if shot != 'end':
        ped.rotation_euler = (0, 0, 0); ped.location = (0, 0, -0.7)
        for o_ in SMK: o_.hide_render = True
    for o_ in WROW: o_.hide_render = (shot != 'wide')
    for o_ in [ice, pud, stick, ped] + [d['o'] for d in drops] + INNER:
        if not pedvis or shot == 'wide': o_.hide_render = True
    for s_, o_ in LBLS.items(): o_.hide_render = (s_ != STAGES[cur_stage(t) - 1]) or not pedvis or shot == 'wide'
    for o_ in [torch, fl_out, fl_in]: pass
    torch_vis = (shot == 'macro')
    for o_ in [torch] + list(torch.children_recursive): o_.hide_render = not torch_vis
    for o_ in list(stick.children): o_.hide_render = (not pedvis) or shot == 'wide'
    for o_ in list(body.children_recursive) + [armR, armL] + list(handR.children) + list(handL.children): o_.hide_render = (shot in ('macro', 'end'))
    body.location.z = -0.7 if shot == 'handle' else -1.4; body.scale = (0.85, 0.85, 0.85) if shot == 'wide' else ((1.5, 1.5, 1.5) if shot == 'handle' else (1, 1, 1)); body.location.y = 0.5 if shot == 'wide' else (CY + 0.5 if shot == 'handle' else CY)
    body.rotation_euler = (math.radians(-45), 0, 0) if shot == 'wide' else (0, 0, 0); headrig.rotation_euler = (math.radians(40), 0, 0) if shot == 'wide' else (0, 0, 0)
    arm_len()
    if shot == 'char':
        u = (t - f0_) / (f1_ - f0_)
        cam.location = (0.05, CY - 1.9 - 0.15 * u, -0.7); ft_.location = (0.0, CY - 0.3, 0.1); cd.dof.aperture_fstop = 5.0
    elif shot == 'handle':
        cam.location = (0.0, -3.7, 0.9); ft_.location = (0.0, 0.0, 0.55); cd.dof.aperture_fstop = 6.0
    elif shot == 'end':
        cam.location = (0.8, -3.2, -0.7); ft_.location = (0.8, 0.0, -0.8); cd.dof.aperture_fstop = 5.0
        u = max(0.0, min(1.0, (t - 43.0) / 1.1)); th = math.radians(90) * sm(u); c_, s_ = math.cos(th), math.sin(th)
        ped.rotation_euler = (0, th, 0); ped.location = (0.46 - 0.46 * c_ + 0.7 * s_, 0, -1.4 + 0.46 * s_ + 0.7 * c_)
        LBLS['1H'].rotation_euler = (math.pi / 2, th, 0); LBLS['1H'].location = (ped.location.x + 0.2 * s_, -0.49, ped.location.z + 0.2 * c_); LBLS['1H'].hide_render = False
        sx_ = ped.location.x + (0.7 + zs) * s_; sz_ = ped.location.z + (0.7 + zs) * c_
        if u > 0.5: v = u - 0.5; sx_ += 1.4 * v; sz_ = max(-1.36, sz_ - 3.0 * v * v)
        stick.location = (sx_, 0, sz_)
        pud.hide_render = True
        for i_, sm_ in enumerate(SMK):
            ag = t - 43.0 - i_ * 0.18
            if ag < 0 or ag > 2.5: sm_.hide_render = True; continue
            sm_.hide_render = False; r_ = 0.06 + 0.16 * ag; sm_.scale = (r_, r_, r_ * 1.2); sm_.location = (stick.location.x + 0.05 * math.sin(i_ * 2 + ag * 2), 0.0, stick.location.z + 0.1 + 0.55 * ag)
    elif shot == 'wide':
        cam.location = (0.0, -4.0, -0.4); ft_.location = (0.0, 0.2, -0.75); cd.dof.aperture_fstop = 8.0
    else:
        cd.dof.aperture_fstop = 4.0; ft_.location = (0.0, 0.0, -0.3 if t < 38 else zs + 0.04); cam.location = (0.0, -2.8 + (1.2 * sm(min(1, max(0, (t - 38) / 4.5))) if t > 38 else 0), -0.2 if t < 38 else 0.4)
    # HUD
    cur = 1 + sum(t >= c for c in CUTS[:3])
    for i, s in enumerate(STAGES):
        on_ = (i + 1 == cur); hud.objects['T' + s].hide_render = on_; GOLD_T[s].hide_render = not on_
        pr_ = (t - ([0] + CUTS)[i]) / (CUTS[i] - ([0] + CUTS)[i]) if on_ else 0.0
        fo_ = hud.objects['Fill%d' % i]; fo_.scale.x = max(0.001, min(1.0, pr_)); fo_.hide_render = not on_
ap2 = argparse.ArgumentParser(); ap2.add_argument('--bake', default=''); ap2.add_argument('--audio', default='')
B, _ = ap2.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
if B.bake:
    # Bake every frame into keyframes so the .blend plays and renders on its own (no script needed on the user's PC).
    N = int(45 * FPS)
    for f in range(N):
        set_state(f / FPS)
        for o in [body, ice, core, pud, stick, torch, fl_out, fl_in, cam, ft_, ped] + list(LBLS.values()) + list(torch.children_recursive) + WROW + SMK + list(handR.children) + list(handL.children) + [headrig] + list(stick.children) + list(body.children_recursive) + CHAR_KEYS + [d['o'] for d in drops]:
            for p in ('location', 'scale', 'rotation_euler'): o.keyframe_insert(p, frame=f)
            o.keyframe_insert('hide_render', frame=f)
        for o in [hud.objects['Fill%d' % i] for i in range(4)] + [hud.objects['T' + s] for s in STAGES] + list(GOLD_T.values()):
            o.keyframe_insert('hide_render', frame=f)
        for i in range(4): hud.objects['Fill%d' % i].keyframe_insert('scale', frame=f)
        FMIX.inputs[0].keyframe_insert('default_value', frame=f); lb.inputs['Emission Strength'].keyframe_insert('default_value', frame=f)
        ld.keyframe_insert('energy', frame=f); fld.keyframe_insert('energy', frame=f); cd.dof.keyframe_insert('aperture_fstop', frame=f)
    for ac in bpy.data.actions:
        for fc in ac.fcurves:
            for kp in fc.keyframe_points: kp.interpolation = 'CONSTANT'
    scene.frame_start, scene.frame_end = 0, N - 1; scene.render.fps = FPS
    scene.use_nodes = True
    if B.audio:
        scene.sequence_editor_create(); scene.sequence_editor.sequences.new_sound('mix', B.audio, 1, 0)
    r = scene.render; r.image_settings.file_format = 'FFMPEG'; r.ffmpeg.format = 'MPEG4'; r.ffmpeg.codec = 'H264'
    r.ffmpeg.constant_rate_factor = 'HIGH'; r.ffmpeg.audio_codec = 'AAC'; r.ffmpeg.audio_bitrate = 192; r.filepath = '//render/ice_cube_short.mp4'
    scene.cycles.device = 'GPU'
    for d in drops: pass
    for o in bpy.data.objects: o.select_set(False)
    bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=A.save_blend, relative_remap=True)
    print('BAKED', A.save_blend); sys.exit()
if A.no_hud:
    for n_ in scene.node_tree.nodes:
        if n_.bl_idname == 'CompositorNodeAlphaOver': n_.inputs[0].default_value = 0.0
def on_frame(scn, *a): set_state((scn.frame_current) / FPS)
bpy.app.handlers.frame_change_pre.append(on_frame)
scene.frame_start, scene.frame_end = A.frames; scene.frame_step = A.step; scene.render.fps = FPS
scene.render.filepath = A.out_dir.rstrip('/') + '/f_'; scene.render.image_settings.file_format = 'PNG'
if A.save_blend: bpy.ops.wm.save_as_mainfile(filepath=A.save_blend)
if A.hud_only:
    hud.frame_start, hud.frame_end = A.frames; hud.frame_step = A.step; hud.render.filepath = A.out_dir.rstrip('/') + '/h_'
    hud.render.image_settings.file_format = 'PNG'; hud.render.image_settings.color_mode = 'RGBA'
    bpy.ops.render.render(animation=True, scene=hud.name)
else: bpy.ops.render.render(animation=True, scene=scene.name)
print('DONE frames', A.frames)
