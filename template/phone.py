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
ap.add_argument('--frames', type=int, nargs=2, default=[0, 761]); ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920]); ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--device', default='CPU'); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--save-blend', default=''); ap.add_argument('--no-hud', action='store_true'); ap.add_argument('--hud-only', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res; S.A.device = A.device
FPS = 30; T0 = 5.5; STAGES = ['1 m', '10 m', '100 m', '1000 m']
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

import random
rnd = random.Random(5)
GR = -1.4; SY = -0.35
VA = [0.0, 2.3, 4.8, 7.4]; VLN = [2.3, 2.5, 2.6, 2.79]; GAP = 2.3; P = [5.0]
for k in range(3): P.append(P[-1] + VLN[k] + GAP)
def fmap(src):
    k = max(j for j in range(4) if src >= VA[j] - 0.01); return P[k] + src - VA[k]
LT = [fmap(1.31), fmap(3.89), fmap(6.67), fmap(9.19)]; DUR = [0.45, 1.15, 1.5, 1.5]; REL = [LT[k] - DUR[k] for k in range(4)]
END = P[3] + 2.62; TOTAL = END + 3.3
LX = [-0.45, 0.2, 0.85, 1.5]; FH = [0.6, 1.7, 2.8, 3.8]; PH = 1.0
def emat(name, col, strength, rough=0.3):
    m = S.mat(name, col, rough); b = m.node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = strength; return m
TAGM = S.mat('TagPlate', (0.03, 0.03, 0.035), 0.35); LBLM = emat('TagWhite', (1, 1, 1), 1.0)
fnt = bpy.data.fonts.load(os.path.join(HERE, 'fonts', 'NotoSans-Bold.ttf'))
# ruler with a tag at each drop height
POLE = S.mat('Pole', (0.8, 0.8, 0.85), 0.4, metal=0.6); RX = 3.35
POLE = emat('PoleE', (1.0, 0.82, 0.2), 1.2, 0.4); bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.07, depth=5.2, location=(RX, SY, GR + 2.6)); bpy.context.active_object.data.materials.append(POLE)
for k in range(4):
    w = 1.0 if k < 3 else 1.2
    sg_ = bpy.data.objects.new('RTag%d' % k, None); bpy.context.collection.objects.link(sg_); sg_.location = (RX - 0.1 - w / 2, SY - 0.1, GR + FH[k] + 0.5)
    w = 1.0 if k < 3 else 1.2
    pl = cube('RPlate%d' % k, TAGM, 0.02); pl.scale = (w / 2, 0.025, 0.2); pl.parent = sg_
    cu = bpy.data.curves.new('RT%d' % k, 'FONT'); cu.body = STAGES[k]; cu.font = fnt; cu.size = 0.3; cu.extrude = 0.006; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    tg_ = bpy.data.objects.new('RT%d' % k, cu); bpy.context.collection.objects.link(tg_); tg_.data.materials.append(LBLM); tg_.parent = sg_; tg_.location = (0, -0.03, 0); tg_.rotation_euler = (math.pi / 2, 0, 0)
    tk = cube('Tick%d' % k, POLE, 0.01); tk.scale = (0.22, 0.04, 0.04); tk.location = (RX, SY - 0.05, GR + FH[k] + 0.5)
GUIDE = []
for k in range(4):
    g_ = cube('Guide%d' % k, emat('GuideM%d' % k, (1.0, 0.82, 0.2), 1.5), 0.001); g_.scale = (1.0, 0.012, 0.012); g_.location = ((LX[k] + RX) / 2, SY - 0.05, GR + FH[k] + 0.5); g_.scale = (abs(RX - LX[k]) / 2, 0.012, 0.012); g_.hide_render = True; GUIDE.append(g_)
