"""THE STRANGERS part 3: contact-sheet stills. Usage: blender -b -P template/strangers3.py -- --shot N --out out/s3/shot_NN.png --res 360 640 --samples 20"""
import bpy, sys, os, math, importlib.util, argparse
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
ap = argparse.ArgumentParser(); ap.add_argument('--t', type=float, default=-1); ap.add_argument('--frames', type=int, nargs=2, default=[0, 2174]); ap.add_argument('--out-dir', default='//out/s3'); ap.add_argument('--no-fog', action='store_true')
ap.add_argument('--res', type=int, nargs=2, default=[360, 640]); ap.add_argument('--samples', type=int, default=20)
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res; S.A.device = 'CPU'
S.clear(); scene = bpy.context.scene
lin = lambda h: tuple(((int(h[i:i + 2], 16) / 255) ** 2.2) for i in (1, 3, 5))
def box(name, mat, lo, hi, bev=0.0):
    o = S.add('cube', name, ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2, (lo[2] + hi[2]) / 2), ((hi[0] - lo[0]) / 2, (hi[1] - lo[1]) / 2, (hi[2] - lo[2]) / 2), mat)
    if bev: S.bevel(o, bev, 3)
    return o
def cylinder(name, mat, loc, r, h, rot=(0, 0, 0), seg=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=seg, radius=r, depth=h, location=loc, rotation=rot); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat); S.smooth(o); return o
def cube(name, mat, bevel=0.06):
    bpy.ops.mesh.primitive_cube_add(); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat)
    S.smooth(o); b = o.modifiers.new('B', 'BEVEL'); b.width = bevel; b.segments = 6; b.limit_method = 'ANGLE'; return o
def sph(name, mat, r=1.0, seg=24):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=12, radius=r); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat); S.smooth(o); return o
# ---------- materials
asph = S.mat('Asphalt', lin('#1b1d22'), 0.55); walk = S.mat('Walk', lin('#3a3d45'), 0.7); grass = S.mat('Grass', lin('#0b1c10'), 0.9)
wall = S.mat('Wall', lin('#6b5f58'), 0.8); wallin = S.mat('WallIn', lin('#5a4f6a'), 0.85); floorm = S.mat('FloorIn', lin('#3b2a22'), 0.5)
bedm = S.mat('Bed', lin('#7a3b3b'), 0.7); neigh = S.mat('Neigh', lin('#2a2f3c'), 0.8)
winglow = S.mat('WinGlow', (1, 0.8, 0.45), 0.5, emit=((1, 0.75, 0.35), 4.0)); lampm = S.mat('LampBulb', (1, 0.9, 0.6), 0.5, emit=((1, 0.8, 0.45), 14.0)); pole = S.mat('Pole', lin('#15171c'), 0.5, metal=0.5)
bark = S.mat('Bark', lin('#2a1c12'), 0.9); leaf = S.mat('Leaf', lin('#143a1c'), 0.85); carm = S.mat('Car', lin('#08080a'), 0.18, coat=0.8, coat_rough=0.08)
glass = S.mat('Glass', lin('#0a1018'), 0.05, coat=1.0); hl = S.mat('Headlight', (1, 1, 0.9), 0.3, emit=((1, 0.97, 0.85), 40.0)); tire = S.mat('Tire', lin('#050505'), 0.8)
doorm = S.mat('Door', lin('#4a2e1c'), 0.6); gap = S.mat('DoorGap', (1, 0.3, 0.2), 0.5, emit=((1, 0.25, 0.15), 3.0))
# ---------- world: street along X, building facade at y=3.5 (window at x -3.6..-2.0, z 4.9..6.7)
box('Road', asph, (-40, -2.4, -0.2), (60, 2.4, 0)); box('Sidewalk', walk, (-40, 2.4, -0.2), (60, 3.5, 0.12)); box('Verge', grass, (-40, -40, -0.3), (60, -2.4, 0.05))
box('Ground', neigh, (-40, 3.5, -0.3), (60, 60, -0.1))
for i in range(-8, 14):
    box('Dash%d' % i, S.mat('Dash%d' % i, (0.5, 0.5, 0.3), 0.6, emit=((0.4, 0.4, 0.25), 0.2)), (i * 4, -0.05, 0), (i * 4 + 1.6, 0.05, 0.01))
