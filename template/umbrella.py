"""Umbrella: $1 vs $100 vs $10,000. 690 frames, 30 fps, 23 s. No VO, sound-led. Depends on studio.py, character_v3.py."""
import bpy, sys, os, math, json, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 689]); ap.add_argument('--out-dir', default='//out/frames')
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
TOTAL = 23.0
import bmesh as _bmu
def mt(n, c, r=0.3, m=0.0, coat=0.3): return S.mat(n, c, r, metal=m, coat=coat, coat_rough=0.1)
CAN = [mt('CanopyA', (0.25, 0.4, 0.55), 0.7, 0.0, 0.0), mt('CanopyB', (0.8, 0.05, 0.08), 0.12, 0.0, 1.0), mt('CanopyC', (0.05, 0.05, 0.07), 0.2, 0.0, 0.8)]
HANM = [mt('HandleA', (0.3, 0.3, 0.32), 0.5), mt('HandleB', (0.1, 0.1, 0.12), 0.3, 0.5), mt('HandleC', (1.0, 0.72, 0.15), 0.18, 1.0)]
SHAFT = mt('Shaft', (0.55, 0.57, 0.6), 0.25, 1.0); DROP = mt('Drop', (0.55, 0.75, 1.0), 0.1, 0.0, 0.0); CLOUD = mt('Cloud', (0.1, 0.105, 0.12), 0.9, 0.0, 0.0)
def root(n):
    r = bpy.data.objects.new(n, None); bpy.context.collection.objects.link(r); return r
def cyl(n, m, r, h, loc, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=h, location=loc, rotation=rot); o = bpy.context.active_object; o.name = n; o.data.materials.append(m); S.smooth(o); return o
def dome(n, m):
    me = bpy.data.meshes.new(n); bm = _bmu.new(); _bmu.ops.create_uvsphere(bm, u_segments=40, v_segments=20, radius=1.0)
    bmesh_del = [v for v in bm.verts if v.co.z < -1e-4]; _bmu.ops.delete(bm, geom=bmesh_del, context='VERTS'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o); o.data.materials.append(m); S.smooth(o)
    sd = o.modifiers.new('S', 'SOLIDIFY'); sd.thickness = 0.04; sd.offset = 0.0; return o
UM = []; CANOPY = []
for i in range(3):
    r = root('Umb%d' % i)
    sh = cyl('Shaft%d' % i, SHAFT, 0.03, 1.05, (0, 0, 0.525)); sh.parent = r
    hb = cyl('HandleB%d' % i, HANM[i], 0.055, 0.5, (0, 0, 0.15)); hb.parent = r
    cr = cyl('HandleX%d' % i, HANM[i], 0.055, 0.3, (0.14, 0, -0.01), (0, math.radians(90), 0)); cr.parent = r
    cn = dome('Canopy%d' % i, CAN[i]); cn.parent = r; CANOPY.append(cn); UM.append(r)
def hide(o, v):
    o.hide_render = v
    for c in o.children: hide(c, v)
RAD = [0.8, 1.05, 1.9]; XR = [0.6, 1.5, 2.2]
# cloud
cloud = root('Cloud')
for k, (x, y, z, r) in enumerate(((0, 0, 0, 0.75), (0.8, 0.1, -0.1, 0.6), (-0.8, -0.05, -0.1, 0.6), (0.3, 0.3, 0.35, 0.55), (-0.4, 0.25, 0.3, 0.5), (1.4, 0, -0.25, 0.4), (-1.4, 0, -0.25, 0.4))):
    c = sph('Cl%d' % k, CLOUD, r, 20); c.parent = cloud; c.location = (x, y, z); c.scale = (1.0, 0.7, 0.6)
# rain
NR = 110; rnd = __import__('random').Random(4); DR = []
for k in range(NR):
    d = cyl('Drop%d' % k, DROP, 0.01, 0.2, (0, 0, 0)); DR.append((d, rnd.uniform(-2.5, 2.6), rnd.uniform(-1.0, 0.9), rnd.uniform(0, 1), rnd.uniform(0.85, 1.15)))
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
BX, BY = -1.15, 0.5
def set_canopy(i, f, flip=0.0):
    r = RAD[i]; c = CANOPY[i]; w = 0.1 + (r - 0.1) * f
    c.scale = (w, w, L(1.05, 0.55 * r, f) * (1 - 2 * flip)); c.location = (0, 0, L(0.35, 1.05, f))
    if flip > 0.5: c.location = (0, 0, 1.05)
