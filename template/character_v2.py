import math
# Character v2 (same colours/series look, better face, hands, materials). Exec'd by the scene scripts after cube/sph/S are defined.
def _ssm(m, w=0.25, rad=(0.9, 0.35, 0.15)):
    b = m.node_tree.nodes.get('Principled BSDF')
    try: b.inputs['Subsurface Weight'].default_value = w; b.inputs['Subsurface Radius'].default_value = rad
    except Exception: pass
skin = S.mat('BlockSkin', (0.95, 0.66, 0.03), 0.5, coat=0.12); _ssm(skin, 0.22, (0.9, 0.4, 0.1)); shirt = S.mat('BlockShirt', (0.05, 0.25, 0.8), 0.7)
black = S.mat('FaceInk', (0.01, 0.01, 0.012), 0.5); white_ = S.mat('EyeWhite', (0.97, 0.97, 0.97), 0.25, coat=0.6, coat_rough=0.03)
legm = S.mat('BlockLegs', (0.18, 0.42, 0.2), 0.7)
iris = S.mat('Iris', (0.22, 0.12, 0.05), 0.2, coat=0.7, coat_rough=0.02); brow = S.mat('BrowInk', (0.05, 0.025, 0.01), 0.6)
blush = S.mat('Blush', (0.98, 0.5, 0.3), 0.6)
hi = S.mat('EyeHi', (1, 1, 1), 0.2); _hb = hi.node_tree.nodes['Principled BSDF']; _hb.inputs['Emission Color'].default_value = (1, 1, 1, 1); _hb.inputs['Emission Strength'].default_value = 3.0
def addbump(m, sc, st):
    n = m.node_tree.nodes; l = m.node_tree.links; b = n.get('Principled BSDF')
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = sc; nz.inputs['Detail'].default_value = 5; bp = n.new('ShaderNodeBump'); bp.inputs['Strength'].default_value = st; bp.inputs['Distance'].default_value = 0.01
    l.new(nz.outputs['Fac'], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
addbump(skin, 260, 0.05); addbump(shirt, 400, 0.3); addbump(legm, 400, 0.3)
CY = 0.75
def blk(name, mat, size, loc, bev=0.025, par=None, seg=None):
    c = cube(name, mat, bev); c.scale = size; c.location = loc
    if seg: c.modifiers['B'].segments = seg
    if par: c.parent = par
    return c
body = bpy.data.objects.new('CharRig', None); bpy.context.collection.objects.link(body); body.location = (0, CY, -1.4)
tor = blk('Torso', shirt, (0.55, 0.28, 0.55), (0, 0, 0.62), 0.26, body, 8)
for v in tor.data.vertices:
    if v.co.z > 0: v.co.x *= 0.8; v.co.y *= 0.88
for sg in (-1, 1):
    sh_ = sph('Shoulder', shirt, 1.0, 20); sh_.scale = (0.2, 0.2, 0.2); sh_.location = (sg * 0.47, 0, 1.0); sh_.parent = body
    lg = blk('Leg', legm, (0.24, 0.24, 0.36), (sg * 0.26, 0, -0.28), 0.3, body, 8)
    sh2 = blk('Shoe', S.mat('Shoe', (0.1, 0.1, 0.12), 0.5), (0.26, 0.33, 0.07), (sg * 0.26, -0.06, -0.62), 0.5, body, 6)
blk('Hem', shirt, (0.5, 0.27, 0.04), (0, 0, 0.1), 0.3, body, 6)
trp = sph('Trap', shirt, 1.0, 24); trp.scale = (0.4, 0.2, 0.12); trp.location = (0, 0, 1.12); trp.parent = body
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=0.1, depth=0.22, location=(0, 0, 1.2)); nk = bpy.context.active_object; nk.name = 'Neck'; nk.data.materials.append(skin); S.smooth(nk); nk.parent = body
headrig = bpy.data.objects.new('HeadRig', None); bpy.context.collection.objects.link(headrig); headrig.parent = body; headrig.location = (0, 0, 1.2); headrig.scale = (1.22, 1.22, 1.22)
head = sph('Head', skin, 1.0, 48); head.scale = (0.37, 0.31, 0.36); head.location = (0, 0, 0.36); head.parent = headrig
cap = blk('Jaw', skin, (0.3, 0.27, 0.2), (0, -0.01, 0.2), 0.8, headrig, 10)
FACE = {}
def fpart(name, mat, size, loc, sph_=False, par=None):
    if sph_: o = sph(name, mat, 1.0, 20)
    else: o = cube(name, mat, 0.2)
    o.scale = size; o.location = loc; o.parent = par or headrig; FACE[name] = o; return o