box('FacadeLo', wall, (-6.7, 3.5, 0), (0.7, 3.7, 4.0)); box('FacadeL', wall, (-6.7, 3.5, 4.0), (-3.6, 3.7, 8.2)); box('FacadeR', wall, (-2.0, 3.5, 4.0), (0.7, 3.7, 8.2))
box('FacadeSill', wall, (-3.6, 3.5, 4.0), (-2.0, 3.7, 4.9)); box('FacadeTop', wall, (-3.6, 3.5, 6.7), (-2.0, 3.7, 8.2))
box('SillLedge', walk, (-3.8, 3.1, 4.8), (-1.8, 3.7, 4.95), 0.02)
box('Roof', wall, (-6.9, 3.4, 8.2), (0.9, 9.2, 8.5))
# interior shell
box('RoomFloor', floorm, (-6.7, 3.7, 3.8), (0.7, 9.0, 4.0)); box('RoomBack', wallin, (-6.7, 9.0, 4.0), (0.7, 9.2, 8.2)); box('RoomL', wallin, (-6.9, 3.7, 4.0), (-6.7, 9.2, 8.2)); box('RoomR', wallin, (0.7, 3.7, 4.0), (0.9, 9.2, 8.2))
box('RoomCeil', wallin, (-6.7, 3.7, 8.0), (0.7, 9.0, 8.2))
box('Bed', bedm, (-6.4, 6.2, 4.0), (-4.2, 8.8, 4.8), 0.04); box('BedHead', doorm, (-6.4, 8.7, 4.0), (-4.2, 8.9, 5.8), 0.03)
box('Door', doorm, (0.5, 5.2, 4.0), (0.7, 6.6, 6.5)); box('DoorGapL', gap, (0.45, 5.1, 4.0), (0.5, 5.2, 6.5)); box('DoorGapR', gap, (0.45, 6.6, 4.0), (0.5, 6.7, 6.5))
# neighbour blocks
box('NeighA', neigh, (0.9, 3.5, 0), (14, 9, 7)); box('NeighB', neigh, (-20, 3.5, 0), (-6.9, 9, 6.5))
for x0 in (3, 7, 11): box('NW%d' % x0, winglow if x0 == 7 else S.mat('NWd%d' % x0, lin('#10141c'), 0.4), (x0, 3.45, 2.5), (x0 + 1.4, 3.5, 4.0))
# lamps
for lx in (-10, 6, 20):
    cylinder('Pole%d' % lx, pole, (lx, 3.0, 2.8), 0.07, 5.6); box('Arm%d' % lx, pole, (lx, 2.0, 5.5), (lx + 0.12, 3.0, 5.62)); sph('Bulb%d' % lx, lampm, 0.22).location = (lx + 0.06, 2.0, 5.4)
    d = bpy.data.lights.new('Lamp%d' % lx, 'SPOT'); d.energy = 2500; d.spot_size = math.radians(110); d.spot_blend = 0.8; d.color = (1, 0.82, 0.55); d.shadow_soft_size = 0.3
    o = bpy.data.objects.new('Lamp%d' % lx, d); bpy.context.collection.objects.link(o); o.location = (lx + 0.06, 2.0, 5.3); o.rotation_euler = (math.radians(180), 0, 0)
# tree on the south verge
cylinder('Trunk', bark, (3.2, -3.4, 1.6), 0.38, 3.4)
for i, (dx, dy, dz, r) in enumerate(((0, 0, 4.6, 1.7), (0.9, 0.3, 3.9, 1.3), (-0.9, -0.2, 4.1, 1.4), (0.2, 0.6, 5.5, 1.1))): sph('Leaf%d' % i, leaf, r).location = (3.2 + dx, -3.4 + dy, dz)
# car (blocky toy sedan, facing -X), centre set later
CAR = bpy.data.objects.new('CarRig', None); bpy.context.collection.objects.link(CAR)
def cpart(name, mat, lo, hi, bev=0.12):
    o = box(name, mat, lo, hi, bev); o.parent = CAR; return o
cpart('CarBody', carm, (-2.2, -0.95, 0.35), (2.2, 0.95, 1.05), 0.18); cpart('Cabin', carm, (-0.9, -0.85, 1.0), (1.5, 0.85, 1.7), 0.2); cpart('Windows', glass, (-0.82, -0.88, 1.08), (1.42, 0.88, 1.6), 0.15)
for sx in (-1.4, 1.4):
    for sy in (-0.95, 0.95): w_ = cylinder('Wheel', tire, (sx, sy, 0.38), 0.4, 0.3, (math.radians(90), 0, 0)); w_.parent = CAR