# phones
PBODY = S.mat('PhoneBody', (0.015, 0.015, 0.02), 0.25, coat=0.3, coat_rough=0.1)
PH_ = []; SCR = []
def build_phone(k):
    root = bpy.data.objects.new('Phone%d' % k, None); bpy.context.collection.objects.link(root)
    b = cube('PB%d' % k, PBODY, 0.03); b.scale = (0.25, 0.04, 0.5); b.location = (0, 0, 0.5); b.parent = root
    sm_ = emat('Scr%d' % k, (0.05, 0.22, 0.6), 0.5, 0.75); sc = cube('PS%d' % k, sm_, 0.01); sc.scale = (0.21, 0.004, 0.45); sc.location = (0, -0.04, 0.5); sc.parent = root
    ic = [(0.95, 0.35, 0.3), (0.3, 0.8, 0.4), (1.0, 0.8, 0.2), (0.6, 0.4, 0.95), (0.3, 0.75, 0.95), (0.95, 0.5, 0.15), (0.9, 0.9, 0.95), (0.4, 0.9, 0.8), (0.95, 0.4, 0.7)]
    for q in range(9):
        o = cube('Ic%d_%d' % (k, q), emat('IcM%d_%d' % (k, q), ic[q], 1.2), 0.012); o.scale = (0.045, 0.004, 0.045); o.location = (-0.12 + 0.12 * (q % 3), -0.048, 0.66 - 0.13 * (q // 3)); o.parent = root
    for q in range(3):
        o = cube('Dk%d_%d' % (k, q), emat('DkM%d_%d' % (k, q), ic[(q * 3 + 1) % 9], 1.2), 0.012); o.scale = (0.045, 0.004, 0.045); o.location = (-0.12 + 0.12 * q, -0.048, 0.2); o.parent = root
    o = cube('Notch%d' % k, PBODY, 0.01); o.scale = (0.06, 0.005, 0.014); o.location = (0, -0.046, 0.955); o.parent = root
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.045, depth=0.01); cm = bpy.context.active_object; cm.data.materials.append(PBODY); cm.rotation_euler = (math.pi / 2, 0, 0); cm.location = (0, 0.045, 0.85); cm.parent = root
    return root, sm_
for k in range(4):
    r_, m_ = build_phone(k); PH_.append(r_); SCR.append(m_)
WHITE = emat('ScratchW', (1, 1, 1), 2.0)
def line(name, par, ln, loc, ang, th=0.007):
    o = cube(name, WHITE, 0.001); o.scale = (ln / 2, 0.003, th); o.location = loc; o.rotation_euler = (0, ang, 0); o.parent = par; o.hide_render = True; return o
SCRATCH = [line('Scratch', PH_[0], 0.34, (0.03, -0.056, 0.62), 0.75)]
CRACK = []
for kk in range(8):
    a = kk * math.pi / 4 + 0.3; ln = 0.16 + 0.12 * (kk % 3)
    CRACK.append(line('Crack%d' % kk, PH_[1], ln, (0.06 + math.cos(a) * ln / 2, -0.056, 0.55 + math.sin(a) * ln / 2), -a, 0.005))
CRACK.append(line('CrackR', PH_[1], 0.12, (0.06 + 0.2, -0.056, 0.55 + 0.14), 0.6, 0.004))
BANNER = cube('Banner', emat('BannerM', (0.95, 0.97, 1.0), 2.5), 0.01); BANNER.scale = (0.19, 0.004, 0.05); BANNER.location = (0, -0.06, 0.85); BANNER.parent = PH_[3]; BANNER.hide_render = True
BICON = cube('BIcon', emat('BIconM', (0.1, 0.8, 0.3), 2.5), 0.01); BICON.scale = (0.035, 0.005, 0.035); BICON.location = (-0.14, -0.064, 0.85); BICON.parent = PH_[3]; BICON.hide_render = True
# shards for the smashed phone
GL = S.mat('Glass', (0.7, 0.85, 0.95), 0.1, coat=0.5)
SH = []
for kk in range(18):
    o = cube('Sh%d' % kk, PBODY if kk % 3 else GL, 0.004); sz = rnd.uniform(0.05, 0.14); o.scale = (sz, sz * 0.2, sz * rnd.uniform(0.4, 0.9)); a = rnd.uniform(0, 2 * math.pi); sp = rnd.uniform(0.8, 2.6)
    SH.append((o, Vector((math.cos(a) * sp, rnd.uniform(-0.5, 0.5), rnd.uniform(1.0, 3.2))), Vector((rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1))) * 7, sz)); o.hide_render = True
