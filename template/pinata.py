"""Short 3: Pinata. Builds the whole scene and animation from code (same look as ice.py).
Run (any chunk):  blender -b -P template/pinata.py -- --frames A B --out-dir out/plate --res 1080 1920 --samples 96 --no-hud
HUD overlay only: blender -b -P template/pinata.py -- --frames 0 746 --out-dir out/hud --res 1080 1920 --hud-only
Timeline (30 fps): 5.0 s silent set-up, then four VO lines (split at the sentence silences) at P = 5.0, 9.38, 13.76, 18.35 s with 2.6 s of action between, hold to 24.2 s = 727 frames (0..726). Same frames flag for HUD-only.
"""
import bpy, sys, os, math, json, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 726]); ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920]); ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--device', default='CPU'); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--save-blend', default=''); ap.add_argument('--no-hud', action='store_true'); ap.add_argument('--hud-only', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res; S.A.device = A.device
FPS = 30; T0 = 5.5; STAGES = ['$1', '$10', '$100', '$1000']
sm = lambda x: x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * max(0, min(1, x))
def hsm(x): return sm(max(0.0, min(1.0, x)))
def pw(t, pts):
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1: return lerp(v0, v1, (t - t0) / (t1 - t0))
    return pts[-1][1]
S.clear(); scene = bpy.context.scene
S.build_backdrop(); S.build_props(extras=False)
for o_ in bpy.data.objects:
    if o_.name in ('Table', 'Backdrop', 'Cove'): o_.location.z -= 1.4
for n_ in bpy.data.materials['BackdropMat'].node_tree.nodes:
    if n_.bl_idname == 'ShaderNodeValToRGB': n_.color_ramp.elements[0].color = (0.22, 0.23, 0.25, 1); n_.color_ramp.elements[1].color = (0.03, 0.033, 0.04, 1)
for n_ in bpy.data.materials['Wood'].node_tree.nodes:
    if n_.bl_idname == 'ShaderNodeValToRGB': n_.color_ramp.elements[0].color = (0.025, 0.01, 0.005, 1); n_.color_ramp.elements[1].color = (0.15, 0.07, 0.03, 1)
tgt = bpy.data.objects.new('LightTarget', None); bpy.context.collection.objects.link(tgt); tgt.location = (0, 0, -0.5)
S.build_lights(tgt)
for l_ in bpy.data.lights:
    if l_.name == 'Key': l_.energy *= 1.3; l_.size = 3.0
    if l_.name == 'Fill': l_.energy *= 0.5
def cube(name, mat, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    S.smooth(o); b = o.modifiers.new('B', 'BEVEL'); b.width = bevel; b.segments = 6; b.limit_method = 'ANGLE'; return o
def sph(name, mat, r=1.0, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=12, radius=r); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat); S.smooth(o); return o

exec(open(os.path.join(HERE, 'character_v3.py')).read())
HV = dict(grip=0.0, gc=Vector((0, 0, 0)), gh=0.3, raise_=0.0, hand=None)
def face_apply_old(br, mo, ey):
    FACE['BrowL'].rotation_euler = (0, 0, -abs(br[0]) if br[0] > 0 else abs(br[0])); FACE['BrowR'].rotation_euler = (0, 0, -br[1] if br[1] < 0 else -abs(br[1]))
    FACE['BrowL'].location.z = FZ + 0.15 + (0.04 if br[0] < 0 else 0); FACE['BrowR'].location.z = FZ + 0.15 + (0.04 if br[1] < 0 else 0)
    for s_ in 'LR':
        FACE['Eye' + s_].scale = (0.075 * ey, 0.012, 0.095 * ey); FACE['Pup' + s_].scale = (0.03, 0.008, 0.04)
    FACE['Mouth'].scale = (mo[0], 0.01, mo[1]); FACE['Tongue'].scale = (mo[0] * 0.6, 0.008, mo[1] * 0.55) if mo[1] > 0.1 else (0.0001, 0.0001, 0.0001)
EXPR_OLD = {'focus': ((0.15, -0.15), (0.05, 0.01), 1.0), 'shock': ((-0.45, -0.45), (0.11, 0.14), 1.55), 'blank': ((0.0, 0.0), (0.05, 0.008), 0.9),
        'confused': ((-0.2, 0.3), (0.04, 0.02), 1.2), 'awe': ((-0.5, -0.5), (0.09, 0.1), 1.5), 'smirk': ((0.0, 0.35), (0.07, 0.012), 1.0)}

def arm_len_old():
    bpy.context.view_layer.update(); th = 0.2 * body.scale.x; sh = {}
    for h_, rs, sg in ((handR, (0.5, 0, 1.0), 1), (handL, (-0.5, 0, 1.0), -1)):
        sh[sg] = body.matrix_world @ Vector(rs)
        rh = Vector((0.75, -0.3, 0.3)).lerp(Vector((0.95, -0.25, 2.2)), HV['raise_']); rh.x *= sg
        rest = body.matrix_world @ rh; gp = HV['gc'] + Vector((sg * (HV['gh'] + 0.07), 0, 0))
        h_.location = rest.lerp(gp, HV['grip'])
        if sg == 1 and HV['hand'] is not None: h_.location = HV['hand']
    arms_ik(sh, None, th)
import random
rnd = random.Random(11)
GR = -1.4; SY = -0.35; ZC = -0.1; LS = 5.6; ANC = ZC + LS
BX = [-2.0, -2.1, -1.3, -0.4]
PR = [0.2, 0.3, 0.45, 0.65]; PX = [-1.15, -0.5, 0.22, 1.28]
LAND = [1.2, 2.2, 3.2, 4.2]; ST = [0.0, 1.2, 2.2, 3.2]
# VO is split at the sentence silences; each line sits on its own beat (source offsets a_k, lengths, placement P_k)
VA = [0.0, 2.34, 4.52, 6.90]; VL = [1.78, 1.78, 1.99, 2.59]; GAP = 2.6; P = [5.0]
for k in range(3): P.append(P[-1] + VL[k] + GAP)
def fmap(src):
    k = max(j for j in range(4) if src >= VA[j] - 0.01); return P[k] + src - VA[k]
TH = [fmap(1.2), fmap(3.05), fmap(5.5), fmap(8.1)]; HITS = [[TH[0]], [TH[1]], [TH[2]], [fmap(7.4), TH[3]]]
END = P[3] + VL[3]; TOTAL = END + 3.3
EXPR_T = [(0, 'focus'), (TH[0] + 0.25, 'blank'), (TH[1] + 0.25, 'confused'), (TH[2] + 0.3, 'blank'), (HITS[3][0] - 0.8, 'focus'), (TH[3] + 0.2, 'awe'), (TH[3] + 1.8, 'blank')]
PAL = [(0.92, 0.1, 0.45), (0.96, 0.8, 0.08), (0.05, 0.65, 0.85), (0.95, 0.35, 0.05), (0.1, 0.72, 0.28), (0.52, 0.15, 0.78)]
COLS = [(0, 1), (2, 3), (4, 0), (5, 1)]
paper = {}
def pm(ix): 
    if ix not in paper: paper[ix] = S.mat('Paper%d' % ix, PAL[ix], 0.55, coat=0.15)
    return paper[ix]
def build_pin(name, r, c0, c1, par):
    parts = []
    b = sph(name + 'B', pm(c0), r * 0.82, 28); b.parent = par; parts.append(b)
    for k in range(8):
        a = k * math.pi / 4; bpy.ops.mesh.primitive_cone_add(vertices=20, radius1=r * 0.5, radius2=r * 0.04, depth=r * 0.7)
        c = bpy.context.active_object; c.name = name + 'C%d' % k; c.data.materials.append(pm(c1 if k % 2 else c0)); S.smooth(c)
        c.location = (math.sin(a) * r * 0.92, 0, math.cos(a) * r * 0.92); c.rotation_euler = (0, a, 0); c.parent = par; parts.append(c)
    for k, zz in enumerate(()):
        rg = cube(name + 'R%d' % k, pm(c1), 0.01); rg.scale = (r * 0.84 * math.sqrt(1 - zz * zz * 0.7), r * 0.5, r * 0.05); rg.location = (0, -r * 0.62 * math.sqrt(1 - zz * zz), zz * r * 0.7); rg.parent = par; parts.append(rg)
    return parts
PIN = []
TAGM = S.mat('TagPlate', (0.03, 0.03, 0.035), 0.35); LBLM = S.mat('TagWhite', (1, 1, 1), 0.3)
LBLM.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 1, 1, 1); LBLM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.8
fnt = bpy.data.fonts.load(os.path.join(HERE, 'fonts', 'NotoSans-Bold.ttf'))
STRM = S.mat('Rope', (0.75, 0.6, 0.35), 0.7)
for i in range(4):
    r = PR[i]; root = bpy.data.objects.new('Anchor%d' % i, None); bpy.context.collection.objects.link(root)
    pin = bpy.data.objects.new('Pin%d' % i, None); bpy.context.collection.objects.link(pin); pin.parent = root; pin.location = (0, 0, -LS)
    parts = build_pin('P%d' % i, r, COLS[i][0], COLS[i][1], pin)
    bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.012, depth=LS - r * 0.9, location=(0, 0, -(LS - r * 0.9) / 2 - 0.0)); st_ = bpy.context.active_object; st_.name = 'String%d' % i; st_.data.materials.append(STRM); st_.parent = root
    w = 0.36 + 0.75 * r; sg_ = bpy.data.objects.new('Sign%d' % i, None); bpy.context.collection.objects.link(sg_); sg_.location = (PX[i], SY - 1.35, GR); sg_.rotation_euler = (-0.12, 0, 0)
    pl = cube('Plate%d' % i, TAGM, 0.02); pl.scale = (w / 2, 0.025, 0.2); pl.location = (0, 0, 0.2); pl.parent = sg_
    cu = bpy.data.curves.new('Tag%d' % i, 'FONT'); cu.body = STAGES[i]; cu.font = fnt; cu.size = 0.26 if i < 3 else 0.22; cu.extrude = 0.008; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    tg_ = bpy.data.objects.new('Tag%d' % i, cu); bpy.context.collection.objects.link(tg_); tg_.data.materials.append(LBLM); tg_.parent = sg_; tg_.location = (0, -0.03, 0.2); tg_.rotation_euler = (math.pi / 2, 0, 0)
    PIN.append(dict(root=root, pin=pin, parts=parts, string=st_, sign=sg_, r=r))
