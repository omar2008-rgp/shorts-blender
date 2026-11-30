"""Short 2: What's inside the Mystery Box. Builds the whole scene and animation from code (same look as ice.py).
Run (any chunk):  blender -b -P template/mystery.py -- --frames A B --out-dir out/plate --res 1080 1920 --samples 96 --no-hud
HUD overlay only: blender -b -P template/mystery.py -- --frames 0 746 --out-dir out/hud --res 1080 1920 --hud-only
Timeline (30 fps): silent beat 0-6.0 s (he lines the boxes up), VO starts at T0 = 6.0 s, total 24.9 s = 747 frames (0..746).
"""
import bpy, sys, os, math, json, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 746]); ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920]); ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--device', default='CPU'); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--save-blend', default=''); ap.add_argument('--no-hud', action='store_true'); ap.add_argument('--hud-only', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res; S.A.device = A.device
FPS = 30; T0 = 6.0; STAGES = ['$1', '$10', '$100', '$1000']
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
HV = dict(grip=0.0, gc=Vector((0, 0, 0)), gh=0.3, raise_=0.0)
def face_apply(br, mo, ey):
    FACE['BrowL'].rotation_euler = (0, 0, -abs(br[0]) if br[0] > 0 else abs(br[0])); FACE['BrowR'].rotation_euler = (0, 0, -br[1] if br[1] < 0 else -abs(br[1]))
    FACE['BrowL'].location.z = FZ + 0.15 + (0.04 if br[0] < 0 else 0); FACE['BrowR'].location.z = FZ + 0.15 + (0.04 if br[1] < 0 else 0)
    for s_ in 'LR':
        FACE['Eye' + s_].scale = (0.075 * ey, 0.012, 0.095 * ey); FACE['Pup' + s_].scale = (0.03, 0.008, 0.04)
    FACE['Mouth'].scale = (mo[0], 0.01, mo[1]); FACE['Tongue'].scale = (mo[0] * 0.6, 0.008, mo[1] * 0.55) if mo[1] > 0.1 else (0.0001, 0.0001, 0.0001)
EXPR = {'focus': ((0.15, -0.15), (0.05, 0.01), 1.0), 'shock': ((-0.45, -0.45), (0.11, 0.14), 1.55), 'blank': ((0.0, 0.0), (0.05, 0.008), 0.9),
        'confused': ((-0.2, 0.3), (0.04, 0.02), 1.2), 'awe': ((-0.5, -0.5), (0.09, 0.1), 1.5), 'smirk': ((0.0, 0.35), (0.07, 0.012), 1.0)}
EXPR_T = [(0, 'focus'), (T0 + 1.25, 'shock'), (T0 + 3.3, 'blank'), (T0 + 6.4, 'confused'), (T0 + 9.8, 'awe'), (T0 + 14.0, 'smirk')]
def arm_len():
    bpy.context.view_layer.update(); th = 0.22 * body.scale.x
    for a_, h_, rs, sg in ((armR, handR, (0.58, 0, 1.05), 1), (armL, handL, (-0.58, 0, 1.05), -1)):
        a_.location = body.matrix_world @ Vector(rs)
        rh = Vector((0.85, -0.45, 0.85)).lerp(Vector((1.0, -0.25, 2.5)), HV['raise_']); rh.x *= sg
        rest = body.matrix_world @ rh; gp = HV['gc'] + Vector((sg * (HV['gh'] + 0.07), 0, 0))
        h_.location = rest.lerp(gp, HV['grip'])
        bpy.context.view_layer.update(); a_.scale = ((h_.matrix_world.translation - a_.location).length, th, th)
# ---------------- boxes
GR = -1.4; HS = [0.175, 0.25, 0.375, 0.55]; SX = [-1.7, -1.025, -0.15, 1.025]
LAND = [1.5, 2.6, 3.7, 4.8]; ST = [0.0, 1.55, 2.65, 3.75]; SY = -0.35
OPEN = [(T0 + 1.25, 0.18), (T0 + 3.45, 0.18), (T0 + 6.45, 0.2), (T0 + 9.95, 1.3)]
bcol = [(0.62, 0.42, 0.22), (0.05, 0.45, 0.5), (0.75, 0.1, 0.08), (0.02, 0.02, 0.025)]
BOX = []
gold = S.mat('Gold', (1.0, 0.68, 0.16), 0.3, metal=1.0, coat=0.3, coat_rough=0.08); _gb = gold.node_tree.nodes['Principled BSDF']; _gb.inputs['Emission Color'].default_value = (1.0, 0.6, 0.1, 1); _gb.inputs['Emission Strength'].default_value = 0.15; lapis = S.mat('Lapis', (0.03, 0.09, 0.5), 0.3, metal=0.2, coat=0.4)
kohl = S.mat('Kohl', (0.01, 0.01, 0.012), 0.35); TAG = S.mat('TagPlate', (0.03, 0.03, 0.035), 0.35)
LBLM = S.mat('TagWhite', (1, 1, 1), 0.3); LBLM.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 1, 1, 1); LBLM.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.8
HOLE = S.mat('Hole', (0.005, 0.005, 0.006), 0.8)
fnt = bpy.data.fonts.load(os.path.join(HERE, 'fonts', 'NotoSans-Bold.ttf'))
for i in range(4):
    h = HS[i]; m_ = S.mat('Box%d' % i, bcol[i], 0.5 if i < 3 else 0.18, coat=0.2 if i < 3 else 0.7)
    root = bpy.data.objects.new('Box%d' % i, None); bpy.context.collection.objects.link(root)
    b = cube('BoxBody%d' % i, m_, 0.06); b.scale = (h, h, h); b.parent = root
    hole = cube('Hole%d' % i, HOLE, 0.001); hole.scale = (h * 0.86, h * 0.86, 0.004); hole.location = (0, 0, h + 0.003); hole.parent = root
    hinge = bpy.data.objects.new('Hinge%d' % i, None); bpy.context.collection.objects.link(hinge); hinge.parent = root; hinge.location = (0, h, h)
    lid = cube('Lid%d' % i, m_, 0.04); lid.scale = (h * 1.03, h * 1.03, h * 0.12); lid.location = (0, -h * 1.03, h * 0.12); lid.parent = hinge
    plate = cube('Plate%d' % i, TAG, 0.02); plate.scale = (h * 0.78, 0.008, h * 0.36); plate.location = (0, -h - 0.004, -h * 0.1); plate.parent = root
    cu = bpy.data.curves.new('Tag%d' % i, 'FONT'); cu.body = STAGES[i]; cu.font = fnt; cu.size = h * 0.62 * (1 if i < 3 else 0.82); cu.extrude = 0.008; cu.align_x = 'CENTER'; cu.align_y = 'CENTER'
    tg_ = bpy.data.objects.new('Tag%d' % i, cu); bpy.context.collection.objects.link(tg_); tg_.data.materials.append(LBLM); tg_.parent = root
    tg_.location = (0, -h - 0.012, -h * 0.1); tg_.rotation_euler = (math.pi / 2, 0, 0)
    if i == 3:
        for sx_ in (-1, 1):
            tr = cube('Trim%d' % sx_, gold, 0.01); tr.scale = (0.015, h * 1.01, h * 1.01); tr.location = (sx_ * h, 0, 0); tr.parent = root
    BOX.append(dict(root=root, hinge=hinge, h=h, parts=[b, hole, lid, plate, tg_] + ([c for c in root.children_recursive if c.name.startswith('Trim')])))