def hm(c, a, s=1.0):
    m = bpy.data.materials.new('hm'); m.use_nodes = True; n = m.node_tree.nodes
    for x in list(n): n.remove(x)
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*c, 1); e.inputs['Strength'].default_value = s
    t = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = a; o = n.new('ShaderNodeOutputMaterial')
    m.node_tree.links.new(t.outputs[0], mx.inputs[1]); m.node_tree.links.new(e.outputs[0], mx.inputs[2]); m.node_tree.links.new(mx.outputs[0], o.inputs[0]); return m
DUSTM = hm((0.85, 0.8, 0.7), 0.16, 0.9); DUST = []
for k in range(4):
    row = []
    for j in range(5):
        d_ = sph('Dust%d_%d' % (k, j), DUSTM, 0.14, 12); d_.hide_render = True; row.append((d_, Vector((rnd.uniform(-0.45, 0.45), rnd.uniform(-0.3, 0.1), rnd.uniform(0.0, 0.35)))))
    DUST.append(row)
# drone: body, 4 rotors
DB = S.mat('DroneBody', (0.85, 0.85, 0.88), 0.35, coat=0.2); DR = S.mat('DroneRot', (0.1, 0.1, 0.12), 0.4)
DRONES = []
for k in range(4):
    root = bpy.data.objects.new('Drone%d' % k, None); bpy.context.collection.objects.link(root)
    b = cube('DBody%d' % k, DB, 0.03); b.scale = (0.3, 0.2, 0.05); b.parent = root
    for sx in (-1, 1):
        for sy in (-1, 1):
            arm = cube('DArm%d' % k, DB, 0.01); arm.scale = (0.14, 0.02, 0.012); arm.location = (sx * 0.38, sy * 0.12, 0.04); arm.parent = root
            bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=0.17, depth=0.012); rt = bpy.context.active_object; rt.data.materials.append(DR); rt.location = (sx * 0.52, sy * 0.12, 0.08); rt.parent = root
    DRONES.append(root)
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
for o_ in bpy.data.objects:
    if o_.name == 'Table': o_.scale.y *= 0.62; print('TABLE', tuple(o_.dimensions), tuple(o_.location))
for s_ in STAGES:
    o_ = hud.objects['T' + s_]; o_.data.space_character = 1.0; o_.data.size = 0.74
GOLD_T = {}
for s_ in STAGES:
    o_ = hud.objects['T' + s_]; g_ = o_.copy(); g_.data = o_.data.copy(); g_.name = 'G' + s_
    g_.data.materials.clear(); g_.data.materials.append(GOLDM); hud.collection.objects.link(g_); GOLD_T[s_] = g_; o_.data.materials[0] = DIM

SEG = [(P[k] - 0.3, (P[k + 1] - 0.3) if k < 3 else END) for k in range(4)]
CAMK = [(0.0, (0.9, -8.4, -1.0), (0.9, 0.0, 0.9)), (5.0, (0.9, -7.4, -1.0), (0.9, 0.0, 0.85)), (LT[3] - 0.5, (0.9, -7.4, -0.3), (0.9, 0.0, 0.85)), (LT[3] + 1.5, (1.0, -7.1, -1.0), (1.0, 0.0, 0.85)), (TOTAL, (1.0, -7.0, -1.0), (1.0, 0.0, 0.85))]
EXPR_T = [(0, 'focus'), (LT[0] + 0.2, 'blank'), (LT[1] + 0.1, 'shock'), (LT[2] + 0.1, 'shock'), (LT[3] + 0.2, 'awe')]
def hid(o, f): o.hide_render = f
def hide_tree(o, f):
    o.hide_render = f
    for c in o.children: hide_tree(c, f)