for sy in (-0.6, 0.6): h_ = cpart('HL', hl, (-2.26, sy - 0.22, 0.62), (-2.18, sy + 0.22, 0.82), 0.03)
for sy in (-0.6, 0.6):
    d = bpy.data.lights.new('Beam', 'SPOT'); d.energy = 9000; d.spot_size = math.radians(55); d.spot_blend = 0.6; d.color = (1, 0.96, 0.85)
    o = bpy.data.objects.new('Beam', d); bpy.context.collection.objects.link(o); o.parent = CAR; o.location = (-2.3, sy, 0.72); o.rotation_euler = (0, math.radians(-90) + math.radians(6), 0)

# ---------- street detail
import random
rnd = random.Random(5)
litw = [S.mat('LitW%d' % k, (1, .8, .5), .5, emit=((1, 0.72 + .08 * k, 0.35 + .12 * k), 3.5)) for k in range(3)]; darkw = S.mat('DarkW', lin('#0c1018'), .3, coat=.5)
cols = ['#2b3040', '#33283a', '#2e3a33', '#3a332b', '#262c3a', '#3a2a2a']
def building(x0, x1, y0, y1, h, face, k):
    m = S.mat('B%d' % k, lin(cols[k % len(cols)]), .85); box('Bld%d' % k, m, (x0, y0, 0), (x1, y1, h))
    fy = y0 if face < 0 else y1
    nx = int((x1 - x0) // 2.4); nz = int((h - 1.5) // 2.2)
    for ix in range(nx):
        for iz in range(nz):
            wx = x0 + 0.9 + ix * 2.4; wz = 1.6 + iz * 2.2
            mm = rnd.choice(litw) if rnd.random() < 0.38 else darkw
            box('W%d_%d_%d' % (k, ix, iz), mm, (wx, fy + (0.02 if face > 0 else -0.06), wz), (wx + 1.1, fy + (0.06 if face > 0 else -0.02), wz + 1.3))
k = 0
for x0 in range(-48, -8, 11): building(x0, x0 + 10, 3.5, 9, rnd.choice([7, 9, 11, 8]), -1, k); k += 1
for x0 in range(16, 62, 11): building(x0, x0 + 10, 3.5, 9, rnd.choice([7, 10, 12, 8]), -1, k); k += 1
for x0 in range(-44, 64, 13): building(x0, x0 + 12, -24, -14, rnd.choice([8, 11, 14, 9]), 1, k); k += 1
# shop signs on near buildings
for sx, sz in ((-14, 2.6), (-9.4, 2.8), (18, 2.6), (28, 2.9)):
    m = S.mat('Sign%d' % sx, (1, .5, .3), .5, emit=((1, .45, .25) if sx % 2 else (.3, .8, 1), 2.5)); box('ShopSign%d' % sx, m, (sx, 3.35, sz), (sx + 2.4, 3.5, sz + 0.6))
# parked cars
def make_car(name, hexc, loc, yaw=0.0, black=False):
    root = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(root); root.location = loc; root.rotation_euler = (0, 0, math.radians(yaw))
    m = S.mat(name + 'M', lin(hexc), .22, coat=.7, coat_rough=.1)
    def part(n, mt, lo, hi, b=0.12):
        o = box(n, mt, lo, hi, b); o.parent = root; return o
    part(name + 'B', m, (-2.0, -0.9, 0.35), (2.0, 0.9, 1.0), .16); part(name + 'C', m, (-0.8, -0.8, 0.95), (1.2, 0.8, 1.6), .18); part(name + 'G', glass, (-0.72, -0.82, 1.0), (1.12, 0.82, 1.52), .12)
    for sx in (-1.3, 1.3):
        for sy in (-0.9, 0.9):
            w_ = cylinder(name + 'W', tire, (sx, sy, 0.36), 0.38, 0.28, (math.radians(90), 0, 0)); w_.parent = root
    return root
for n_, (hx, x, y, yaw) in enumerate((('#1d2a4a', -30, -1.9, 180), ('#4a1d1d', -17, -1.9, 0), ('#3a3a40', 21, -1.95, 180), ('#1d3a2a', 14, -1.9, 0), ('#40361d', 24, -1.9, 180), ('#2a2a2e', -22, -1.9, 0), ('#1d3a4a', 33, -1.9, 0))): make_car('Park%d' % n_, hx, (x, y, 0), yaw)
# fences, trash cans, bushes, signs, debris
for x in range(-30, 56):
    if 2 < x < 5: continue
    box('Picket%d' % x, S.mat('Pk%d' % x, lin('#4a4540'), .8), (x + .3, -6.0, 0), (x + .45, -5.95, 1.2))
box('FenceRail1', S.mat('Rail', lin('#3a3530'), .8), (-30, -6.05, 0.3), (56, -5.9, 0.4)); box('FenceRail2', S.mat('Rail2', lin('#3a3530'), .8), (-30, -6.05, 0.9), (56, -5.9, 1.0))
canm = S.mat('Can', lin('#2b3b36'), .6, metal=.3)
for x, t_ in ((-16, 0), (-7.5, 1), (4.6, 0), (11, 0), (21, 1), (30, 0), (-26, 0)):
    c = cylinder('Can%d' % x, canm, (x, 3.1, 0.45), 0.32, 0.9); cylinder('CanLid%d' % x, pole, (x, 3.1, 0.94), 0.34, 0.06)
    if t_: c.rotation_euler = (math.radians(80), 0, 0); c.location = (x, 3.0, 0.3)
for n_, x in enumerate((-18, -11, -3.3, 6.5, 13, 19.5, 26, 32, -24, 40)):
    for j in range(2): sph('BushS%d_%d' % (n_, j), leaf, 0.55 + 0.12 * j).location = (x + 0.5 * j, 3.15, 0.5)
for n_, x in enumerate((-20, -9, 1, 8, 20, 29, 38, -30, 45)):
    for j in range(2): sph('BushN%d_%d' % (n_, j), leaf, 0.7 + 0.1 * j).location = (x + 0.6 * j, -5.2, 0.6)
stopm = S.mat('StopSign', (0.9, 0.1, 0.08), .5, emit=((0.9, 0.08, 0.05), 0.4))
cylinder('StopPole', pole, (11.5, 2.6, 1.3), 0.05, 2.6); cylinder('StopSign', stopm, (11.5, 2.5, 2.5), 0.4, 0.05, (math.radians(90), 0, 0), 8)
cylinder('StPole2', pole, (-14.5, 2.6, 1.5), 0.05, 3.0); box('StName', S.mat('StN', lin('#1d4a2a'), .5), (-15.5, 2.55, 2.8), (-13.5, 2.62, 3.15))
for n_ in range(60):
    x = rnd.uniform(-20, 40); y = rnd.choice([rnd.uniform(-2.2, 2.2), rnd.uniform(2.5, 3.4)]); sz = rnd.uniform(.08, .3)
    m = S.mat('Deb%d' % n_, lin(rnd.choice(['#8a8a80', '#5a4a3a', '#3a4a5a', '#7a7a7a'])), .8)
    o = box('Debris%d' % n_, m, (x, y, 0), (x + sz, y + sz * rnd.uniform(.5, 1.5), sz * .3 + 0.01)); o.rotation_euler = (0, 0, rnd.uniform(0, 3))
for n_ in range(5): cylinder('Cone%d' % n_, S.mat('ConeM', (1, .35, .05), .5), (rnd.uniform(-4, 18), rnd.uniform(-2, -1.8), 0.25), 0.15, 0.5)
# fog
if not A.no_fog:
    fogm = bpy.data.materials.new('Fog'); fogm.use_nodes = True; nt = fogm.node_tree
    for nn in list(nt.nodes): nt.nodes.remove(nn)
    vs = nt.nodes.new('ShaderNodeVolumeScatter'); vs.inputs['Density'].default_value = 0.018; vs.inputs['Anisotropy'].default_value = 0.35; vs.inputs['Color'].default_value = (0.55, 0.65, 0.85, 1)
    outn = nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(vs.outputs[0], outn.inputs['Volume'])
    fb = box('Fog', fogm, (-45, -20, 0), (65, 8, 9)); fb.display_type = 'WIRE'
# moon + ambient
sun = bpy.data.lights.new('Moon', 'SUN'); sun.energy = 0.6; sun.color = (0.55, 0.65, 1.0); so = bpy.data.objects.new('Moon', sun); bpy.context.collection.objects.link(so); so.rotation_euler = (math.radians(55), math.radians(10), math.radians(-40))
w = bpy.data.worlds.new('W'); w.use_nodes = True; w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.012, 0.02, 0.05, 1); w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0; scene.world = w
rl = bpy.data.lights.new('RoomLamp', 'POINT'); rl.energy = 220; rl.color = (1, 0.7, 0.4); rl.shadow_soft_size = 0.5; ro = bpy.data.objects.new('RoomLamp', rl); bpy.context.collection.objects.link(ro); ro.location = (-2.8, 6.0, 7.2)
wl = bpy.data.lights.new('WinSpill', 'AREA'); wl.energy = 700; wl.size = 1.6; wl.color = (1, 0.75, 0.4); wo = bpy.data.objects.new('WinSpill', wl); bpy.context.collection.objects.link(wo); wo.location = (-2.8, 4.6, 5.8); wo.rotation_euler = (math.radians(-90), 0, 0)
fl = bpy.data.lights.new('Fill', 'AREA'); fl.energy = 500; fl.size = 8; fl.color = (0.6, 0.7, 1); fo = bpy.data.objects.new('Fill', fl); bpy.context.collection.objects.link(fo); fo.location = (0, -10, 8); fo.rotation_euler = (math.radians(60), 0, 0)
# ---------- hero (noob rig, parts 1-2 palette)
exec(open(os.path.join(HERE, 'character_v3.py')).read())
def recolor(m, hexc):
    b = m.node_tree.nodes['Principled BSDF']; b.inputs['Base Color'].default_value = (*lin(hexc), 1)