# small piñata (the $1000 surprise)
SP = bpy.data.objects.new('SmallRoot', None); bpy.context.collection.objects.link(SP); SPR = 0.3; build_pin('SM', SPR, 5, 3, SP)
# fragments, confetti, dust, candies, coin
SHARD = []; CONF = []
for i in range(4):
    sh = []
    for k in range(16 if i < 3 else 22):
        c0, c1 = COLS[i]; o = cube('Shard%d_%d' % (i, k), pm(c0 if k % 2 else c1), 0.004); sz = PR[i] * rnd.uniform(0.18, 0.34); o.scale = (sz, sz * 0.15, sz * rnd.uniform(0.5, 1.0))
        a = rnd.uniform(0, 2 * math.pi); sp_ = rnd.uniform(1.0, 2.6) * (0.7 + PR[i]); v = Vector((math.cos(a) * sp_, rnd.uniform(-0.9, 0.9) * sp_ * 0.5 - 0.3, rnd.uniform(0.6, 2.4)))
        sh.append((o, v, Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 8, sz)); o.hide_render = True
    SHARD.append(sh); cf = []
    for k in range(34):
        o = cube('Conf%d_%d' % (i, k), pm(rnd.randrange(6)), 0.001); o.scale = (0.035, 0.0035, 0.05); a = rnd.uniform(0, 2 * math.pi); sp_ = rnd.uniform(0.6, 3.0)
        cf.append((o, Vector((math.cos(a) * sp_, rnd.uniform(-1, 1) * sp_ * 0.6, rnd.uniform(0.8, 3.2))), rnd.uniform(0, 6), rnd.uniform(5, 12))); o.hide_render = True
    CONF.append(cf)