# ---------------- props
fly = bpy.data.objects.new('Fly', None); bpy.context.collection.objects.link(fly); fly.scale = (6.0, 6.0, 6.0)
flyb = sph('FlyBody', kohl, 0.016, 12); flyb.scale = (1.5, 0.8, 0.8); flyb.parent = fly; flyh = sph('FlyHead', kohl, 0.011, 10); flyh.location = (-0.022, 0, 0); flyh.parent = fly
WING = S.mat('Wing', (0.8, 0.85, 0.9), 0.2); WING.node_tree.nodes['Principled BSDF'].inputs['Alpha'].default_value = 0.35
wings = []
for sg in (-1, 1):
    w_ = sph('Wing', WING, 0.02, 8); w_.scale = (1.8, 0.7, 0.1); w_.location = (0.0, sg * 0.018, 0.012); w_.parent = fly; wings.append((w_, sg))
pen = bpy.data.objects.new('Pen', None); bpy.context.collection.objects.link(pen)
penb = S.mat('PenBlue', (0.05, 0.15, 0.7), 0.3, coat=0.5); pens = S.mat('PenSilver', (0.8, 0.8, 0.85), 0.2, metal=1.0)
def pcyl(name, mat, r, d, z):
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=r, depth=d, location=(0, 0, z)); o = bpy.context.active_object; o.name = name; o.data.materials.append(mat); S.smooth(o); o.parent = pen; return o
pcyl('PenBody', penb, 0.02, 0.3, 0.0); pcyl('PenCap', pens, 0.022, 0.05, 0.14); bpy.ops.mesh.primitive_cone_add(vertices=24, radius1=0.02, radius2=0.004, depth=0.05, location=(0, 0, -0.175)); _c = bpy.context.active_object; _c.data.materials.append(pens); _c.parent = pen
pcyl('PenClip', pens, 0.005, 0.1, 0.12).location.x = 0.024
shoe = bpy.data.objects.new('Sneaker', None); bpy.context.collection.objects.link(shoe)
red = S.mat('ShoeRed', (0.85, 0.05, 0.04), 0.4, coat=0.3); wht = S.mat('ShoeWhite', (0.95, 0.95, 0.93), 0.5); blk = S.mat('ShoeBlack', (0.02, 0.02, 0.025), 0.5); shoe.scale = (0.9, 0.9, 0.9)
def sp(name, mat, size, loc, rot=(0, 0, 0), bev=0.02):
    o = cube(name, mat, bev); o.scale = size; o.location = loc; o.rotation_euler = rot; o.parent = shoe; return o
