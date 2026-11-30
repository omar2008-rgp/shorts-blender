"""Short 1: ice cube melting, USB stick frozen inside. Builds the whole scene and animation from code.
Run (any chunk of frames):  blender -b -P template/ice.py -- --frames 0 1349 --out-dir out/frames --res 1080 1920 --samples 96
Timeline (30 fps, 45 s): stage cuts at 5, 15, 27, 38 s. LED blink schedule comes from audio/icecube_short1_timing.json
(identical to the sound design: on at 25.0 s, every 1.0 s, 0.12 s long).
"""
import bpy, sys, os, math, json, importlib.util
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 1349]); ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920]); ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--device', default='CPU'); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--timing', default=os.path.join(HERE, '..', 'audio', 'icecube_short1_timing.json'))
ap.add_argument('--save-blend', default='')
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
tgt = bpy.data.objects.new('LightTarget', None); bpy.context.collection.objects.link(tgt); tgt.location = (0, 0, 0.4)
S.build_lights(tgt)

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
ICE = glass('Ice'); WATER = glass('Water', 1.33, (0.95, 0.99, 1.0))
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
drops = []
import random; R = random.Random(5)
for i in range(30):
    d = sph('Drop%d' % i, WATER, 1.0, 12); d.hide_render = True
    drops.append(dict(o=d, tb=5.4 + i * 0.31, x=R.uniform(-0.38, 0.38), z=R.uniform(0.15, 0.8), r=R.uniform(0.018, 0.04), v=R.uniform(0.02, 0.05)))

# ---- torch (hand-held, enters from the right, flame points at the ice)
tm = S.mat('TorchMetal', (0.75, 0.55, 0.12), 0.3, metal=0.9, coat=0.3); tb = S.mat('TorchBlack', (0.03, 0.03, 0.035), 0.4, coat=0.4)
torch = bpy.data.objects.new('Torch', None); bpy.context.collection.objects.link(torch)
def tcyl(name, mat, r, d, x):
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=r, depth=d, location=(x, 0, 0), rotation=(0, math.pi / 2, 0)); o = bpy.context.active_object
    o.name = name; o.data.materials.append(mat); S.smooth(o); o.parent = torch; return o
tcyl('Nozzle', tm, 0.022, 0.16, 0.08); tcyl('Collar', tb, 0.032, 0.05, 0.19); tcyl('Handle', tb, 0.05, 0.42, 0.45)
def flame_mat(name, col, strength, alpha):
    m = bpy.data.materials.new(name); m.use_nodes = True; n = m.node_tree.nodes; l = m.node_tree.links
    for x in list(n): n.remove(x)
    e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*col, 1); e.inputs['Strength'].default_value = strength
    tr = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); mx.inputs[0].default_value = alpha; o = n.new('ShaderNodeOutputMaterial')
    l.new(tr.outputs[0], mx.inputs[1]); l.new(e.outputs[0], mx.inputs[2]); l.new(mx.outputs[0], o.inputs[0]); return m
def flame(name, mat, sx, sy):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, location=(-0.12, 0, 0)); o = bpy.context.active_object; o.name = name
    o.data.materials.append(mat); S.smooth(o); o.parent = torch; o.scale = (sx, sy, sy); o.visible_shadow = False; return o
fl_out = flame('FlameOuter', flame_mat('FOut', (1.0, 0.42, 0.08), 9.0, 0.55), 0.17, 0.05)
fl_in = flame('FlameInner', flame_mat('FIn', (0.55, 0.8, 1.0), 40.0, 0.95), 0.1, 0.022); fl_in.location.x = -0.06
fld = bpy.data.lights.new('FlameLight', 'POINT'); fld.color = (1.0, 0.62, 0.3); fld.shadow_soft_size = 0.05
fli = bpy.data.objects.new('FlameLight', fld); bpy.context.collection.objects.link(fli); fli.parent = torch; fli.location = (-0.2, 0, 0.0)
# ---- camera
cd = bpy.data.cameras.new('Cam'); cd.sensor_fit = 'HORIZONTAL'; cd.lens = 70; cd.dof.use_dof = True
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