DUSTM = hm_ = None
def hm(c, a, s=1.0):
    m = bpy.data.materials.new('hm'); m.use_nodes = True; n = m.node_tree.nodes
    for x in list(n): n.remove(x)
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*c, 1); e.inputs['Strength'].default_value = s
    t = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = a; o = n.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(t.outputs[0], mx.inputs[1]); m.node_tree.links.new(e.outputs[0], mx.inputs[2]); m.node_tree.links.new(mx.outputs[0], o.inputs[0]); return m
DUSTM = hm((0.85, 0.8, 0.7), 0.3, 0.9); DUST = []
for k in range(6):
    d_ = sph('Dust%d' % k, DUSTM, 0.2, 12); d_.hide_render = True; DUST.append((d_, Vector((rnd.uniform(-0.5, 0.5), rnd.uniform(-0.5, 0.2), rnd.uniform(-0.1, 0.4)))))
CAND = []
for k, cc in enumerate([0, 4, 2]):
    root = bpy.data.objects.new('Candy%d' % k, None); bpy.context.collection.objects.link(root)
    b = sph('CandyB%d' % k, pm(cc), 0.085, 16); b.scale = (1.3, 0.9, 0.9); b.parent = root
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_cone_add(vertices=12, radius1=0.06, radius2=0.005, depth=0.08); c = bpy.context.active_object; c.data.materials.append(pm(1)); c.parent = root
        c.location = (sgn * 0.14, 0, 0); c.rotation_euler = (0, sgn * math.pi / 2, 0)
    hid_ = root; CAND.append(root)
