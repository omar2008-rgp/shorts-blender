"""Gift recursion. 720 frames, 30 fps, 24 seconds. No VO. Locked camera, nested reveal and lid wipes. Depends on studio.py and character_v3.py."""
import bpy, sys, os, math, json, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 719]); ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920]); ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--device', default='CPU'); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--save-blend', default=''); ap.add_argument('--no-hud', action='store_true'); ap.add_argument('--hud-only', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res; S.A.device = A.device
FPS = 30; T0 = 5.5; STAGES = ['1']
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

import colorsys
GR = -1.4; SY = -0.35; BASE = 1.25; NC = 10; T0C = 3.3; DEC = 0.9; INTRO = 1.5
SC = [INTRO]
for j in range(NC): SC.append(SC[-1] + T0C * DEC ** j)
TOTAL = 24.0
def mk(name, col, rough=0.35):
    return S.mat(name, col, rough, coat=0.2, coat_rough=0.15)
BOXM = [mk('GiftBox0', (0.8, 0.1, 0.1)), mk('GiftBox1', (0.8, 0.1, 0.1)), mk('InnerGift',(0.8,0.1,0.1))]
RIB = mk('Ribbon', (0.95, 0.93, 0.85), 0.45)
def sset(m, rgb): m.node_tree.nodes['Principled BSDF'].inputs['Base Color'].default_value = (*rgb, 1)
def hue(j): return colorsys.hsv_to_rgb((0.0 + 0.1 * j) % 1.0, 0.72, 0.85)
def box_root(i):
    r = bpy.data.objects.new('BoxRoot%d' % i, None); bpy.context.collection.objects.link(r)
    # Open cardboard shell: bottom and four separate walls.
    for nm, sz, lc in [('Bottom',(0.7,0.7,0.04),(0,0,0.04)), ('Front',(0.7,0.045,0.55),(0,-0.655,0.55)), ('Back',(0.7,0.045,0.55),(0,0.655,0.55)), ('Left',(0.045,0.61,0.55),(-0.655,0,0.55)), ('Right',(0.045,0.61,0.55),(0.655,0,0.55))]:
        b = cube('Box%s%d' % (nm,i), BOXM[i], 0.025); b.scale=sz; b.location=lc; b.parent=r
    for side in (-1,1):
        c = cube('BoxBand%d_%d' % (i, side), RIB, 0.005); c.scale=(0.09,0.005,0.55); c.location=(0,side*0.704,0.55); c.parent=r
    return r
def lid_root(i):
    r = bpy.data.objects.new('LidRoot%d' % i, None); bpy.context.collection.objects.link(r)
    l = cube('LidSlab%d' % i, BOXM[i], 0.04); l.scale = (0.78, 0.78, 0.12); l.location = (0, 0, 0); l.parent = r
    for k, sz in enumerate(((0.09, 0.79, 0.125), (0.79, 0.09, 0.125))):
        c = cube('LidBand%d_%d' % (i, k), RIB, 0.01); c.scale = sz; c.location = (0, 0, 0.005); c.parent = r
    for sx in (-1, 1):
        bw = sph('Bow%d_%d' % (i, sx), RIB, 0.2, 16); bw.scale = (1.0, 0.45, 0.7); bw.location = (sx * 0.2, 0, 0.3); bw.rotation_euler = (0, sx * 0.5, 0); bw.parent = r
    kn = sph('Knot%d' % i, RIB, 0.1, 12); kn.location = (0, 0, 0.28); kn.parent = r
    return r
BOX = [box_root(0), box_root(1)]; LID = [lid_root(0), lid_root(1)]; INNER = box_root(2); INNERLID = lid_root(2)
def hide_tree(o, f):
    o.hide_render = f
    for c in o.children: hide_tree(c, f)
def hid(o, f): o.hide_render = f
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

for g_ in GOLD_T.values(): g_.hide_render = True
CAMP = Vector((0.0,-6.2,1.5)); BX0=1.0
cam.location=CAMP; ft_.location=(0.0,0.0,-0.05); cd.lens=42
scene.cycles.seed=17; scene.cycles.use_animated_seed=False
# Uniform pale underside of each approaching lid masks all scene resets.
WIPEMAT=mk('LidUnderside',(0.22,0.035,0.025),0.65)
WIPE=cube('WipeUnderside',WIPEMAT,0.005)
WIPE.parent=cam; WIPE.location=(0,0,-0.6); WIPE.scale=(0.8,1.4,0.006)
def set_state(t):
    # End in the exact opening state, not an approximation of it.
    if t>=23.8: t=0.0
    if t<INTRO: nb=0; u=0.0
    elif t>=SC[NC]: nb=NC; u=min(1.0,(t-SC[NC])/0.6)
    else:
        nb=max(k for k in range(NC) if t>=SC[k]); u=(t-SC[nb])/(SC[nb+1]-SC[nb])
    reset=nb==NC
    size=BASE*(0.94**nb if not reset else 1.0)
    color=hue(nb if not reset else 0)
    # The character remains fully visible to the left of the box.
    body.scale=(1.1,)*3; body.location=(-1.28,0.8,GR+1.232); body.rotation_euler=(0,0,0)
    face_apply(*EXPR['focus']); HV.update(grip=0.0,raise_=0.0,hand=None)
    reach=0.0
    bpy.context.view_layer.update()
    rest=body.matrix_world @ Vector((0.6,0,0.04))
    grip=Vector((BX0-0.72*size,SY-0.04,GR+1.22*size))
    HV['hand']=rest.lerp(grip,reach) if reach>0 else None; arm_len()
    for o in BOX+LID+[INNER,INNERLID]: hide_tree(o,True)
    i=nb%2; sset(BOXM[i],color); hide_tree(BOX[i],False)
    BOX[i].location=(BX0,SY,GR); BOX[i].scale=(size,)*3
    hide_tree(LID[i],False); LID[i].scale=(size,)*3
    # Lift backward and sideways, leaving the smaller gift unobstructed.
    lift=hsm((u-0.18)/0.16) if not reset else 0.0
    if u<0.80 or reset:
        LID[i].location=(BX0+0.6*lift,SY+1.2*lift,GR+1.22*size+0.85*lift)
        LID[i].rotation_euler=(0.8*lift,0.25*lift,0)
    else:
        w=hsm((u-0.80)/0.15)
        LID[i].location=Vector((BX0+0.6,SY+1.2,GR+1.22*size+0.85)).lerp(CAMP+Vector((0,0.8,-0.3)),w)
        LID[i].rotation_euler=(1.35*w,0.25*(1-w),0)
        LID[i].scale=(lerp(size,4.0,w),lerp(size,6.0,w),size)
    if not reset and 0.34<u<0.96:
        sn=size*0.78; sset(BOXM[2],hue(nb+1))
        rz=GR+0.08+0.42*hsm((u-0.34)/0.14)
        INNER.location=(BX0,SY,rz); INNER.scale=(sn,)*3
        INNERLID.location=(BX0,SY,rz+1.22*sn); INNERLID.scale=(sn,)*3; INNERLID.rotation_euler=(0,0,0)
        hide_tree(INNER,False); hide_tree(INNERLID,False)
    # Solid underside covers the last few frames on either side of a cycle change.
    covered=(not reset and u>=0.95) or (nb>0 and t>=INTRO and u<0.055) or (reset and u<0.15)
    WIPE.hide_render=not covered
    # Counter advances beneath the wipe, then resets with the returning red gift.
    hud.objects['T1'].data.body=str(1 if reset else nb+1)
    for o in hud.objects:
        if o.type not in ('CAMERA','LIGHT'): o.hide_render=o.name!='T1'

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
