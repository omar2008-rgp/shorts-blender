"""The Perfect Stack. 600 frames, 30 fps, 20 s. No VO, sound-led. Depends on studio.py, character_v3.py."""
import bpy, sys, os, math, json, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 599]); ap.add_argument('--out-dir', default='//out/frames')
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
TOTAL = 20.0
def mt(n, c, r=0.3): return S.mat(n, c, r, coat=0.35, coat_rough=0.1)
TRAYM = mt('Tray', (0.12, 0.13, 0.16), 0.45); TRAYIN = mt('TrayIn', (0.03, 0.03, 0.04), 0.7)
COLS = [(0.85, 0.12, 0.1), (0.95, 0.75, 0.1), (0.15, 0.65, 0.22), (0.15, 0.35, 0.9)]
BM = [mt('Blk%d' % i, c, 0.3) for i, c in enumerate(COLS)]
def root(n):
    r = bpy.data.objects.new(n, None); bpy.context.collection.objects.link(r); return r
def ob(n, m, sz, lc, par=None, b=0.03):
    o = cube(n, m, b); o.scale = sz; o.location = lc
    if par: o.parent = par
    return o
SX, SY = 0.9, -0.3
tray = root('TrayRoot'); tray.location = (SX, SY, GR)
ob('TrayBase', TRAYM, (1.05, 1.05, 0.04), (0, 0, 0.04), tray); ob('TrayIn', TRAYIN, (0.95, 0.95, 0.01), (0, 0, 0.085), tray, 0.005)
for nm, sz, lc in (('Tf', (1.05, 0.07, 0.12), (0, -1.0, 0.13)), ('Tb', (1.05, 0.07, 0.12), (0, 1.0, 0.13)), ('Tl', (0.07, 0.95, 0.12), (-1.0, 0, 0.13)), ('Tr', (0.07, 0.95, 0.12), (1.0, 0, 0.13))):
    ob(nm, TRAYM, sz, lc, tray)
HT = 0.42
SZ = [0.78, 0.62, 0.46, 0.3]
BL = []
for i in range(4):
    r = root('Block%d' % i); ob('BlockB%d' % i, BM[i], (SZ[i], SZ[i], HT / 2), (0, 0, HT / 2), r, 0.05); BL.append(r)
# mini stack that pops up at the end
MINI = []
for i in range(4):
    r = root('Mini%d' % i); ob('MiniB%d' % i, BM[i], (SZ[i] * 0.3, SZ[i] * 0.3, 0.055), (0, 0, 0.055), r, 0.015); MINI.append(r)
def hide(o, v):
    o.hide_render = v
    for c in o.children: hide(c, v)
cd = bpy.data.cameras.new('Cam'); cd.sensor_fit = 'HORIZONTAL'; cd.lens = 42; cd.dof.use_dof = False
cam = bpy.data.objects.new('Camera', cd); bpy.context.collection.objects.link(cam)
focus = root('Focus'); tc = cam.constraints.new('TRACK_TO'); tc.target = focus; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'; scene.camera = cam
cam.location = (0.0, -6.2, 1.5); focus.location = (0.0, 0.0, -0.05)
S.setup_render(scene, A.res, A.samples)
STG = ['1', '2', '3', '4']
hud = S.build_hud_scene(A.res, ['$1'], 1, 'A'); S.composite(scene, hud)
for o in hud.objects:
    if o.type not in ('CAMERA', 'LIGHT'): o.hide_render = True