sp('Outsole', blk, (0.27, 0.11, 0.012), (0, 0, 0.012), bev=0.005); sp('Sole', wht, (0.26, 0.105, 0.03), (0, 0, 0.05), bev=0.02); sp('Heel', wht, (0.1, 0.095, 0.1), (0.14, 0, 0.17), bev=0.04); sp('Mid', wht, (0.12, 0.095, 0.07), (-0.02, 0, 0.14), bev=0.04); sp('HeelTab', red, (0.04, 0.1, 0.05), (0.2, 0, 0.2), bev=0.01)
sp('Toe', red, (0.1, 0.098, 0.06), (-0.17, 0, 0.12), bev=0.04); sp('Collar', wht, (0.07, 0.1, 0.02), (0.15, 0, 0.255), bev=0.01); sp('Tongue', wht, (0.05, 0.06, 0.07), (0.02, 0, 0.2), (0, -0.5, 0), 0.015)
for i_ in range(3): sp('Lace%d' % i_, blk, (0.012, 0.085, 0.008), (-0.07 + i_ * 0.05, 0, 0.215 - i_ * 0.012), (0, -0.4, 0), 0.003)
sp('Stripe', red, (0.1, 0.1, 0.018), (0.0, 0, 0.15), (0, -0.2, 0), 0.005)
lt = bpy.data.curves.new('LeftL', 'FONT'); lt.body = 'L'; lt.font = fnt; lt.size = 0.12; lt.extrude = 0.004; lt.align_x = 'CENTER'; lt.align_y = 'CENTER'
lo = bpy.data.objects.new('LeftL', lt); bpy.context.collection.objects.link(lo); lo.data.materials.append(LBLM); lo.parent = shoe; lo.location = (0.14, -0.108, 0.2); lo.data.materials.clear(); lo.data.materials.append(blk); lo.rotation_euler = (math.pi / 2, 0, 0)
mask = bpy.data.objects.new('Mask', None); bpy.context.collection.objects.link(mask)
def mp(name, mat, size, loc, rot=(0, 0, 0), bev=0.02, s_=False):
    o = sph(name, mat, 1.0, 20) if s_ else cube(name, mat, bev); o.scale = size; o.location = loc; o.rotation_euler = rot; o.parent = mask; return o
mp('Nemes', gold, (0.38, 0.22, 0.46), (0, 0.1, 0.12), bev=0.08); mp('Face', gold, (0.24, 0.16, 0.32), (0, -0.1, 0.0), bev=0.07); mp('Chin', gold, (0.16, 0.12, 0.1), (0, -0.1, -0.3), bev=0.05)
for sg in (-1, 1):
    mp('Lappet', gold, (0.09, 0.2, 0.38), (sg * 0.3, 0.0, -0.18), (0, 0, sg * 0.12), bev=0.04)
    for k in range(5): mp('LapStripe', lapis, (0.092, 0.202, 0.025), (sg * (0.3 + 0.012 * k * 0), 0.0, -0.05 - k * 0.14 * 0.55), (0, 0, sg * 0.12), 0.005)
    mp('Eye', mp.__globals__['white_'], (0.045, 0.012, 0.03), (sg * 0.1, -0.265, 0.08), s_=True); mp('Kohl', kohl, (0.07, 0.01, 0.014), (sg * 0.1, -0.268, 0.08), (0, 0, sg * -0.15), 0.004)
    mp('Brow', lapis, (0.08, 0.012, 0.014), (sg * 0.1, -0.268, 0.15), (0, 0, sg * 0.15), 0.004)