coin = bpy.data.objects.new('Coin', None); bpy.context.collection.objects.link(coin)
GOLD = S.mat('Gold', (1.0, 0.68, 0.16), 0.25, metal=1.0, coat=0.3, coat_rough=0.08); _gb = GOLD.node_tree.nodes['Principled BSDF']; _gb.inputs['Emission Color'].default_value = (1.0, 0.6, 0.1, 1); _gb.inputs['Emission Strength'].default_value = 0.2
bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.16, depth=0.03); cn = bpy.context.active_object; cn.data.materials.append(GOLD); S.smooth(cn); cn.parent = coin; cn.rotation_euler = (math.pi / 2, 0, 0)
bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.008); tr = bpy.context.active_object; tr.data.materials.append(GOLD); tr.parent = coin; tr.rotation_euler = (math.pi / 2, 0, 0); tr.location = (0, -0.018, 0)
# stick
stick = bpy.data.objects.new('Stick', None); bpy.context.collection.objects.link(stick); stick.rotation_mode = 'QUATERNION'
WOOD = S.mat('StickWood', (0.7, 0.45, 0.2), 0.5); RED = pm(0)
sb = cube('StickBody', WOOD, 0.015); sb.scale = (0.75, 0.05, 0.05); sb.location = (0.7, 0, 0); sb.parent = stick
for k in range(4):
    sr = cube('StickBand%d' % k, RED, 0.005); sr.scale = (0.04, 0.045, 0.045); sr.location = (0.5 + k * 0.25, 0, 0); sr.parent = stick