scene.cycles.seed = 17; scene.cycles.use_animated_seed = False
sm = lambda x: x * x * (3 - 2 * x)
def ea(t, a, b): return sm(max(0.0, min(1.0, (t - a) / (b - a))))
def L(a, b, u): return a + (b - a) * u
def V(*p): return Vector(p)
ZB = GR + 0.09
# drop schedule: (start, end, rest index)
DROP = [(2.0, 2.4), (3.8, 4.15), (5.2, 5.5)]
def blk_z(i): return ZB + HT * i
def set_state(t):
    squash = 1.0
    for i in range(4):
        hide(BL[i], False)
        z = blk_z(i); rot = 0.0
        if i < 3:
            a, b = DROP[i]
            if t < a: z = 7.0 - i * 0.2
            elif t < b: u = (t - a) / (b - a); z = L(7.0 - i * 0.2, blk_z(i), u * u)
            elif t < b + 0.15: z = blk_z(i) + 0.05 * math.sin((t - b) / 0.15 * math.pi) * 0.0
        else:
            z = L(7.0, blk_z(3) + 0.16, ea(t, 7.0, 9.5)) if t < 11.6 else blk_z(3) + 0.16
            if 9.5 <= t < 11.5: rot = 0.07 * math.sin((t - 9.5) * 9) * math.exp(-(t - 9.5) * 0.9)
        BL[i].location = (SX, SY, z); BL[i].rotation_euler = (rot * 0.5, rot, 0)
        BL[i].scale = (1, 1, 1)
    # squash the stack into the tray
    if t >= 11.5:
        push = 0.0
        if 11.5 <= t < 12.1: push = math.sin((t - 11.5) / 0.6 * math.pi) * 0.04
        if 12.6 <= t < 13.1: push = math.sin((t - 12.6) / 0.5 * math.pi) * 0.06
        sk = ea(t, 13.1, 14.1)
        for i in range(4):
            top = blk_z(3) + 0.16
            f = 1.0 - 0.97 * sk
            BL[i].scale = (1 + 0.15 * sk * (1 - sk) * 4, 1 + 0.15 * sk * (1 - sk) * 4, f)
            BL[i].location = (SX, SY, ZB + (blk_z(i) - ZB) * f - 0.0 + (L(0.16, 0.0, sk) if i == 3 else 0.0) * f - push * (1 if i == 3 else 0))
        if t >= 14.2:
            for i in range(4): hide(BL[i], True)
    # tiny stack pops up
    for i in range(4): hide(MINI[i], t < 14.4)
    if t >= 14.4:
        u = t - 14.4; pop = ea(t, 14.4, 14.65); settle = 1.0 + 0.2 * math.exp(-u * 8) * math.sin(u * 28)
        for i in range(4):
            MINI[i].location = (SX, SY, ZB + 0.11 * i * 1.0 * 0 + 0.11 * i + 0.5 * (1 - pop) * 0 - 0.4 * (1 - pop) * 1.0 + 0.4 * (1 - pop) * 0)
            MINI[i].scale = (1, 1, settle * pop + 0.001)
    # character
    body.scale = (0.95,) * 3; body.rotation_euler = (0, 0, 0); body.location = (-0.8, 0.5, GR + 1.065)
    ex = 'focus' if t < 9.5 else 'confused' if t < 11.4 else 'shock' if t < 13.1 else 'blank' if t < 14.4 else 'smile'
    face_apply(*EXPR[ex]) if ex != 'smile' else face_apply(*EXPR['focus'], mouth='smile')
    hand = None
    bpy.context.view_layer.update()
    sh = body.matrix_world @ Vector((0.88, 0, 1.2))
    if 11.3 <= t < 13.3:
        h = 0.0
        if t < 12.2: h = math.sin(min(1, (t - 11.3) / 0.9) * math.pi)
        elif t < 12.5: h = 0.0
        elif t < 13.3: h = math.sin((t - 12.5) / 0.8 * math.pi)
        top = V(SX - 0.1, SY, blk_z(3) + HT + 0.16 - (0.6 * ea(t, 13.1, 14.1)) + 0.0)
        hand = top + V(0, 0.05, 0.14 * (1 - h) - 0.02)
    HV.update(grip=0.0, raise_=0.0, hand=hand); arm_len()
    if t >= 14.6: headrig.rotation_euler = (0.25 * math.sin(min(1, (t - 14.6) / 0.6) * math.pi) * (1 if t < 15.4 else 0), 0, 0)
    else: headrig.rotation_euler = (0, 0, 0)

if A.no_hud:
    pass
if A.t >= 0:
    set_state(A.t); scene.render.filepath = A.out_dir.rstrip('/') + '/t_%06.2f.png' % A.t; bpy.ops.render.render(write_still=True, scene=scene.name); sys.exit()
def on_frame(scn, *a): set_state(scn.frame_current / FPS)
bpy.app.handlers.frame_change_pre.append(on_frame)
scene.frame_start, scene.frame_end = A.frames; scene.frame_step = A.step; scene.render.fps = FPS
scene.render.filepath = A.out_dir.rstrip('/') + '/f_'; scene.render.image_settings.file_format = 'PNG'
if A.save_blend: bpy.ops.wm.save_as_mainfile(filepath=A.save_blend)
bpy.ops.render.render(animation=True, scene=scene.name)
print('DONE frames', A.frames)