# ---- state per frame
def set_state(t):
    m = melt(t); sxy = 1 - 0.88 * m ** 1.15; sz = 1 - 0.95 * m; W = 0.9
    ice.scale = (W / 2 * sxy, W / 2 * sxy, W / 2 * sz); ice.location = (0, 0, W / 2 * sz); ice.hide_render = m > 0.985
    fr = pw(t, [(0, 0.3), (15, 0.28), (27, 0.2), (33, 0.08), (38, 0.0)])          # frost clears as the cube thins
    FMIX.inputs[0].default_value = fr
    core.scale = (W / 2 * sxy * 0.7, W / 2 * sxy * 0.7, W / 2 * sz * 0.7); core.location = ice.location; core.hide_render = ice.hide_render or fr < 0.01
    pr = 0.1 + 0.5 * m ** 0.7; pud.scale = (pr, pr, 0.006); pud.location = (0.02, -0.02, 0.006); pud.hide_render = m < 0.02
    zs = 0.05 + 0.33 * max(0.0, min(1.0, (0.95 - m) / 0.5))
    stick.location = (0.0, 0.0, zs); stick.rotation_euler = (0, 0, math.radians(18 + 10 * m)); stick.scale = (1, 1, 1)
    on = any(b <= t < b + BON for b in BLINKS)
    lb.inputs['Emission Strength'].default_value = 60.0 if on else 0.0; ld.energy = 6.0 if on else 0.0
    for d in drops:
        o = d['o']; age = t - d['tb']
        if age < 0 or m > 0.9: o.hide_render = True; continue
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
    torch.location = (tipx - 0.12 + 1.2 * (1 - slide), -0.3, 0.5 * (W / 2 * sz) / 0.45 * 0.6 + 0.2)
    jit = 1 + 0.12 * math.sin(t * 61) + 0.08 * math.sin(t * 97 + 1) + 0.05 * math.sin(t * 143)
    k = (1.0 if burning else 0.0)
    fl_out.scale = (0.17 * jit * max(k, 1e-3), 0.05 * max(k, 1e-3), 0.05 * max(k, 1e-3)); fl_in.scale = (0.1 * jit * max(k, 1e-3), 0.022 * max(k, 1e-3), 0.022 * max(k, 1e-3))
    fld.energy = 160.0 * jit * k
    # camera: slow push in, then rack to the stick, then close on the LED
    c0 = pw(t, [(0, 3.3), (27, 2.8), (38, 2.2), (45, 1.5)]); h = pw(t, [(0, 0.95), (27, 0.9), (38, 0.55), (45, 0.42)])
    fx = pw(t, [(0, 0.0), (27, 0.0), (38, 0.0), (45, -0.1)]); fz = pw(t, [(0, 0.4), (27, 0.35), (33, zs + 0.04), (45, zs + 0.04)])
    ft_.location = (0.0, 0.0 if t < 38 else -0.02, fz)
    cam.location = (-0.25 - 0.1 * sm(min(1, t / 45)), -c0, h); cd.dof.aperture_fstop = pw(t, [(0, 2.0), (38, 1.8), (45, 1.6)])
    # HUD
    cur = 1 + sum(t >= c for c in CUTS[:3])
    for i, s in enumerate(STAGES):
        on_ = (i + 1 == cur); o = hud.objects['T' + s]; o.data.materials[0] = GOLDM if on_ else DIM
        pr_ = (t - ([0] + CUTS)[i]) / (CUTS[i] - ([0] + CUTS)[i]) if on_ else 0.0
        fo_ = hud.objects['Fill%d' % i]; fo_.scale.x = max(0.001, min(1.0, pr_)); fo_.hide_render = not on_
def on_frame(scn, *a): set_state((scn.frame_current) / FPS)
bpy.app.handlers.frame_change_pre.append(on_frame)
scene.frame_start, scene.frame_end = A.frames; scene.frame_step = A.step; scene.render.fps = FPS
scene.render.filepath = A.out_dir.rstrip('/') + '/f_'; scene.render.image_settings.file_format = 'PNG'
if A.save_blend: bpy.ops.wm.save_as_mainfile(filepath=A.save_blend)
bpy.ops.render.render(animation=True, scene=scene.name)
print('DONE frames', A.frames)