sk = sph('StickKnob', WOOD, 0.065, 12); sk.location = (1.45, 0, 0); sk.parent = stick
STL = 1.0
# lights
rl_ = bpy.data.lights.new('CharRim', 'AREA'); rl_.energy = 250; rl_.size = 1.5; rl_.color = (0.9, 0.95, 1.0)
rlo = bpy.data.objects.new('CharRim', rl_); bpy.context.collection.objects.link(rlo); rlo.location = (-1.6, 2.4, 0.4); rlo.rotation_euler = (math.radians(100), 0, math.radians(-30))

# ---- camera / render / HUD
cd = bpy.data.cameras.new('Cam'); cd.sensor_fit = 'HORIZONTAL'; cd.lens = 42; cd.dof.use_dof = True
ft_ = bpy.data.objects.new('Focus', None); bpy.context.collection.objects.link(ft_); cd.dof.focus_object = ft_
cam = bpy.data.objects.new('Camera', cd); bpy.context.collection.objects.link(cam)
tc = cam.constraints.new('TRACK_TO'); tc.target = ft_; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'; scene.camera = cam
S.setup_render(scene, A.res, A.samples); scene.cycles.transmission_bounces = 8; scene.cycles.transparent_max_bounces = 12; scene.cycles.max_bounces = 10
scene.cycles.use_adaptive_sampling = True
hud = S.build_hud_scene(A.res, STAGES, 1, 'A'); S.composite(scene, hud)
def hm(c, a, s=1.0):
    m = bpy.data.materials.new('hm'); m.use_nodes = True; n = m.node_tree.nodes
    for x in list(n): n.remove(x)
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*c, 1); e.inputs['Strength'].default_value = s
    t = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = a; o = n.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(t.outputs[0], mx.inputs[1]); m.node_tree.links.new(e.outputs[0], mx.inputs[2]); m.node_tree.links.new(mx.outputs[0], o.inputs[0]); return m
GOLDM, DIM = hm((1, 0.56, 0.03), 1.0), hm((1, 1, 1), 0.42)
for s_ in STAGES:
    o_ = hud.objects['T' + s_]; o_.data.space_character = 1.0; o_.data.size = 0.74
GOLD_T = {}
for s_ in STAGES:
    o_ = hud.objects['T' + s_]; g_ = o_.copy(); g_.data = o_.data.copy(); g_.name = 'G' + s_
    g_.data.materials.clear(); g_.data.materials.append(GOLDM); hud.collection.objects.link(g_); GOLD_T[s_] = g_; o_.data.materials[0] = DIM
SEG = [(P[k] - 0.3, (P[k + 1] - 0.3) if k < 3 else END) for k in range(4)]
RC = [-0.9, -0.7, -0.45]
CAMK = [(0.0, (-0.5, -7.8, 0.35), (-0.5, 0.0, 0.35)), (4.5, (-0.5, -7.8, 0.35), (-0.5, 0.0, 0.35))]
for k in range(4):   # reaction shot on the character after each reveal, then back to the wide
    tr = TH[k] + 1.3; cx = BX[k] + 0.3 if k < 3 else -0.3
    CAMK += [(tr, (-0.5, -7.8, 0.35), (-0.5, 0.0, 0.35))] if False else []
    if k < 3: CAMK += [(TH[k] + 1.0, (-0.5, -7.8, 0.35), (-0.5, 0.0, 0.35)), (TH[k] + 1.9, (RC[k], -6.8, 0.4), (RC[k], 0.0, 0.4)), (TH[k] + 3.2, (RC[k], -6.8, 0.4), (RC[k], 0.0, 0.4)), (HITS[k + 1][0] - 1.6, (-0.5, -7.8, 0.35), (-0.5, 0.0, 0.35))]