for k in range(5): mp('Band%d' % k, lapis, (0.3, 0.012, 0.02), (0, -0.22, 0.4 - k * 0.07), bev=0.004)
mp('Nose', gold, (0.035, 0.05, 0.08), (0, -0.28, -0.04), bev=0.02); mp('Mouth', kohl, (0.06, 0.008, 0.012), (0, -0.265, -0.16), bev=0.003)
mp('Beard', gold, (0.05, 0.05, 0.22), (0, -0.14, -0.5), bev=0.02)
for k in range(4): mp('BeardS', lapis, (0.052, 0.052, 0.018), (0, -0.14, -0.4 - k * 0.1), bev=0.004)
mp('Cobra', gold, (0.035, 0.035, 0.09), (0, -0.25, 0.5), bev=0.01); mp('CobraEye', lapis, (0.012, 0.012, 0.012), (0, -0.285, 0.52), bev=0.002)
mp('Collar', gold, (0.46, 0.2, 0.12), (0, 0.0, -0.62), bev=0.05)
for k in range(3): mp('CollarS', lapis, (0.34 - k * 0.05, 0.202, 0.018), (0, -0.0, -0.58 - k * 0.04), bev=0.004)
mask.scale = (1.0, 1.0, 1.0)
# reveal lights + glow cards so the gold reads as gold
mspot = bpy.data.lights.new('MaskSpot', 'SPOT'); mspot.energy = 0; mspot.spot_size = math.radians(50); mspot.spot_blend = 0.7; mspot.color = (1.0, 0.85, 0.6)
mspo = bpy.data.objects.new('MaskSpot', mspot); bpy.context.collection.objects.link(mspo); mspo.location = (1.025, -2.2, 1.4); mspo.rotation_euler = (math.radians(55), 0, 0)
CARD = S.mat('Card', (1, 1, 1), 0.5); CARD.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value = (1, 0.95, 0.85, 1); CARD.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value = 0.3
for sx_ in (-1, 1):
    bpy.ops.mesh.primitive_plane_add(size=1.2, location=(1.025 + sx_ * 1.5, -1.8, 0.2), rotation=(math.pi / 2, 0, sx_ * 0.9)); cd_ = bpy.context.active_object; cd_.name = 'GlowCard'; cd_.data.materials.append(CARD); cd_.visible_camera = False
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
SEG = [(T0, T0 + 3.3), (T0 + 3.3, T0 + 6.3), (T0 + 6.3, T0 + 9.8), (T0 + 9.8, T0 + 14.0)]
CAMK = [(0.0, (-0.15, -6.3, 0.2), (-0.15, 0.0, 0.2)), (5.0, (-0.15, -6.2, 0.2), (-0.15, 0.0, 0.2)), (6.2, (-0.15, -5.9, 0.25), (-0.15, 0.0, 0.25)),
        (T0 + 10.0, (-0.15, -5.9, 0.25), (-0.15, 0.0, 0.25)), (T0 + 11.5, (-0.1, -5.6, 0.35), (-0.1, 0.0, 0.35)), (T0 + 13.8, (-0.05, -5.5, 0.4), (-0.05, 0.0, 0.4)),
        (T0 + 14.6, (-0.15, -5.6, 0.2), (-0.15, 0.0, 0.2)), (T0 + 19.2, (-0.15, -5.2, 0.05), (-0.15, 0.0, 0.05))]
def hid(o, f):
    o.hide_render = f
    for c in o.children_recursive: c.hide_render = f
