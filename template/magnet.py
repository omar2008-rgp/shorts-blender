"""Magnet: $1 vs $100 vs $10,000. 650 frames, 30 fps, 21.67 s. No VO, sound-led. Depends on studio.py, character_v3.py."""
import bpy, sys, os, math, json, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 649]); ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920]); ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--t', type=float, default=-1); ap.add_argument('--device', default='CPU'); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--save-blend', default=''); ap.add_argument('--no-hud', action='store_true'); ap.add_argument('--hud-only', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res; S.A.device = A.device
FPS = 30; T0 = 5.5; STAGES = ['$1','$100','$10,000']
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
GR = -1.4
TOTAL = 21.67
TABLE = bpy.data.objects['Table']; TZ0 = TABLE.location.z
def mt(n, c, r=0.3, m=0.0): return S.mat(n, c, r, metal=m, coat=0.3, coat_rough=0.1)
REDM = mt('MagRed', (0.75, 0.06, 0.05), 0.28); SILM = mt('MagSilver', (0.82, 0.84, 0.88), 0.2, 1.0); GOLDC = mt('Coin', (0.95, 0.65, 0.12), 0.25, 1.0); DARK = mt('Cable', (0.05, 0.05, 0.06), 0.5)
def root(n):
    r = bpy.data.objects.new(n, None); bpy.context.collection.objects.link(r); return r
def ob(n, m, sz, lc, par, b=0.03):
    o = cube(n, m, b); o.scale = sz; o.location = lc; o.parent = par; return o
def magnet(n, s):
    r = root(n)
    ob(n + 'Br', REDM, (0.1, 0.39, 0.09), (0.35, 0, 0), r); ob(n + 'A1', REDM, (0.25, 0.09, 0.09), (0.1, 0.3, 0), r); ob(n + 'A2', REDM, (0.25, 0.09, 0.09), (0.1, -0.3, 0), r)
    ob(n + 'T1', SILM, (0.1, 0.09, 0.095), (-0.25, 0.3, 0), r, 0.015); ob(n + 'T2', SILM, (0.1, 0.09, 0.095), (-0.25, -0.3, 0), r, 0.015)
    r.scale = (s,) * 3; return r
TIPX = 0.35
M1 = magnet('M1', 0.8); M2 = magnet('M2', 1.1); M3 = magnet('M3', 1.7)
CABLE = cube('Cable', DARK, 0.01); CABLE.scale = (0.03, 0.03, 4.0)
def cyl(n, m, r, h, loc):
    bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=r, depth=h, location=loc); o = bpy.context.active_object; o.name = n; o.data.materials.append(m); S.smooth(o); return o
COIN = cyl('Coin', GOLDC, 0.27, 0.05, (0, 0, 0))
SP = root('Spoon'); bw = sph('SpoonBowl', SILM, 0.13, 16); bw.scale = (1.0, 0.7, 0.2); bw.parent = SP; bw.location = (0.0, 0, 0)
hd = cube('SpoonHandle', SILM, 0.01); hd.scale = (0.2, 0.025, 0.012); hd.parent = SP; hd.location = (0.3, 0, 0); SP.scale = (1.8,) * 3
SC1 = root('Screw1'); SC2 = root('Screw2'); SC1.scale = SC2.scale = (1.8,) * 3
for r_ in (SC1, SC2):
    sh = cyl(r_.name + 'S', SILM, 0.025, 0.22, (0, 0, 0)); sh.rotation_euler = (0, math.radians(90), 0); sh.parent = r_
    hh = cyl(r_.name + 'H', SILM, 0.05, 0.03, (0, 0, 0)); hh.rotation_euler = (0, math.radians(90), 0); hh.location = (0.12, 0, 0); hh.parent = r_
def hide(o, v):
    o.hide_render = v
    for c in o.children: hide(c, v)
for o in (M3, CABLE): hide(o, True)
cd = bpy.data.cameras.new('Cam'); cd.sensor_fit = 'HORIZONTAL'; cd.lens = 42; cd.dof.use_dof = False
cam = bpy.data.objects.new('Camera', cd); bpy.context.collection.objects.link(cam)
focus = root('Focus'); tc = cam.constraints.new('TRACK_TO'); tc.target = focus; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'; scene.camera = cam
cam.location = (0.0, -6.2, 1.5); focus.location = (0.0, 0.0, -0.05)
S.setup_render(scene, A.res, A.samples)
hud = S.build_hud_scene(A.res, STAGES, 1, 'A'); S.composite(scene, hud)
for i, label in enumerate(STAGES):
    ho = hud.objects['T' + label]; ho.data.size = [.65, .55, .45][i]; ho.data.space_character = 1.0