CAMK += [(TH[3] + 0.4, (-0.3, -7.2, 0.3), (-0.3, 0.0, 0.3)), (TH[3] + 1.5, (0.0, -6.9, 0.2), (0.2, 0.0, 0.1)), (TOTAL, (0.2, -6.6, 0.1), (0.35, 0.0, 0.0))]
CAMK.sort(key=lambda c: c[0])
def hid(o, f):
    o.hide_render = f
    for c in o.children_recursive: c.hide_render = f
def fall(h0, s, g=9.8): return h0 - 0.5 * g * s * s
def bounce_z(zs, zr, s, hl=0.0, k=0.35, g=9.8):
    """z for an object dropped from zs onto ground zr at time s, bouncing with restitution k"""
    t1 = math.sqrt(2 * max(1e-6, zs - zr) / g)
    if s < t1: return zs - 0.5 * g * s * s
    v = g * t1 * k; s -= t1
    for _ in range(4):
        tb = 2 * v / g
        if s < tb: return zr + v * s - 0.5 * g * s * s
        s -= tb; v *= k
    return zr
def aim(i, hit_phase):
    """returns (hand world pos, stick dir) for swing phase 0..1 (0 windup, 1 contact) on pinata i"""
    r = PR[i]; c = Vector((PX[i], SY, ZC)); P = c + Vector((0.7, 0, 0.7)) * (r * 0.9)
    hh = P + Vector((0.7, 0.0, 0.7)) * STL; wu = hh + Vector((0.2, 0.05, 0.8)); e = hit_phase * hit_phase
    pos = wu.lerp(hh, e); d = Vector((0.45, 0, 0.9)).normalized().lerp(Vector((-0.7, 0, -0.7)).normalized(), e).normalized(); return pos, d