recolor(skin, '#f5cd30'); recolor(shirt, '#3a5a8a'); recolor(legm, '#2b4fb8')
HV = dict(grip=0.0, gc=Vector((0, 0, 0)), gh=0.3, raise_=0.0, hand=None)
EX = {'scared': ((0, 0), (0.05, 0.008), 1.1, 'frown'), 'shock': ((0, 0), (0.06, 0.1), 1.3, None), 'pain': ((0, 0), (0.04, 0.01), 0.35, 'frown'), 'worry': ((0, 0), (0.05, 0.008), 1.0, 'flat'), 'sad': ((0, 0), (0.04, 0.01), 0.9, 'frown'), 'o': ((0, 0), (0.05, 0.1), 1.2, 'o')}
legs = [o for o in bpy.data.objects if o.name.startswith('Leg')]; legs.sort(key=lambda o: o.location.x)
PIV = {}
for sg, lg in zip((-1, 1), legs):
    pv = bpy.data.objects.new('Hip%d' % sg, None); bpy.context.collection.objects.link(pv); pv.parent = body; pv.location = (lg.location.x, 0, 0.0)
    lg.parent = pv; lg.location = (0, 0, lg.location.z - 0.0); PIV[sg] = pv
def pose(loc, yaw=0.0, s=0.7, lean=0.0, roll=0.0, ex='scared', raise_=0.0, legL=(0, 0, 0), legR=(0, 0, 0), zoff=0.0, hand=None):
    body.scale = (s, s, s); body.rotation_euler = (lean, roll, math.radians(yaw)); body.location = (loc[0], loc[1], loc[2] + 1.12 * s + zoff)
    PIV[-1].rotation_euler = legL; PIV[1].rotation_euler = legR
    e = EX[ex]; face_apply(e[0], e[1], e[2], mouth=e[3]); HV.update(grip=0.0, raise_=raise_, hand=hand); arm_len()