FZ = 0.36; FY = -0.295
for sg, nm in ((-1, 'L'), (1, 'R')):
    ex = sg * 0.135
    fpart('Eye' + nm, white_, (0.082, 0.024, 0.105), (ex, FY + 0.012, FZ + 0.02), True)
    ir = fpart('Iris' + nm, iris, (0.048, 0.014, 0.058), (ex + sg * 0.004, FY - 0.006, FZ + 0.015), True)
    fpart('Pup' + nm, black, (0.026, 0.01, 0.032), (ex + sg * 0.004, FY - 0.016, FZ + 0.015), True)
    fpart('HiA' + nm, hi, (0.014, 0.006, 0.016), (ex - 0.014, FY - 0.024, FZ + 0.04), True); fpart('HiB' + nm, hi, (0.007, 0.005, 0.008), (ex + 0.016, FY - 0.022, FZ - 0.008), True)
    fpart('Brow' + nm, brow, (0.1, 0.012, 0.022), (ex, FY + 0.01, FZ + 0.15))
    fpart('Cheek' + nm, blush, (0.05, 0.008, 0.03), (sg * 0.2, FY + 0.045, FZ - 0.09), True)
    fpart('Ear' + nm, skin, (0.04, 0.05, 0.07), (sg * 0.365, 0.0, FZ - 0.03), True)
fpart('Nose', skin, (0.034, 0.03, 0.04), (0, FY - 0.005, FZ - 0.05), True)
fpart('Mouth', black, (0.05, 0.01, 0.012), (0.0, FY + 0.005, FZ - 0.15), True)
cu_ = bpy.data.curves.new('Smile', 'CURVE'); cu_.dimensions = '3D'; cu_.bevel_depth = 0.011; cu_.bevel_resolution = 4; cu_.use_fill_caps = True
sp_ = cu_.splines.new('POLY'); sp_.points.add(4); sm_ = bpy.data.objects.new('Smile', cu_); bpy.context.collection.objects.link(sm_); sm_.data.materials.append(black); sm_.parent = headrig; FACE['Smile'] = sm_
fpart('Tongue', S.mat('Tongue', (0.85, 0.1, 0.12), 0.4), (0.0001, 0.0001, 0.0001), (0.0, FY - 0.004, FZ - 0.18), True)
EXPR = {'focus': ((-0.22, -0.22), (0.045, 0.012), 1.0), 'shock': ((0.5, 0.5), (0.07, 0.12), 1.3), 'blank': ((0.0, 0.0), (0.05, 0.008), 0.82),
        'confused': ((0.4, -0.2), (0.04, 0.02), 1.08), 'awe': ((0.45, 0.45), (0.075, 0.095), 1.35), 'smirk': ((-0.1, 0.25), (0.065, 0.012), 0.95)}
def face_apply(br, mo, ey):
    for sg, nm, a in ((-1, 'L', br[0]), (1, 'R', br[1])):
        b = FACE['Brow' + nm]; b.rotation_euler = (0, -sg * a * -1 if False else sg * a, 0); b.location.z = FZ + 0.145 + 0.05 * max(a, 0) + 0.01 * min(a, 0)
        FACE['Eye' + nm].scale = (0.082, 0.024, 0.105 * ey); FACE['Iris' + nm].scale = (0.048, 0.014, 0.058 * min(ey, 1.1))
        FACE['Pup' + nm].scale = (0.026, 0.01, 0.032 * min(ey, 1.1))
        for k in ('HiA', 'HiB'): FACE[k + nm].hide_render = ey < 0.7
    closed = mo[1] <= 0.03; FACE['Mouth'].hide_render = closed; FACE['Smile'].hide_render = not closed
    if closed:
        w = mo[0] * 1.9; sag = {0.008: 0.0, 0.01: -0.012, 0.012: 0.05, 0.02: 0.0}.get(round(mo[1], 3), 0.0); asy = 0.03 if round(mo[1], 3) == 0.012 else (-0.03 if round(mo[1], 3) == 0.02 else 0.0)
        for k, pt in enumerate(FACE['Smile'].data.splines[0].points):
            u = k / 2.0 - 1; pt.co = (u * w, FY - 0.004, FZ - 0.145 - sag * (1 - u * u) + asy * u * 0.6, 1.0)
    FACE['Mouth'].scale = (mo[0], 0.01, mo[1]); FACE['Tongue'].scale = (mo[0] * 0.55, 0.008, mo[1] * 0.5) if mo[1] > 0.09 else (0.0001, 0.0001, 0.0001)
    pass
