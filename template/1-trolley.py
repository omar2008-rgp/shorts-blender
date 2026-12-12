"""Trolley dilemma, part 1. 570 frames rendered (0..569 = 19.0 s at 30 fps).
The final black card (19.0-24.0 s) and the on-screen text are composited
afterwards, so nothing here renders past 569.

Depends on studio.py and character_v3.py, same as the other shorts.
Run:  blender -b -P template/trolley.py -- --frames 0 569 --out-dir out/frames --res 1080 1920 --samples 40 --no-hud
      blender -b -P template/trolley.py -- --t 12.5 --out-dir out/st --res 480 854 --samples 6
"""
import bpy, sys, os, math
from mathutils import Vector
import importlib.util
import argparse

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py'))
S = importlib.util.module_from_spec(spec)
spec.loader.exec_module(S)

ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 569])
ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920])
ap.add_argument('--samples', type=int, default=40)
ap.add_argument('--t', type=float, default=-1)
ap.add_argument('--device', default='CPU')
ap.add_argument('--step', type=int, default=1)
ap.add_argument('--save-blend', default='')
ap.add_argument('--no-hud', action='store_true')
ap.add_argument('--hud-only', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res
S.A.device = A.device

FPS = 30
LAST = 569


def sm(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def L(a, b, u):
    return a + (b - a) * u


def V(*p):
    return Vector(p)


S.clear()
scene = bpy.context.scene


# ---------------------------------------------------------------- helpers
def cube(name, mat, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add()
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    S.smooth(o)
    b = o.modifiers.new('B', 'BEVEL')
    b.width = bevel
    b.segments = 4
    b.limit_method = 'ANGLE'
    return o


def sph(name, mat, r=1.0, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=12, radius=r)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    S.smooth(o)
    return o


def bx(name, mat, half, loc, bev=0.04, parent=None, rot=None):
    # scale and rotation are baked with the box at the world origin, then it is
    # placed. Baking location first would swing every rotated box about the origin.
    o = cube(name, mat, bev)
    o.scale = half
    if rot:
        o.rotation_euler = rot
    bpy.ops.object.select_all(action='DESELECT')
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    o.location = loc
    if parent:
        o.parent = parent
    return o


# ---------------------------------------------------------------- materials
M_GROUND = S.mat('Gravel', (0.055, 0.055, 0.060), 0.92)
M_SLEEP = S.mat('Sleeper', (0.085, 0.060, 0.042), 0.85)
M_RAIL = S.mat('Rail', (0.42, 0.43, 0.46), 0.30, metal=1.0)
M_STEEL = S.mat('Steel', (0.34, 0.35, 0.38), 0.38, metal=0.9)
M_CONC = S.mat('Concrete', (0.115, 0.115, 0.125), 0.88)
M_DARK = S.mat('DarkMetal', (0.030, 0.031, 0.036), 0.55, metal=0.4)
M_KNOB = S.mat('Knob', (0.52, 0.045, 0.040), 0.34, coat=0.4)
M_BACK = S.mat('Backdrop2', (0.006, 0.006, 0.008), 1.0)
M_LAMP = S.mat('Lamp', (1.0, 0.95, 0.82), 0.5, emit=((1.0, 0.93, 0.78), 12.0))

GROUND_Z = 0.0
TRACK_X = 0.0
GAUGE = 0.72
TUNNEL_Y = 13.5
BR_ANG = math.radians(20)
BDIR = V(math.sin(BR_ANG), math.cos(BR_ANG), 0)
BORG = V(0.0, 3.0, 0.0)

# ---------------------------------------------------------------- ground
bx('Ground', M_GROUND, (40, 50, 0.4), (0, 10, -0.4), 0.0)

# ---------------------------------------------------------------- tracks
def track(tag, org, direction, length, n_sleepers=40, t0=0.0, rail_from=None):
    d = V(direction[0], direction[1], 0).normalized()
    perp = V(d.y, -d.x, 0)
    yaw = math.atan2(d.y, d.x) - math.pi / 2
    for i in range(n_sleepers):
        tt = -6.0 + i * 0.72
        if tt < t0:
            continue
        c = org + d * tt
        if c.y < -8.0:
            continue
        bx('%s_sl%d' % (tag, i), M_SLEEP, (0.95, 0.13, 0.055),
           (c.x, c.y, 0.055), 0.012, rot=(0, 0, yaw))
    r0 = -6.0 if rail_from is None else rail_from
    for side in (-1, 1):
        off = perp * (GAUGE * side)
        ln = (length - 6.0) - r0
        mid = org + d * (r0 + ln / 2) + off
        bx('%s_rail%d' % (tag, side), M_RAIL, (0.05, ln / 2, 0.075),
           (mid.x, mid.y, 0.135), 0.010, rot=(0, 0, yaw))


track('A', V(TRACK_X, 0, 0), (0, 1), 26.0, 46)
track('B', BORG, (BDIR.x, BDIR.y), 16.4, 24, t0=0.2, rail_from=0.0)

# switch plate
bx('SwitchPlate', M_DARK, (1.15, 1.05, 0.05), (0.45, 3.45, 0.10), 0.02,
   rot=(0, 0, BR_ANG * 0.5))
bx('SwitchBlade', M_STEEL, (0.62, 0.06, 0.055), (0.55, 3.55, 0.15), 0.012,
   rot=(0, 0, BR_ANG * 0.55))
bx('Frog', M_STEEL, (0.56, 0.56, 0.055), (0.36, 5.04, 0.17), 0.02,
   rot=(0, 0, BR_ANG * 0.5))

# ---------------------------------------------------------------- tunnel mouth
bx('TunL', M_CONC, (0.65, 0.6, 2.15), (-2.55, TUNNEL_Y, 2.15), 0.05)
bx('TunR', M_CONC, (0.65, 0.6, 2.15), (2.55, TUNNEL_Y, 2.15), 0.05)
bx('TunTop', M_CONC, (3.2, 0.6, 0.55), (0, TUNNEL_Y, 4.85), 0.05)
bx('TunLip', M_STEEL, (1.9, 0.05, 0.06), (0, TUNNEL_Y - 0.62, 4.28), 0.01)
bx('Backdrop', M_BACK, (4.0, 0.1, 2.8), (0, TUNNEL_Y + 0.8, 2.7), 0.0)

lamp_ball = sph('Headlight', M_LAMP, 0.22, 20)
lamp_ball.location = (0, TUNNEL_Y + 0.45, 1.75)
lamp_data = bpy.data.lights.new('HeadBeam', 'POINT')
lamp_data.color = (1.0, 0.93, 0.78)
lamp_data.shadow_soft_size = 0.25
lamp_data.energy = 0.0
lamp = bpy.data.objects.new('HeadBeam', lamp_data)
bpy.context.collection.objects.link(lamp)
lamp.location = (0, TUNNEL_Y + 0.25, 1.75)

# ---------------------------------------------------------------- lever
LEVER_X, LEVER_Y = -1.23, 0.0
bx('LeverBase', M_DARK, (0.42, 0.32, 0.09), (LEVER_X, LEVER_Y, 0.09), 0.02)
bx('LeverPost', M_STEEL, (0.075, 0.075, 0.48), (LEVER_X, LEVER_Y, 0.57), 0.012)
KNOB = V(LEVER_X, LEVER_Y, 1.10)
sph('LeverKnob', M_KNOB, 0.10, 20).location = KNOB
bx('LeverNeck', M_STEEL, (0.045, 0.045, 0.11), (LEVER_X, LEVER_Y, 0.98), 0.01)

# ---------------------------------------------------------------- character
def face_rig_setup():
    pass


exec(open(os.path.join(HERE, 'character_v3.py')).read())
HV = dict(grip=0.0, gc=Vector((0, 0, 0)), gh=0.3, raise_=0.0, hand=None)

HERO_X, HERO_Y = -2.80, 0.0
HERO_Z = 0.83          # rig origin sits at hip height, feet land on the ground
LEGS = [o for o in bpy.data.objects if o.name.startswith('Leg')]


def hide_tree(o, v):
    o.hide_render = v
    for c in o.children:
        hide_tree(c, v)


def simple_figure(tag, x, y, shirt_mat, rot_z=0.0, z=0.0):
    rig = bpy.data.objects.new('F_' + tag, None)
    bpy.context.collection.objects.link(rig)
    rig.location = (x, y, z + HERO_Z)
    rig.rotation_euler = (0, 0, rot_z)
    bx('F_%s_torso' % tag, shirt_mat, (0.58, 0.29, 0.29), (0, 0, 0.02), 0.07, rig)
    bx('F_%s_head' % tag, skin, (0.43, 0.36, 0.31), (0, 0, 0.625), 0.08, rig)
    for sg, nm in ((-1, 'L'), (1, 'R')):
        bx('F_%s_leg%s' % (tag, nm), legm, (0.285, 0.29, 0.2825),
           (sg * 0.295, 0, -0.55), 0.05, rig)
        bx('F_%s_arm%s' % (tag, nm), skin, (0.11, 0.11, 0.34),
           (sg * 0.635, 0, 0.20), 0.04, rig)
    return rig


SHIRTS = [S.mat('S%d' % i, c, 0.32, coat=0.22) for i, c in enumerate(
    [(0.70, 0.08, 0.07), (0.10, 0.55, 0.16), (0.45, 0.10, 0.60),
     (0.85, 0.45, 0.05), (0.08, 0.35, 0.75)])]
CROWD = []
CROWD_X = (0.0, -0.86, 0.82, -0.84, 0.88)
for i, yy in enumerate((4.0, 5.5, 7.0, 8.5, 10.0)):
    CROWD.append(simple_figure('c%d' % i, TRACK_X + CROWD_X[i], yy, SHIRTS[i]))
ONE_POS = BORG + BDIR * 7.4
ONE = simple_figure('one', ONE_POS.x, ONE_POS.y, S.mat('Sone', (0.80, 0.80, 0.82), 0.32, coat=0.22),
                    rot_z=math.pi - BR_ANG)

# ---------------------------------------------------------------- lights
tgt = bpy.data.objects.new('LightTarget', None)
bpy.context.collection.objects.link(tgt)
tgt.location = (0, 3.0, 1.1)
S.build_lights(tgt)
for l_ in bpy.data.lights:
    if l_.name == 'Key':
        l_.energy = 1050
        l_.size = 8.0
    if l_.name == 'Fill':
        l_.energy = 210
    if l_.name == 'Rim':
        l_.energy = 340
        l_.size = 3.0
bl = bpy.data.lights.new('BranchFill', 'AREA')
bl.energy = 420
bl.size = 3.5
bl.color = (1.0, 0.93, 0.86)
blo = bpy.data.objects.new('BranchFill', bl)
bpy.context.collection.objects.link(blo)
blo.location = (5.6, 6.2, 3.2)
blc = blo.constraints.new('TRACK_TO')
blc.target = ONE
blc.track_axis = 'TRACK_NEGATIVE_Z'
blc.up_axis = 'UP_Y'
rl = bpy.data.lights.new('BranchRail', 'AREA')
rl.energy = 260
rl.size = 2.2
rl.color = (1.0, 0.95, 0.88)
rlo = bpy.data.objects.new('BranchRail', rl)
bpy.context.collection.objects.link(rlo)
rlo.location = (0.30, 8.10, 1.05)
rlc = rlo.constraints.new('TRACK_TO')
rlc.target = ONE
rlc.track_axis = 'TRACK_NEGATIVE_Z'
rlc.up_axis = 'UP_Y'
w = bpy.context.scene.world
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.014, 0.020, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.1

# ---------------------------------------------------------------- camera
cd = bpy.data.cameras.new('Cam')
cd.sensor_fit = 'HORIZONTAL'
cd.lens = 42
cd.dof.use_dof = False
cam = bpy.data.objects.new('Camera', cd)
bpy.context.collection.objects.link(cam)
focus = bpy.data.objects.new('Focus', None)
bpy.context.collection.objects.link(focus)
tc = cam.constraints.new('TRACK_TO')
tc.target = focus
tc.track_axis = 'TRACK_NEGATIVE_Z'
tc.up_axis = 'UP_Y'
scene.camera = cam

SHOTS = [
    (0, 164, (-1.90, -7.40, 1.45), (0.00, 6.20, 1.80), 36),
    (165, 239, (2.60, -0.60, 4.20), (0.00, 6.60, 0.85), 40),
    (240, 299, (1.50, 7.14, 1.15), (2.53, 9.96, 0.98), 42),
    (300, 389, (-6.60, -5.60, 2.30), (-2.40, 0.70, 1.30), 42),
    (390, 494, (-7.20, -6.40, 2.50), (-2.35, 0.80, 1.30), 40),
    (495, LAST, (1.55, -2.15, 1.72), (-1.70, 0.00, 1.15), 42),
]


def shot(f):
    for s in SHOTS:
        if s[0] <= f <= s[1]:
            return s
    return SHOTS[-1]


def shake(f, amp):
    t = f / FPS
    return (math.sin(t * 37.1) * 0.6 + math.sin(t * 61.7) * 0.4) * amp, \
           (math.sin(t * 43.3 + 1.1) * 0.6 + math.sin(t * 71.9) * 0.4) * amp


def place_cam(f):
    a, b, loc, look, lens = shot(f)
    loc = V(*loc)
    look = V(*look)
    if f >= 390:
        amp = 0.004 + 0.028 * min(1.0, (f - 390) / 180.0)
        dx, dz = shake(f, amp)
        loc = loc + V(dx, 0, dz)
        look = look + V(dx * 0.55, 0, dz * 0.55)
    cam.location = loc
    focus.location = look
    cd.lens = lens


# ---------------------------------------------------------------- animation
SH_REST = V(HERO_X + 0.88, HERO_Y + 0.75, HERO_Z + 1.20)


def set_state(t):
    f = t * FPS
    # --- hero position: walks in from the left, stops at the lever
    u = sm((t - 1.4) / 3.0)
    hx = L(HERO_X - 3.4, HERO_X, u)
    walking = 1.4 < t < 4.4
    bob = 0.0
    if walking:
        ph = t * 9.0
        bob = abs(math.sin(ph)) * 0.035
        for i, lg in enumerate(LEGS):
            lg.rotation_euler = (math.sin(ph) * 0.42 * (1 if i == 0 else -1), 0, 0)
    else:
        for lg in LEGS:
            lg.rotation_euler = (0, 0, 0)
    body.location = (hx, HERO_Y, HERO_Z + bob)
    # facing: walks in facing +X, then turns to face the camera
    turn = sm((t - 5.4) / 0.7)
    body.rotation_euler = (0, 0, L(math.pi / 2, 0.0, turn))

    # --- face
    ex = 'focus'
    if t < 2.4:
        ex = 'blank'
    elif 13.0 <= t < 16.6:
        ex = 'awe'
    elif t >= 16.6:
        ex = 'shock'
    face_apply(*EXPR[ex])

    # --- right arm reaches for the lever between 11.4 s and 13.0 s
    reach = sm((t - 11.4) / 1.6)
    rest = V(HERO_X + 0.88, HERO_Y + 0.75, HERO_Z + 0.04)
    if reach <= 0.0:
        HV.update(grip=0.0, raise_=0.0, hand=None)
    else:
        HV.update(grip=0.0, raise_=0.0,
                  hand=V(L(rest.x, KNOB.x, reach), KNOB.y, L(rest.z, KNOB.z + 0.10, reach)))
    arm_len()

    # --- isolate each beat on the cut: five alone, then one alone
    hide_tree(ONE, (165 <= f <= 239))
    for _c in CROWD:
        hide_tree(_c, (240 <= f <= 299))

    # --- crowd sway
    for i, c in enumerate(CROWD):
        c.rotation_euler = (0, 0, math.sin(t * 1.5 + i * 1.3) * 0.04)
    ONE.rotation_euler = (0, 0, -BR_ANG + math.sin(t * 1.6 + 0.4) * 0.04)

    # --- headlight grows from 12.4 s
    u2 = sm((t - 12.4) / 6.6)
    lamp_data.energy = 2.0 + 4200.0 * (u2 ** 2.4)
    sc = 0.35 + 2.4 * (u2 ** 1.6)
    lamp_ball.scale = (sc, sc, sc)
    place_cam(f)


S.setup_render(scene, A.res, A.samples)
hud = bpy.data.scenes.new('HUD')
hud.render.resolution_x, hud.render.resolution_y = A.res
hud.render.film_transparent = True
hcd = bpy.data.cameras.new('HudCam')
hco = bpy.data.objects.new('HudCam', hcd)
hud.collection.objects.link(hco)
hud.camera = hco
S.composite(scene, hud)
scene.cycles.seed = 11
scene.cycles.use_animated_seed = False

if A.no_hud:
    for n_ in scene.node_tree.nodes:
        if n_.bl_idname == 'CompositorNodeAlphaOver':
            n_.inputs[0].default_value = 0.0

if A.t >= 0:
    set_state(A.t)
    scene.render.filepath = A.out_dir.rstrip('/') + '/t_%06.2f.png' % A.t
    bpy.ops.render.render(write_still=True, scene=scene.name)
    print('STILL', scene.render.filepath)
    sys.exit()


def on_frame(scn, *a):
    set_state(scn.frame_current / FPS)


bpy.app.handlers.frame_change_pre.append(on_frame)
scene.frame_start, scene.frame_end = A.frames
scene.frame_step = A.step
scene.render.fps = FPS
scene.render.filepath = A.out_dir.rstrip('/') + '/f_'
scene.render.image_settings.file_format = 'PNG'
if A.save_blend:
    bpy.ops.wm.save_as_mainfile(filepath=A.save_blend)
bpy.ops.render.render(animation=True, scene=scene.name)
print('DONE frames', A.frames)