# ---------- camera
cd = bpy.data.cameras.new('Cam'); cd.sensor_fit = 'HORIZONTAL'; cd.dof.use_dof = False
cam = bpy.data.objects.new('Camera', cd); bpy.context.collection.objects.link(cam); tgt = bpy.data.objects.new('Look', None); bpy.context.collection.objects.link(tgt)
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'; scene.camera = cam
def shot(cpos, look, lens):
    cam.location = cpos; tgt.location = look; cd.lens = lens
# ---------- timeline (seconds, from the VO line starts), 30 fps, 72.5 s = 2175 frames
FPS = 30
def sm(x): x = max(0.0, min(1.0, x)); return x * x * (3 - 2 * x)
def lp(a, b, x): x = max(0.0, min(1.0, x)); return a + (b - a) * x
def lv(a, b, x): return tuple(lp(a[i], b[i], x) for i in range(len(a)))
def shake(t, amp): return Vector((math.sin(t * 61) * amp, math.sin(t * 47 + 1) * amp, math.sin(t * 53 + 2) * amp))
GY = 0.0
STEP = 0.9   # seconds per limp step
def limp_pose(t, t0, x, y, ex='pain', yaw=90, raise_=0.35):
    ph = ((t - t0) / STEP) % 1.0; sw = math.sin(ph * 2 * math.pi)
    legR = (-0.35 * sw + 0.05, 0, 0)                       # healthy leg: normal swing
    legL = (0.35 + 0.28 * max(0.0, math.sin(ph * 2 * math.pi + 1.6)) * -1 + 0.1, 0, 0.45)   # hurt leg: dragged behind, twisted foot
    bob = -0.05 * abs(sw)
    pose((x, y, 0.0), yaw, 0.7, lean=0.05, roll=0.03 * sw, ex=ex, raise_=raise_ + 0.1 * abs(sw), legL=legL, legR=legR, zoff=bob)