def seg(name, tg, th):
    bpy.ops.mesh.primitive_cube_add(); a = bpy.context.active_object; a.name = name; S.smooth(a)
    for v in a.data.vertices: v.co.x += 1.0; v.co.x *= 0.5
    a.data.materials.append(skin); bv = a.modifiers.new('B', 'BEVEL'); bv.width = 0.48; bv.segments = 8
    cc = a.constraints.new('TRACK_TO'); cc.target = tg; cc.track_axis = 'TRACK_X'; cc.up_axis = 'UP_Z'; a.scale = (0.5, th, th); return a
def arm(name, shoulder, target_loc, parent_t=None):
    tg = bpy.data.objects.new(name + 'Hand', None); bpy.context.collection.objects.link(tg); tg.location = target_loc
    el = bpy.data.objects.new(name + 'Elbow', None); bpy.context.collection.objects.link(el)
    up = seg(name, el, 0.2); up.location = shoulder; fo = seg(name + 'Fore', tg, 0.18); fo.location = shoulder
    ball = sph(name + 'ElbowBall', skin, 1.0, 16); ball.scale = (0.1, 0.1, 0.1); ball.parent = el
    return up, tg, el, fo
armR, handR, elbR, foreR = arm('ArmR', (0.58, CY, 0.05), (0.75, CY - 0.45, -0.55), None)
armL, handL, elbL, foreL = arm('ArmL', (-0.58, CY, 0.05), (-0.8, CY - 0.4, -0.55))
def arms_ik(shoulder_loc, hands, th):
    """two-bone IK: elbow bends back and down. hands = {sign: world pos}"""
    for sg, up, el, fo, h_ in ((1, armR, elbR, foreR, handR), (-1, armL, elbL, foreL, handL)):
        s0 = shoulder_loc[sg]; hp = h_.location.copy(); d = hp - s0; dl = d.length; L = 0.62 * 1.5
        mid = s0 + d * 0.5; ax = d.normalized(); pole = Vector((sg * 0.5, 0.9, -0.7)); pole -= ax * pole.dot(ax); pole.normalize()
        h = math.sqrt(max(0.0, L * L - (dl / 2) ** 2)) if dl < 2 * L else 0.0
        el.location = mid + pole * h; up.location = s0; fo.location = el.location
        bpy.context.view_layer.update()
        up.scale = ((el.location - s0).length / 1.0 * 1.0, th, th); fo.scale = ((hp - el.location).length, th * 0.9, th * 0.9)
def build_hand(emp, sign):
    emp.scale = (2.5 * sign, 2.5, 2.5); sfx = 'R' if sign > 0 else 'L'
    def hb(name, size, loc, rot=(0, 0, 0), s_=False):
        o = sph(name + sfx, skin, 1.0, 14) if s_ else cube(name + sfx, skin, 0.3); o.scale = size; o.location = loc; o.rotation_euler = rot; o.parent = emp; return o
    hb('Palm', (0.048, 0.08, 0.09), (0, 0, 0), s_=True); hb('Heel', (0.034, 0.05, 0.07), (0, 0.04, -0.005), s_=True)
    for i_, z_ in enumerate((-0.058, -0.02, 0.02, 0.058)):
        ln = 0.07 if i_ in (1, 2) else 0.06
        hb('F1_%d' % i_, (0.026, ln * 0.7, 0.024), (0.0, -0.095 - ln * 0.3, z_), s_=True)
        hb('F2_%d' % i_, (0.024, ln * 0.5, 0.022), (0.0, -0.095 - ln * 0.95 + 0.0, z_ - 0.004), (0.55, 0, 0), s_=True)
    hb('Thumb', (0.021, 0.05, 0.021), (0.032, -0.03, 0.03), (0, 0.6, -0.5), s_=True)
build_hand(handR, 1); build_hand(handL, -1)
hk = bpy.data.lights.new('HeadKey', 'AREA'); hk.energy = 55; hk.size = 1.4; hk.color = (1.0, 0.93, 0.85)
hko = bpy.data.objects.new('HeadKey', hk); bpy.context.collection.objects.link(hko); hko.parent = body; hko.location = (-0.9, -1.6, 2.3)
_tk = hko.constraints.new('TRACK_TO'); _tk.target = headrig; _tk.track_axis = 'TRACK_NEGATIVE_Z'; _tk.up_axis = 'UP_Y'