def drop_z(k, u): return (GR + FH[k] - 0.1) - ((GR + FH[k] - 0.1) - GR) * u * u
def set_state(t):
    # character
    body.scale = (1.08, 1.08, 1.08); hop = 0.0
    for k in (1, 2):
        s = t - LT[k]
        if 0 <= s < 0.4: hop = max(hop, 0.12 * math.sin(math.pi * s / 0.4))
    body.location = (-0.1 + 0.02 * math.sin(t * 1.3), 0.9, GR + 1.29 + hop); body.rotation_euler = (0, 0, 0.04 * math.sin(t * 0.9))
    ex = EXPR_T[0][1]
    for tt, nm in EXPR_T:
        if t >= tt: ex = nm
    face_apply(*EXPR[ex])
    HV['raise_'] = 0.15 * hsm((t - LT[1] - 0.1) / 0.4) + 0.2 * hsm((t - LT[2] - 0.1) / 0.4) + 0.25 * hsm((t - LT[3] - 0.2) / 0.5); HV['grip'] = 0.0; HV['hand'] = None
    arm_len()
    for k in range(4):
        s = t - LT[k]; root = PH_[k]; root.scale = (1.15, 1.15, 1.15); vis = t >= REL[k] - 1.0
        hide_tree(DRONES[k], not (REL[k] - 1.0 <= t < REL[k] + 0.8)); hid(GUIDE[k], not (REL[k] - 0.9 <= t < REL[k] + 0.1)); hide_tree(root, not vis)
        if k == 2 and s >= 0: hide_tree(root, True)
        # drone path
        z0 = GR + FH[k] - 0.1 + PH + 0.35
        if t < REL[k]: dz = z0 + 3.0 * (1 - hsm((t - (REL[k] - 1.0)) / 0.8))
        else: dz = z0 + 1.6 * hsm((t - REL[k] - 0.1) / 0.7)
        DRONES[k].location = (LX[k], SY, dz); DRONES[k].rotation_euler = (0, 0.05 * math.sin(t * 6), 0)
        if k == 0: DRONES[k].scale = (0.9, 0.9, 0.9)
        # phone path
        if t < REL[k]:
            root.location = (LX[k], SY, z0 - PH - 0.35 + 3.0 * (1 - hsm((t - (REL[k] - 1.0)) / 0.8))); root.rotation_euler = (0, 0, 0)
        elif s < 0:
            u = (t - REL[k]) / DUR[k]; root.location = (LX[k], SY, drop_z(k, u)); root.rotation_euler = (-0.75 * u ** 3, 0.12 * math.sin(u * 5), 0)
        else:
            z = GR
            if k == 3 and s < 0.5: z = GR + 0.45 * 4 * (s / 0.5) * (1 - s / 0.5)
            root.location = (LX[k], SY, z); root.rotation_euler = (-0.75, 0, 0)
        # screens
        SCR[k].node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = (0.5 if k < 3 else (0.5 + 1.4 * hsm((t - LT[3] - 0.15) / 0.3)))
    for o in SCRATCH: hid(o, t < LT[0] + 0.05)
    for o in CRACK: hid(o, t < LT[1] + 0.02)
    hid(BANNER, t < LT[3] + 0.5); hid(BICON, t < LT[3] + 0.5)
    # smash shards at 100 m
    s = t - LT[2]
    for (o, v, spin, sz) in SH:
        if s < 0: o.hide_render = True; continue
        o.hide_render = False; pz = GR + 0.3 + v.z * s - 0.5 * 9.0 * s * s; z_ = max(GR + sz * 0.2, pz); fl = pz > GR + sz * 0.2
        o.location = Vector((LX[2] + v.x * min(s, 1.2 if fl else 1.2), SY + v.y * min(s, 1.0), z_)); o.rotation_euler = (spin.x * min(s, 0.9), spin.y * min(s, 0.9), spin.z * min(s, 0.9))
    # dust at each landing
    for k in range(4):
        for (d_, vv) in DUST[k]:
            s = t - LT[k]
            if s < 0 or s > 0.9: d_.hide_render = True; continue
            d_.hide_render = False; u = s / 0.9; d_.location = Vector((LX[k] + vv.x * u * 1.4, SY + vv.y, GR + 0.08 + vv.z * u)); q = (0.25 + 0.9 * math.sin(math.pi * min(1.0, u))) * (1.5 if k == 2 else 1.0); d_.scale = (q, q, q)
    # camera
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