def set_state(t):
    stage = -1 if t < 2.0 else 0 if t < 7.5 else 1 if t < 12.5 else 2
    lift = 0.0
    if t > 14.4: u = t - 14.4; lift = 0.55 * u * u
    body.scale = (0.95,) * 3; body.rotation_euler = (0, 0, 0)
    body.location = (BX, BY, GR + 1.065 + lift)
    ex = 'focus' if t < 3.0 else 'smile' if t < 7.3 else 'focus' if t < 9.6 else 'shock' if t < 12.2 else 'focus' if t < 14.3 else 'shock'
    if ex == 'smile': face_apply(*EXPR['focus'], mouth='smile')
    else: face_apply(*EXPR[ex])
    held = -1; hf = 0.0
    if 2.0 <= t < 7.5: held = 0
    elif 7.5 <= t < 11.6: held = 1
    elif t >= 12.5: held = 2
    # grip point (world) relative to the body
    G = V(BX + 0.84 + 0.35, BY - 0.35, GR + 3.2 + lift)
    HV.update(grip=0.0, raise_=0.0, hand=G if held >= 0 else None); arm_len(); bpy.context.view_layer.update()
    Hp = handR.matrix_world.translation.copy() if held >= 0 else G
    # umbrellas
    for i in range(3):
        r_ = UM[i]; hide(r_, False)
        f = 0.0; flip = 0.0; tilt = 0.0; rolly = 0.0
        pos = V(XR[i], -0.2, GR); rot = (0, 0, 0)
        if i == 0:
            if t < 2.0: pos = V(XR[0], -0.2, GR)
            elif t < 2.6: u = ea(t, 2.0, 2.6); pos = None; f = 0.0; tilt = -1.2 * u
            elif t < 7.5: pos = None; f = ea(t, 2.7, 3.2); tilt = -1.2
            elif t < 8.0: u = ea(t, 7.5, 8.0); pos = None; f = 1.0; tilt = L(-1.2, 0.0, u)
            else: pos = V(XR[0], -0.2, GR); f = 1.0
        elif i == 1:
            if t < 7.5: pos = V(XR[1], -0.2, GR)
            elif t < 11.6: pos = None; f = ea(t, 8.2, 8.7); tilt = -1.2
            else: pos = V(-1.2, -0.75, GR + 0.08); f = 1.0; rot = (0, math.radians(82), math.radians(20))
            if t >= 9.7: flip = ea(t, 9.7, 9.85)
        else:
            if t < 12.5: pos = V(XR[2], -0.2, GR)
            else: pos = None; f = ea(t, 13.2, 14.0); tilt = -1.2
        if pos is None:
            ang = tilt
            # handle point (0.45 up the shaft) sits in the hand
            c, s_ = math.cos(ang), math.sin(ang)
            r_.rotation_euler = (0, ang, 0)
            off = V(0.25 * s_, 0, 0.25 * c)
            if (i == 0 and t < 2.6) or (i == 1 and t < 8.2 and False): pass
            tgt = Hp - off
            # slide from the rack to the hand over the first 0.6 s
            if i == 0 and t < 2.6: tgt = V(L(XR[0], tgt.x, ea(t, 2.0, 2.6)), L(-0.2, tgt.y, ea(t, 2.0, 2.6)), L(GR, tgt.z, ea(t, 2.0, 2.6)))
            if i == 1 and t < 8.2: u = ea(t, 7.5, 8.2); tgt = V(L(XR[1], tgt.x, u), L(-0.2, tgt.y, u), L(GR, tgt.z, u))
            if i == 2 and t < 13.2: u = ea(t, 12.5, 13.2); tgt = V(L(XR[2], tgt.x, u), L(-0.2, tgt.y, u), L(GR, tgt.z, u))
            r_.location = tgt
        else:
            r_.location = pos; r_.rotation_euler = rot
        if i == 0 and 7.5 <= t < 8.0: r_.location = V(L(Hp.x - 0.25 * math.sin(-1.2), XR[0], ea(t, 7.5, 8.0)), L(Hp.y, -0.2, ea(t, 7.5, 8.0)), L(Hp.z - 0.25 * math.cos(-1.2), GR, ea(t, 7.5, 8.0)))
        wob = 0.0
        if i == 1 and 9.7 <= t < 11.0: wob = 0.18 * math.exp(-(t - 9.7) * 2.5) * math.sin((t - 9.7) * 16)
        if i == 2 and t >= 13.6: wob = 0.06 * math.sin(t * 10) * min(1, (t - 13.6))
        if wob and pos is None: r_.rotation_euler = (0, r_.rotation_euler[1] + wob, wob * 0.5)
        set_canopy(i, f, flip)
        CANOPY[i].rotation_euler = (0, -r_.rotation_euler[1], 0) if pos is None else (0, 0, 0)
    bpy.context.view_layer.update()
    # cloud
    cloud.location = (L(-4.5, -0.2, ea(t, 1.0, 2.2)) if t < 18.0 else L(-0.2, 3.0, ea(t, 18.0, 21.0)), -0.4, 3.6)
    # rain
    on = ea(t, 2.0, 2.4)
    slant = 0.0 if t < 13.5 else 0.35 * ea(t, 13.5, 14.5) + (0.3 if 9.6 < t < 10.4 else 0.0)
    ZTOP = 3.3; H = ZTOP - GR
    cans = []
    for i in range(3):
        cw = CANOPY[i].matrix_world
        ctr = cw.translation.copy(); top = cw @ V(0, 0, 0.5)
        if not CANOPY[i].hide_render and CANOPY[i].scale.x > 0.4 and CANOPY[i].scale.z > 0: cans.append((ctr.x, ctr.y, ctr.z + 0.1, CANOPY[i].scale.x * (UM[i].scale.x)))
    for k, (d, x, y, ph, sp) in enumerate(DR):
        u = (ph + t * 1.5 * sp) % 1.0
        z = ZTOP - H * u; xx = x + slant * (ZTOP - z) * 0.5
        vis = on > 0.5 and (t < 18.0 or True)
        for (cx, cy, cz, cr) in cans:
            if (xx - cx) ** 2 + (y - cy) ** 2 < cr * cr * 1.0 and z < cz + 0.3: vis = False
        # hide drops when above the noob's carried-away height: simply continue
        d.hide_render = not vis; d.location = (xx, y, z); d.rotation_euler = (0, math.atan2(slant * 0.5, 1.0), 0)
    # hud
    for i, label in enumerate(STAGES):
        ho = hud.objects['T' + label]; ho.hide_render = False
        ho.data.materials[0].node_tree.nodes.get('Emission').inputs['Color'].default_value = (1, .56, .03, 1) if i == stage else (1, 1, 1, 1)
        hud.objects['Fill%d' % i].hide_render = True
    for o in hud.objects:
        if o.name.startswith('Rule'): o.hide_render = True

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