def set_state(t):
    # ---- character walks to each piñata
    wx = [(0, BX[0])] + [(LAND[i], BX[0]) for i in range(4)]
    for i in range(4):
        tgt = BX[i]; tm = HITS[i][0] - 1.0
        wx += [(tm - 0.6 if i else 4.5, wx[-1][1]), (tm if i else HITS[0][0] - 0.9, tgt), (HITS[i][-1] + 0.5, tgt)]
    wx += [(TH[3] + 2.0, BX[3]), (TH[3] + 4.0, 0.1)]
    wx = sorted(set(wx), key=lambda p: p[0]); body.scale = (1.3, 1.3, 1.3)
    body.location = (pw(t, wx), 0.95, GR + 1.456); body.rotation_euler = (0, 0, 0)
    ex = EXPR_T[0][1]
    for tt, nm in EXPR_T:
        if t >= tt: ex = nm
    face_apply(*EXPR[ex]); HV['raise_'] = 0.0; HV['grip'] = 0.0; HV['hand'] = None
    # ---- piñatas: carried in, hung, sway, hits, burst
    for i, B in enumerate(PIN):
        r = PR[i]; root = B['root']; st = ST[i]; vis = t >= st; hid(root, not vis)
        for sp_ in (B['sign'],): hid(sp_, not vis)
        if not vis: continue
        sway = 0.0
        for h in HITS[i]:
            if t > h: sway += 0.10 * math.exp(-(t - h) * 1.1) * math.cos((t - h) * 4.2) * (1.4 if i < 2 else 1.0) * (0.55 if i == 3 else 1.0)
        sway += 0.012 * math.sin(t * 1.7 + i)
        burst = t >= TH[i]
        for p in B['parts']: p.hide_render = burst
        if t < LAND[i]:
            u = hsm((t - st) / (LAND[i] - st)); start = Vector((PX[i] * 0.8, SY + 0.45, -0.7)); slot = Vector((PX[i], SY, ZC)); p_ = start.lerp(slot, u); p_.z += 0.3 * math.sin(math.pi * u)
            sc = 0.35 + 0.65 * hsm((t - st) / 0.12); root.location = Vector((p_.x, p_.y, p_.z + LS)); root.scale = (sc, sc, sc); root.rotation_euler = (0, 0, 0)
            pass
        else:
            root.location = Vector((PX[i], SY, ANC)); root.scale = (1, 1, 1); root.rotation_euler = (0, sway, 0)
            dt = t - LAND[i]
            if dt < 0.35 and i == 3 or (dt < 0.35 and i == max(j for j in range(4) if t >= LAND[j])):
                pass
        # pinata centre in world for effects
        cpos = Vector((PX[i] + math.sin(sway) * LS, SY, ANC - math.cos(sway) * LS)) if t >= LAND[i] else Vector((PX[i], SY, ZC))
        # fragments + confetti
        s = t - TH[i]
        for k, (o, v, spin, sz) in enumerate(SHARD[i]):
            if s < 0 or s > 4.0: o.hide_render = True; continue
            o.hide_render = False; pz = cpos.z + v.z * s - 0.5 * 9.0 * s * s; z_ = max(GR + sz * 0.2, pz); fl = pz > GR + sz * 0.2
            o.location = Vector((cpos.x + v.x * min(s, 1.4 if not fl else 9), cpos.y + v.y * min(s, 1.2), z_)); f = 1.0 if s < 3.0 else max(0.0, (4.0 - s))
            o.scale = (sz * f, sz * 0.15 * f, sz * 0.7 * f); o.rotation_euler = (spin.x * min(s, 0.9), spin.y * min(s, 0.9), spin.z * min(s, 0.9))
        for k, (o, v, ph, fr) in enumerate(CONF[i]):
            if s < 0 or s > 3.2: o.hide_render = True; continue
            o.hide_render = False; vz = v.z; z_ = cpos.z + vz * s - 0.5 * 2.4 * s * s - 0.0; z_ = max(GR + 0.02, z_); air = z_ > GR + 0.03
            o.location = Vector((cpos.x + v.x * min(s, 1.5) + (0.12 * math.sin(s * 4 + ph) if air else 0), cpos.y + v.y * min(s, 1.5), z_))
            o.rotation_euler = (s * fr * (1 if air else 0), ph, s * 3.0 * (1 if air else 0)); o.scale = (0.035, 0.0035, 0.05) if s < 2.6 else tuple(0.0001 for _ in range(3))
    # ---- $1: dust puff
    for k, (d_, vv) in enumerate(DUST):
        s = t - TH[0]
        if s < 0 or s > 1.1: d_.hide_render = True; continue
        d_.hide_render = False; u = s / 1.1; d_.location = Vector((PX[0] + vv.x * u, SY + vv.y * u, ZC + vv.z * u * 0.6)); q = 0.5 + 2.2 * u if u < 0.5 else (0.5 + 1.1) * (1 - u) * 2 * 1.0
        q = (0.3 + 1.6 * math.sin(math.pi * min(1.0, u)) ) ; d_.scale = (q, q, q)
    # ---- $10: three candies
    for k, c in enumerate(CAND):
        t0_ = TH[1] + 0.12 + 0.3 * k; s = t - t0_
        if s < 0: hid(c, True); continue
        hid(c, False); x1 = PX[1] + (-0.35 + 0.35 * k); y1 = SY + 0.05 - 0.05 * (k % 2)
        z_ = bounce_z(ZC - 0.1, GR + 0.08, s, k=0.45); c.location = Vector((PX[1] + (x1 - PX[1]) * min(1.0, s / 0.55), SY + (y1 - SY) * min(1, s / 0.5), z_)); c.rotation_euler = (s * 3 * (s < 0.9), 0, s * 4 * (s < 0.7) + k)
    # ---- $100: coin falls, bounces, rolls, topples
    s = t - (TH[2] + 0.1)
    if s < 0: hid(coin, True)
    else:
        hid(coin, False); R_ = 0.16; z_ = bounce_z(ZC - 0.1, GR + R_, s, k=0.4); sr = max(0.0, s - 0.75); vroll = 1.6
        dx = (vroll * (1 - math.exp(-1.7 * sr)) / 1.7) if s > 0.75 else 0.0
        tt = 0.75 + 1.5
        topple = hsm((s - tt) / 0.22)
        coin.location = Vector((PX[2] + 0.05 + dx + 0.12 * min(1, s / 0.6), SY - 0.1 + 0.3 * min(1, s / 0.75), lerp(z_, GR + 0.02, topple) if s > 1.7 else z_))
        coin.rotation_euler = (math.pi / 2 * topple * 0.0 + 0.0, -dx / R_ if True else 0, 0)
        if topple > 0: coin.rotation_euler = (math.radians(90) * topple, -dx / R_, 0)
        if s < 0.75: coin.rotation_euler = (0.0, s * 9, 0)
    # ---- small piñata
    s = t - TH[3]
    if s < 0: hid(SP, True)
    else:
        hid(SP, False); drop = 0.45; zr = GR + SPR * 1.15
        if s < drop: p_ = Vector((PX[3], SY - 0.15, ZC - 0.1 + 0.05 * math.sin(s * 30))); sc = 0.4 + 0.6 * hsm(s / 0.15)
        else:
            q = s - drop; z_ = bounce_z(ZC - 0.1, zr, q, k=0.3); p_ = Vector((PX[3] + 0.0, SY - 0.15 - 0.45 * min(1, q / 0.5), z_)); sc = 1.0
        SP.location = p_; SP.scale = (sc, sc, sc); SP.rotation_euler = (0, 0.4 * (1 - min(1, max(0, s - drop) / 0.6)) * math.sin(s * 9), 0.15 * math.sin(s * 3) * (1 - min(1, max(0, s - drop) / 0.6)))
    # ---- stick + right hand swing
    stick.location = handR.matrix_world.translation if False else Vector((0, 0, 0)); hid(stick, t < 4.45)
    d_rest = Vector((0.25, 0.0, 1.0)).normalized(); hand = None; dirv = d_rest
    for i in range(4):
        for h in HITS[i]:
            u = (t - (h - 0.5)) / 0.5
            if 0 <= u <= 1: hand, dirv = aim(i, u)
            elif 0 < t - h <= 0.7:
                w = hsm((t - h) / 0.7); p0, d0 = aim(i, 1.0); rest = Vector((BX[i] + 0.6 * 1.3, 0.95 - 0.45 * 1.5 * 0.0, GR + 1.456 + 0.04 * 1.3)); hand = p0.lerp(rest, w); dirv = d0.lerp(d_rest, w).normalized()
    HV['hand'] = hand
    arm_len()
    hp = handR.matrix_world.translation.copy(); stick.location = hp - dirv * 0.2; stick.rotation_quaternion = dirv.to_track_quat('X', 'Z')
    # ---- camera
    k0 = 0
    for k in range(len(CAMK) - 1):
        if t >= CAMK[k][0]: k0 = k
    a, b = CAMK[k0], CAMK[min(k0 + 1, len(CAMK) - 1)]; u = hsm((t - a[0]) / max(1e-6, b[0] - a[0])) if b is not a else 0.0
    cam.location = Vector(a[1]).lerp(Vector(b[1]), u); ft_.location = Vector(a[2]).lerp(Vector(b[2]), u); cd.dof.aperture_fstop = 7.0
    for i, s_ in enumerate(STAGES):
        on_ = SEG[i][0] <= t < SEG[i][1] or (i == 3 and t >= END)
        hud.objects['T' + s_].hide_render = on_; GOLD_T[s_].hide_render = not on_
        pr_ = (t - SEG[i][0]) / (SEG[i][1] - SEG[i][0]) if on_ and t < END else (1.0 if on_ else 0.0)
        fo_ = hud.objects['Fill%d' % i]; fo_.scale.x = max(0.001, min(1.0, 1.0 if t >= SEG[i][1] else pr_)); fo_.hide_render = not (on_ or t >= SEG[i][1])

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