scene.cycles.seed = 17; scene.cycles.use_animated_seed = False
sm = lambda x: x * x * (3 - 2 * x)
def ea(t, a, b): return sm(max(0.0, min(1.0, (t - a) / (b - a))))
def L(a, b, u): return a + (b - a) * u
def V(*p): return Vector(p)
ZT = GR
def place_mag(m, tip, dirx, s, lift=0.1, zrot=None):
    # tip position of the poles, pointing along dirx (+1 or -1 on x)
    m.rotation_euler = (0, 0, math.pi if dirx > 0 else 0)
    m.location = V(tip.x - dirx * TIPX * s, tip.y, ZT + 0.095 * s + lift)
# coin / items state
CX0 = V(0.0, -0.4, ZT + 0.025)
def arc(a, b, u, h): return V(L(a.x, b.x, u), L(a.y, b.y, u), L(a.z, b.z, u) + h * 4 * u * (1 - u))
def tipc(m_tip, dirx, off=0.2): return V(m_tip.x + dirx * off, m_tip.y, ZT + 0.1)
def set_state(t):
    rise = 0.0
    stage = -1 if t < 1.5 else 0 if t < 6.2 else 1 if t < 10.4 else 2
    # ---- $1 magnet (M1), points +x
    s1 = 0.8
    if t < 2.5: tip = V(L(-1.25, -0.45, ea(t, 1.5, 2.5)), L(-1.6, -0.52, ea(t, 1.5, 2.5)), 0)
    elif t < 3.3: tip = V(-0.45, -0.52, 0)
    elif t < 4.5: u = ea(t, 3.3, 4.5); tip = V(L(-0.45, -1.25, u), L(-0.52, -1.6, u), 0)
    else: tip = V(-1.25, -1.6, 0)
    place_mag(M1, tip, 1, s1)
    coin = CX0.copy()
    if 2.5 <= t < 4.7: coin = tipc(tip, 1, 0.3)
    elif 4.7 <= t < 5.2: coin = arc(tipc(V(-1.25, -1.6, 0), 1, 0.3), CX0, ea(t, 4.7, 5.2), 0.5)
    elif t >= 5.2: coin = CX0.copy()
    # ---- $100 magnet (M2), points -x
    sp = V(0.5, 0.6, ZT + 0.025); sc1 = V(1.3, 0.3, ZT + 0.03); sc2 = V(-0.55, 0.7, ZT + 0.03); sp_r = 0.3; sc1_r = 0.9; sc2_r = 2.2
    if t < 7.4: tip2 = V(L(1.05, 0.78, ea(t, 6.3, 7.4)), L(-1.6, -0.8, ea(t, 6.3, 7.4)), 0)
    elif t < 9.4: tip2 = V(0.78, -0.8, 0)
    else: u = ea(t, 9.4, 10.2); tip2 = V(L(0.78, 3.8, u), L(-0.8, -1.6, u), 0)
    place_mag(M2, tip2, -1, 1.1)
    if 6.3 <= t:
        if t < 9.4:
            # pulled toward the tip, arriving one after another
            def pull(p0, t0, t1, off, jit):
                u = ea(t, t0, t1); tgt = V(tip2.x - 0.19 * 0 - off, tip2.y + jit, ZT + 0.03)
                return V(L(p0.x, tgt.x, u), L(p0.y, tgt.y, u), p0.z)
            if t >= 6.9: coin = pull(CX0, 6.9, 7.4, 0.3, 0.0)
            sp = pull(sp, 7.0, 7.6, 0.5, 0.2); sc1 = pull(sc1, 7.2, 7.8, 0.35, -0.22); sc2 = pull(sc2, 7.3, 8.1, 0.4, 0.1)
        else:
            # drop where the magnet let go
            u = ea(t, 9.3, 9.8)
            ends = (V(0.95, -0.45, ZT + 0.025), V(1.0, 0.0, ZT + 0.025), V(1.55, -0.5, ZT + 0.03), V(0.7, 0.25, ZT + 0.03))
            def pk(a_, b_): return a_  # placeholder
            c0 = V(tip2.x - 0.2 if False else 0.58, -0.8, ZT + 0.025); s0 = V(0.48, -0.68, ZT + 0.025); a0 = V(0.56, -0.92, ZT + 0.03); b0 = V(0.53, -0.8, ZT + 0.03)
            coin = arc(c0, ends[0], u, 0.25); sp = arc(s0, ends[1], u, 0.2); sc1 = arc(a0, ends[2], u, 0.3); sc2 = arc(b0, ends[3], u, 0.15)
    # ---- $10,000 magnet (M3) hangs from above, points down
    hide(M3, t < 10.5); CABLE.hide_render = t < 10.5
    tipz = L(5.5, ZT + 1.0, ea(t, 10.6, 11.7)); mx = 0.6
    if t > 11.7: tipz = ZT + 1.0 + 0.0   # then the table rises into it (rise below)
    M3.rotation_euler = (0, -math.pi / 2, 0)
    # tip should be below root: local -x tip maps to +z for rotation y=+90, so use -90 -> tip down needs root above the tip
    M3.location = V(mx, -0.2, tipz + TIPX * 1.7); CABLE.location = V(mx, -0.2, tipz + TIPX * 1.7 + 4.0 + 0.2)
    if t >= 11.7:
        rise = 0.9 * ea(t, 13.7, 16.0) if t < 16.0 else 0.9
    # stuck items under the poles
    if t >= 11.6:
        u = ea(t, 11.6, 11.95); hang = tipz - 0.2
        tz = hang
        tgtc = V(mx - 0.1, -0.2, tz); tgts = V(mx + 0.05, -0.2, tz - 0.08); tgta = V(mx + 0.3, -0.28, tz); tgtb = V(mx - 0.38, -0.12, tz - 0.04)
        coin = arc(ends[0], tgtc, u, 0.2) if t < 16.0 else coin
        sp = arc(ends[1], tgts, u, 0.2); sc1 = arc(ends[2], tgta, u, 0.2); sc2 = arc(ends[3], tgtb, u, 0.2)
        if t >= 16.0: sp, sc1, sc2 = tgts, tgta, tgtb
        for p in (tgtc,): pass
        if t >= 16.0:
            # after the clunk the coin drops onto the lifted table and rolls out to the right
            fz = ZT + rise + 0.025
            fall = ea(t, 16.05, 16.35); roll = ea(t, 16.4, 19.2)
            coin = V(L(tgtc.x, tgtc.x + 0.2, fall) + 3.6 * roll, -0.2 - 0.3 * roll, L(tgtc.z, fz, fall * fall))
    # ---- apply
    COIN.location = coin; COIN.rotation_euler = (0, 0, 0)
    if t >= 16.4: COIN.rotation_euler = (0, 0, 0)
    SP.location = sp; SP.rotation_euler = (0, 0, sp_r if t < 11.6 else 0.3)
    SC1.location = sc1; SC1.rotation_euler = (0, 0, sc1_r); SC2.location = sc2; SC2.rotation_euler = (0, 0, sc2_r)
    # table + character rise together
    TABLE.location.z = TZ0 + rise
    body.scale = (1.0,) * 3; body.rotation_euler = (0, 0, 0); body.location = (-1.55, 1.1, GR + 1.12 + rise)
    ex = 'focus' if t < 7.5 else 'shock' if t < 9.5 else 'focus' if t < 12.3 else 'blank' if t < 15.5 else 'shock' if t < 16.6 else 'confused' if t < 19.5 else 'blank'
    if t < 2.9: ex = 'focus'
    face_apply(*EXPR[ex]); HV.update(grip=0.0, raise_=0.0, hand=None); arm_len()
    if t >= 14.0:    # a small shake of the whole stack at the clunk
        sh = 0.04 * math.exp(-(t - 16.0) * 7) * math.sin(t * 90) if t >= 16.0 else 0.0
        M3.location.x += sh
    for i, label in enumerate(STAGES):
        ho = hud.objects['T' + label]; ho.hide_render = False
        ho.data.materials[0].node_tree.nodes.get('Emission').inputs['Color'].default_value = (1, .56, .03, 1) if i == stage else (1, 1, 1, 1)
        hud.objects['Fill%d' % i].hide_render = True
    for o in hud.objects:
        if o.name.startswith('Rule'): o.hide_render = True
    # keep cable above the magnet
    CABLE.rotation_euler = (0, 0, 0)

if A.no_hud:
    for n_ in scene.node_tree.nodes:
        if n_.bl_idname == 'CompositorNodeAlphaOver': n_.inputs[0].default_value = 0.0
if A.t >= 0:
    set_state(A.t); scene.render.filepath = A.out_dir.rstrip('/') + '/t_%06.2f.png' % A.t; bpy.ops.render.render(write_still=True, scene=scene.name); sys.exit()
def on_frame(scn, *a): set_state(scn.frame_current / FPS)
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