def set_state(t):
    # ---- character
    cur = max([i for i in range(4) if t >= ST[i]] or [0])
    bxx = pw(t, [(0, -1.2)] + [(LAND[i], SX[i] * 0.8) for i in range(4)] + [(5.9, 0.2), (T0 + 13.8, 0.2), (T0 + 15.0, -0.5)])
    body.scale = (1.5, 1.5, 1.5); body.location = (bxx, pw(t, [(0, 0.9), (4.9, 0.9), (5.8, 1.5)]), GR); body.rotation_euler = (0, 0, 0)
    ex = EXPR_T[0][1]
    for tt, nm in EXPR_T:
        if t >= tt: ex = nm
    face_apply(*EXPR[ex]); HV['raise_'] = hsm((t - (T0 + 11.9)) / 0.5) * (1 - hsm((t - (T0 + 14.0)) / 0.4))
    # ---- boxes: carried in, set down, lids pop
    HV['grip'] = 0.0
    for i, B in enumerate(BOX):
        h = B['h']; st = ST[i]; root = B['root']
        vis = t >= st
        for p in B['parts'] + [B['hinge']]:
            if p.type != 'EMPTY': p.hide_render = not vis
        if not vis: continue
        slot = Vector((SX[i], SY, GR + h)); u = (t - st) / (LAND[i] - st)
        if t < LAND[i]:
            start = Vector((SX[i] * 0.8, SY + 0.45, GR + h + 0.9)); e = hsm(u); p_ = start.lerp(slot, e); p_.z += 0.35 * math.sin(math.pi * e)
            sc = 0.35 + 0.65 * hsm((t - st) / 0.12); HV['grip'] = max(HV['grip'], hsm((t - st) / 0.2)); HV['gc'] = p_; HV['gh'] = h
        else:
            p_ = slot.copy(); dt = t - LAND[i]; p_.z += 0.03 * math.exp(-dt * 10) * abs(math.sin(dt * 25)); sc = 1.0
            if dt < 0.35 and cur == i: HV['grip'] = max(HV['grip'], 1 - hsm(dt / 0.3)); HV['gc'] = slot; HV['gh'] = h
        root.location = p_; root.scale = (sc, sc, sc)
        to, td = OPEN[i]; ang = math.radians(115) * hsm((t - to) / td); B['hinge'].rotation_euler = (-ang, 0, 0)
        if i == 3 and to < t < to + td: root.rotation_euler = (0, 0, 0.012 * math.sin(t * 60))
        elif i == 0 and T0 + 16.9 <= t < T0 + 17.1 or (i == 0 and T0 + 16.35 <= t < T0 + 16.5):
            root.rotation_euler = (0, 0, 0.05 * math.sin(t * 90))
        else: root.rotation_euler = (0, 0, 0)
    arm_len()
    # ---- fly: out of box 1, darts away; comes back at the end and lands on the box
    b0 = BOX[0]['root'].location; ftop = Vector((SX[0], SY - 0.1, GR + 2 * HS[0] + 0.02)); fo = T0 + 1.3
    hid(fly, True)
    if fo <= t < fo + 1.7:
        u = (t - fo) / 1.7
        if u < 0.4: ang = u * 40; pos = ftop + Vector((0.12 * math.cos(ang), 0.1 * math.sin(ang), 0.1 + 0.4 * u + 0.06 * math.sin(ang * 2)))
        else: v = (u - 0.4) / 0.6; pos = ftop + Vector((0.12 + 2.4 * v * v * 3, 0.1 - 0.8 * v, 0.26 + 1.6 * v ** 1.3 + 0.1 * math.sin(v * 30))); pos.x += 0.1
        hid(fly, False); fly.location = pos; fly.rotation_euler = (0, 0, math.radians(30) + (0 if u < 0.4 else 0.6))
    elif T0 + 14.2 <= t < T0 + 15.4:
        u = (t - (T0 + 14.2)) / 1.2; land = ftop + Vector((0.0, -0.12, 0.05)); s0 = land + Vector((-1.8, -0.5, 1.4)); pos = s0.lerp(land, hsm(u)) + Vector((0, 0, 0.08 * math.sin(u * 25) * (1 - u)))
        hid(fly, False); fly.location = pos; fly.rotation_euler = (0, 0, 0.3)
    elif t >= T0 + 15.4:
        hid(fly, False); hop = 0.012 * max(0.0, math.sin((t - T0) * 6)) ** 8; fly.location = ftop + Vector((0.0, -0.12, 0.05 + hop)); fly.rotation_euler = (0, 0, 0.3 + 0.05 * math.sin(t * 3))
    for w_, sg in wings:
        fl = (t < T0 + 15.4) and not (T0 + 15.4 <= t); w_.rotation_euler = (sg * (0.9 if int(t * FPS) % 2 else 0.2) if (not fly.hide_render) and (fo <= t < fo + 1.7 or T0 + 14.2 <= t < T0 + 15.4) else sg * 0.25, 0, 0)
    # ---- pen: rises out of box 2, drops on the table on "dry"
    p2 = Vector((SX[1], SY, GR + 2 * HS[1])); pt = T0 + 4.2; hid(pen, True)
    if pt <= t:
        hid(pen, False)
        if t < T0 + 5.35: u = hsm((t - pt) / 0.5); pen.location = p2 + Vector((0.0, 0.0, -0.12 + 0.32 * u)); pen.rotation_euler = (0.35 * math.sin(t * 5) * u, 0.12, 0.0)
        else:
            dt = t - (T0 + 5.35); y0 = SY - 0.9 * min(1.0, dt / 0.45); z_ = p2.z + 0.2 - (p2.z + 0.2 - (GR + 0.02)) * min(1.0, (dt / 0.45) ** 2)
            bn = 0.03 * abs(math.sin((dt - 0.45) * 14)) * math.exp(-(dt - 0.45) * 5) if dt > 0.45 else 0.0
            pen.location = Vector((SX[1] + 0.05 * min(1.0, dt), y0, z_ + bn)); pen.rotation_euler = (math.radians(90) * min(1.0, dt / 0.45) + 0.2 * min(1.0, dt / 0.45), 0.0, 0.5 * min(1.0, dt / 0.45))
    # ---- sneaker: rises out of box 3, flops onto the table on "left foot"
    p3 = Vector((SX[2], SY, GR + 2 * HS[2])); stt = T0 + 7.5; hid(shoe, True)
    if stt <= t:
        hid(shoe, False)
        if t < T0 + 8.9: u = hsm((t - stt) / 0.7); shoe.location = p3 + Vector((0.0, 0.0, -0.25 + 0.45 * u)); shoe.rotation_euler = (0.0, 0.0, math.radians(180) * u + 0.15 * math.sin(t * 3))
        else:
            dt = t - (T0 + 8.9); e = min(1.0, dt / 0.4); z_ = lerp(p3.z + 0.2, GR, e * e); bn = 0.05 * abs(math.sin((dt - 0.4) * 12)) * math.exp(-(dt - 0.4) * 5) if dt > 0.4 else 0.0
            shoe.location = Vector((SX[2] - 0.2 * e, SY - 1.9 * e, z_ + bn)); shoe.rotation_euler = (0.0, 0.0, math.radians(180) * (1 - e) )
    # ---- mask: rises slowly out of box 4, sways, lit
    p4 = Vector((SX[3], SY, GR + 2 * HS[3])); mt = T0 + 11.3; hid(mask, True)
    if mt <= t:
        hid(mask, t > T0 + 14.35); u = hsm((t - mt) / 1.6); u *= 1 - hsm((t - (T0 + 14.0)) / 0.4); mask.location = p4 + Vector((0.0, -0.3, -0.5 + 1.75 * u)); mask.rotation_euler = (math.radians(-8) * u, 0.0, 0.07 * math.sin((t - mt) * 1.6) * u); mask.scale = (1.5, 1.5, 1.5)
    mspot.energy = 200 * hsm((t - (T0 + 10.9)) / 1.0) * (1 - hsm((t - (T0 + 14.4)) / 1.2))
    # ---- camera
    ts_ = [k[0] for k in CAMK]; k0 = 0
    for k in range(len(CAMK) - 1):
        if t >= CAMK[k][0]: k0 = k
    a, b = CAMK[k0], CAMK[min(k0 + 1, len(CAMK) - 1)]; u = hsm((t - a[0]) / max(1e-6, b[0] - a[0])) if b is not a else 0.0
    cam.location = Vector(a[1]).lerp(Vector(b[1]), u); ft_.location = Vector(a[2]).lerp(Vector(b[2]), u); cd.dof.aperture_fstop = 7.0
    # ---- HUD
    for i, s_ in enumerate(STAGES):
        on_ = SEG[i][0] <= t < SEG[i][1] or (i == 0 and t >= T0 + 14.0)
        hud.objects['T' + s_].hide_render = on_; GOLD_T[s_].hide_render = not on_
        pr_ = (t - SEG[i][0]) / (SEG[i][1] - SEG[i][0]) if on_ and t < T0 + 14.0 else (1.0 if on_ else 0.0)
        fo_ = hud.objects['Fill%d' % i]; fo_.scale.x = max(0.001, min(1.0, pr_)); fo_.hide_render = not on_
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