def run_pose(t, t0, loc, yaw, ex='scared'):
    sw = math.sin((t - t0) * 2 * math.pi * 2.6)
    pose(loc, yaw, 0.7, lean=0.25, ex=ex, raise_=0.3, legL=(0.8 * sw, 0, 0), legR=(-0.8 * sw, 0, 0), zoff=0.06 * abs(sw))
LY = (0.0, 1.35, 0.0)
def lying(ex='pain', yaw=160, loc=(-2.4, 1.3, 0.0), twist=1.0, hand=None, raise_=0.2):
    pose(loc, yaw, 0.7, roll=1.35, ex=ex, raise_=raise_, legL=(0.3, 0.5, 0.9 * twist), legR=(-0.2, 0, 0), zoff=-0.5, hand=hand)
HX0 = -2.4
def hero_x(t):   # walking along the road after standing up
    if t < 24.4: return HX0
    if t < 34.67: return HX0 + 0.28 * (t - 24.4)
    if t < 49.47: return HX0 + 0.28 * 10.27
    return HX0 + 0.28 * 10.27 + 1.3 * sm((t - 49.47) / 2.5)
def hero_y(t):
    if t < 25: return 1.3 - 1.5 * sm((t - 22.96) / 2.0)
    if t < 49.47: return -0.2
    return -0.2 - 1.9 * sm((t - 49.47) / 2.5)
CARPTS = [(34.0, 40.0), (39.8, 26.0), (46.8, 18.0), (49.5, 16.0), (55.7, 13.0), (58.4, 11.0), (60.5, 9.5), (62.5, 8.5), (80.0, 8.5)]
def car_x(t):
    for (a, xa), (b, xb) in zip(CARPTS, CARPTS[1:]):
        if t <= b: return lp(xa, xb, sm((t - a) / (b - a)) * 0.35 + 0.65 * (t - a) / (b - a))
    return CARPTS[-1][1]
door_objs = [bpy.data.objects[n] for n in ('Door', 'DoorGapL', 'DoorGapR')]
door_home = [o.location.copy() for o in door_objs]
BEAMS = [o for o in bpy.data.objects if o.name.startswith('Beam')]
def set_state(t):
    # defaults
    CAR.location = (car_x(t), 0.9, 0.0) if t >= 34.0 else (80, 0.9, 0)
    for b in BEAMS: b.hide_render = t < 34.0
    kick = 0.0
    if t < 19.3:
        kick = 0.05 if t < 5.25 else 0.11
        hit = (t % 0.9) < 0.12 if t < 5.25 else (t % 0.55) < 0.12
        for o, h in zip(door_objs, door_home): o.location = h + (Vector((-0.05 if hit else 0.0, 0, 0)))
    else:
        for o in door_objs: o.hide_render = True
    X = hero_x(t); Y = hero_y(t); u = lambda a, b: (t - a) / (b - a)
    sh = Vector((0, 0, 0))
    if t < 2.16:      # S1 bedroom wide
        pose((-3.6, 6.4, 4.0), 160, 0.7, lean=0.0, ex='scared', raise_=0.1); shot((-2.2, 8.8, 5.4), (-2.8, 4.8, 5.0), 30); sh = shake(t, kick)
    elif t < 3.81:    # S2 face close
        pose((-3.6, 6.4, 4.0), 0, 0.7, ex='scared', raise_=0.1); shot((-3.4 + 0.2 * u(2.16, 3.81), 4.0, 5.9), (-3.6, 6.4, 5.85), 40); sh = shake(t, kick)
    elif t < 5.25:    # S3 runs to the window
        y = lp(7.0, 4.6, u(3.81, 5.25)); run_pose(t, 3.81, (lp(-4.5, -2.8, u(3.81, 5.25)), y, 4.0), lp(150, 180, u(3.81, 5.25))); shot((-2.4, 8.7, 5.3), (-2.8, 4.8, 5.0), 30); sh = shake(t, kick)
    elif t < 8.02:    # S4 door pounding, hero cowers at window
        pose((-2.8, 4.6, 4.0), 135, 0.7, lean=0.12, ex='scared', raise_=0.2); shot((-2.6, 8.7, 5.3), (-1.9, 5.3, 5.0), 30); sh = shake(t, kick)
    elif t < 9.97:    # S5 climbs on the sill
        z = lp(4.0, 4.95, sm(u(8.02, 9.5))); y = lp(4.6, 3.3, sm(u(8.02, 9.5)))
        pose((-2.8, y, z), 0, 0.7, lean=0.2 * sm(u(8.5, 9.9)), ex='scared', raise_=0.3, legL=(-0.9 * sm(u(8.02, 9.0)), 0, 0), legR=(-0.9 * sm(u(8.02, 9.0)), 0, 0)); shot((-1.5, -1.8, 2.6), (-2.8, 3.3, 5.0), 30)
    elif t < 11.2:    # S6 jump
        v = u(9.97, 11.2); pose((-2.8, lp(3.3, 2.2, v), 4.95 + 0.7 * math.sin(v * math.pi) - 0.6 * v * v), 0, 0.7, lean=-0.1 * v, ex='shock', raise_=0.8, legL=(0.4, 0, 0), legR=(0.1, 0, 0)); shot((-1.8, -2.4, 3.8), (-2.8, 2.8, 4.5), 30)
    elif t < 13.11:   # S7 fall
        v = sm(u(11.4, 12.95)); pose((-2.8, lp(2.2, 1.6, v), lp(4.4, 0.0, v * v)), 0, 0.7, lean=lp(-0.1, -0.45, v), roll=0.2 * v, ex='shock', raise_=0.9, legL=(0.5, 0, 0.2), legR=(0.1, 0, 0)); shot((-1.8, -2.2, lp(3.5, 1.4, v)), (-2.8, 1.6, lp(3.5, 0.9, v)), 30)
    elif t < 14.39:   # S8 landing
        v = sm(u(13.11, 13.5)); pose((-2.5, 1.4, 0), 160, 0.7, roll=1.35 * v, ex='pain', raise_=0.3, legL=(0.3, 0.3, 0.2), legR=(-0.2, 0, 0), zoff=lp(0.0, -0.5, v)); shot((-1.0, -2.3, 0.9), (-2.4, 1.3, 0.5), 30); sh = shake(t, 0.04 * (1 - u(13.11, 14.0)))
    elif t < 16.4:    # S9 twist
        v = sm(u(14.6, 15.1)); lying(twist=v); shot((-2.9, -0.8, 0.8), (-2.4, 1.3, 0.35), 35); sh = shake(t, 0.03 if 14.6 < t < 14.8 else 0)
    elif t < 18.77:   # S10 bites hand
        pose_hand = Vector((-2.45, 0.95, 0.75)); lying(ex='pain', hand=pose_hand, raise_=0.3); shot((-2.3, -0.2, 0.95), (-2.45, 1.3, 0.62), 40)
    elif t < 21.6:    # S11 door breaks above
        lying(ex='pain'); shot((-1.0, -8.0, 0.8), (-2.8, 3.5, 4.4), 22); sh = shake(t, 0.06 if 19.1 < t < 19.7 else 0.0)
    elif t < 22.96:   # S12 had to move
        v = sm(u(21.6, 22.9)); lying(ex='pain', twist=1.0); shot((-3.0 + 0.4 * v, -1.8, 1.0), (-2.4, 1.3, 0.6), 32)
    elif t < 24.38:   # S13 stands
        v = sm(u(22.96, 24.3)); pose((HX0, lp(1.3, 1.0, v), 0.0), lp(160, 90, v), 0.7, lean=lp(0.0, 0.14, v), roll=lp(1.35, 0.0, v), ex='pain', raise_=0.3, legL=(0.4, 0.2, 0.9 * (1 - v) + 0.45 * v), legR=(-0.2, 0, 0), zoff=lp(-0.5, 0.0, v)); shot((-4.8, -3.2, 1.5), (-2.4, 1.0, 1.0), 30)
    elif t < 25.51:   # S14 first step
        limp_pose(t, 24.38, X, Y); shot((-2.0, -3.4, 1.3), (X + 0.2, Y, 1.1), 30)
    elif t < 29.30:   # S15 limp tracking
        limp_pose(t, 24.38, X, Y); shot((X + 3.0, -3.0, 1.2), (X, Y, 1.0), 30)
    elif t < 30.83:   # S16 empty street wide
        limp_pose(t, 24.38, X, Y); shot((X - 7.0, -2.2, 1.6), (X + 6.0, 0.3, 1.5), 28)
    elif t < 33.19:   # S17 pan details, hero walking
        limp_pose(t, 24.38, X, Y); shot((X + 2.0, 2.0, 1.4 + 0.3 * u(30.83, 33.19)), (X + 7.0 - 5 * u(30.83, 33.19), 3.5, 1.3), 30)
    elif t < 34.67:   # S18 face worried
        limp_pose(t, 24.38, X, Y, ex='worry'); shot((X + 1.4, Y - 2.2, 1.8), (X, Y, 1.7), 45)
    elif t < 36.51:   # S19 stops, looks at the far end
        pose((X, Y, 0), 90, 0.7, lean=0.1, ex='scared', raise_=0.2, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X - 4.0, Y - 2.2, 1.5), (X + 8.0, 0.5, 1.3), 32)
    elif t < 37.68:   # S20 headlights close-ish
        pose((X, Y, 0), 90, 0.7, ex='scared', raise_=0.2, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X + 8.0, -2.0, 1.2), (car_x(t) , 0.9, 0.7), 60)
    elif t < 39.82:   # S21 headlights end of road, wide
        pose((X, Y, 0), 90, 0.7, ex='scared', raise_=0.2, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X - 5.0, -3.0, 1.5), (X + 10.0, 0.6, 1.2), 32)
    elif t < 42.35:   # S22 car rolling, side
        pose((X, Y, 0), 90, 0.7, ex='scared', raise_=0.2, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X - 3.5, -2.0, 0.9), (X + 16.0, 0.8, 1.2), 30)
    elif t < 44.51:   # S23 no honk: car front
        pose((X, Y, 0), 90, 0.7, ex='scared', raise_=0.2, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((car_x(t) - 7.0, -0.3, 0.9), (car_x(t), 0.9, 0.8), 36)
    elif t < 46.82:   # S24 lights sweep over hero small
        pose((X, Y, 0), 90, 0.7, ex='scared', raise_=0.2, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X - 3.0, -3.4, 1.4), (X + 3.5, 0.5, 1.2), 30)
    elif t < 49.47:   # S25 can't outrun: looks at leg then at car
        look = 90 + 70 * sm(u(46.82, 47.8)) - 70 * sm(u(48.3, 49.2)); pose((X, Y, 0), 90, 0.7, lean=0.1, ex='scared', raise_=0.2, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X + 1.0, -3.0, 1.4), (X, Y, 1.2), 34)
    elif t < 51.01:   # S26 tree reveal
        pose((X, Y, 0), 45, 0.7, ex='worry', raise_=0.2, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X - 3.5, 1.2, 1.6), (3.2, -3.4, 2.6), 28)
    elif t < 52.84:   # S27 walks to the tree
        limp_pose(t, 49.47, X, Y, ex='worry', yaw=lp(90, 0, u(49.47, 52.0))); shot((X - 2.5, Y + 2.8, 1.5), (3.2, -3.0, 1.4), 30)
    elif t < 55.73:   # S28 hand starts to wave
        v = sm(u(52.84, 54.5)); pose((X, Y, 0), 90, 0.7, ex='scared', raise_=0.2 + 0.7 * v, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X + 4.0, Y + 0.3, 1.5), (X, Y, 1.5), 34)
    elif t < 58.45:   # S29 driver may help, car approaches behind
        v = 0.9 - 0.2 * sm(u(55.73, 57.5)); pose((X, Y, 0), 90, 0.7, ex='worry', raise_=v, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X + 5.5, -3.2, 1.5), (X - 1.0, Y, 1.4), 32)
    elif t < 60.48:   # S30 doubt close face
        pose((X, Y, 0), 0, 0.7, ex='scared', raise_=0.15, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X + 0.3, Y - 2.4, 2.0), (X, Y, 1.75), 45)
    elif t < 62.34:   # S31 car slows, stops, wide
        pose((X, Y, 0), 90, 0.7, ex='scared', raise_=0.15, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X - 2.0, -3.6, 1.4), (X + 5.0, 0.6, 1.0), 30)
    elif t < 65.50:   # S32 face front
        pose((X, Y, 0), 0, 0.7, ex='scared', raise_=0.15, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X + 0.2, Y - 2.6, 2.0), (X, Y, 1.7), 40)
    else:             # S33 vote hold
        pose((X, Y, 0), 0, 0.7, ex='scared', raise_=0.15, legL=(0.2, 0, 0.45), legR=(-0.1, 0, 0)); shot((X + 0.2, Y - 3.0 + 0.4 * sm(u(65.5, 72.5)), 2.0), (X, Y, 1.6), 40)
    cam.location += sh
    # car lights flicker on the lit window near the hero at the doubt beat
S.setup_render(scene, A.res, A.samples); scene.view_settings.view_transform = 'AgX'
def render_t(t, path):
    set_state(t); scene.view_settings.exposure = -0.9 if t < 8.0 else 0.6
    scene.render.filepath = path; bpy.ops.render.render(write_still=True, scene=scene.name)
out = A.out_dir.rstrip('/')
if A.t >= 0: render_t(A.t, '%s/t_%06.2f.png' % (out, A.t))
else:
    for f in range(A.frames[0], A.frames[1] + 1): render_t(f / FPS, '%s/f_%04d.png' % (out, f))
