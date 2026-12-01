# Character v3: classic Roblox avatar (brick head with decal face, block torso, separate block arms and legs). Exec'd by the scene scripts.
import math
def _plastic(name, col, rough=0.29, coat=0.24):
    return S.mat(name, col, rough, coat=coat, coat_rough=0.20)
skin = _plastic('BlockSkin', (0.97, 0.72, 0.04)); shirt = _plastic('BlockShirt', (0.05, 0.27, 0.85), 0.31, 0.22); legm = _plastic('BlockLegs', (0.16, 0.5, 0.2), 0.32, 0.22)
black = S.mat('FaceInk', (0.003, 0.003, 0.004), 0.95)
CY = 0.75
def blk(name, mat, size, loc, bev=0.025, par=None, seg=4):
    c = cube(name, mat, bev); c.scale = size; c.location = loc; c.modifiers['B'].segments = seg
    # Bake dimensions into the mesh BEFORE beveling, so radius is uniform in world units.
    for v in c.data.vertices:
        v.co.x *= size[0]; v.co.y *= size[1]; v.co.z *= size[2]
    c.scale=(1,1,1)
    c.modifiers['B'].width=bev; c.modifiers['B'].harden_normals=True
    wn=c.modifiers.new('FlatFaceNormals','WEIGHTED_NORMAL'); wn.keep_sharp=True;wn.weight=50
    if par: c.parent = par
    return c
body = bpy.data.objects.new('CharRig', None); bpy.context.collection.objects.link(body); body.location = (0, CY, -1.4)
blk('Torso', shirt, (0.58, 0.29, 0.58), (0, 0, 0.62), 0.07, body)
for sg in (-1, 1): blk('Leg', legm, (0.285, 0.29, 0.565), (sg * 0.295, 0, -0.55), 0.05, body)
headrig = bpy.data.objects.new('HeadRig', None); bpy.context.collection.objects.link(headrig); headrig.parent = body; headrig.location = (0, 0, 1.225)
head = blk('Head', skin, (0.43, 0.36, 0.31), (0, 0, 0.31), 0.08, headrig, 6)
FACE = {}
def fpart(name, mat, size, loc, sph_=True):
    o = sph(name, mat, 1.0, 20) if sph_ else cube(name, mat, 0.2)
    o.scale = size; o.location = loc; o.parent = headrig; FACE[name] = o; return o
FZ = 0.31; FY = -0.363
for sg, nm in ((-1, 'L'), (1, 'R')):
    fpart('Eye' + nm, black, (0.042, 0.006, 0.108), (sg * 0.125, FY - 0.001, FZ + 0.045))
    fpart('Brow' + nm, black, (0.07, 0.005, 0.009), (sg * 0.125, FY - 0.001, FZ + 0.1), sph_=False)
fpart('Mouth', black, (0.025, 0.006, 0.03), (0.0, FY - 0.001, FZ - 0.115))
cu_ = bpy.data.curves.new('Smile', 'CURVE'); cu_.dimensions = '3D'; cu_.bevel_depth = 0.016; cu_.bevel_resolution = 3; cu_.use_fill_caps = True
sp_ = cu_.splines.new('POLY'); sp_.points.add(24); sm_ = bpy.data.objects.new('Smile', cu_); bpy.context.collection.objects.link(sm_); sm_.data.materials.append(black); sm_.parent = headrig; FACE['Smile'] = sm_
# expression tuples: (brow tilt L, R) , (mouth w, h), eye openness. Roblox-style: swap the face shape
EXPR = {'focus': ((-0.2, -0.2), (0.045, 0.012), 1.0), 'shock': ((0.0, 0.0), (0.06, 0.1), 1.35), 'blank': ((0.0, 0.0), (0.05, 0.008), 0.8),
        'confused': ((0.3, -0.15), (0.04, 0.02), 1.0), 'awe': ((0.0, 0.0), (0.07, 0.09), 1.3), 'smirk': ((-0.1, 0.2), (0.065, 0.012), 1.0)}
MOUTHS = {'smile': (0.045, 0.012), 'o': (0.05, 0.1), 'flat': (0.05, 0.008), 'smirk': (0.065, 0.012), 'frown': (0.04, 0.01)}
def face_apply(br, mo, ey, mouth=None):
    # mouth: optional override 'smile' | 'o' | 'flat' | 'frown' | 'smirk'; otherwise the EXPR tuple decides.
    if mouth: mo = MOUTHS[mouth]
    for sg, nm, a in ((-1, 'L', br[0]), (1, 'R', br[1])):
        b = FACE['Brow' + nm]; b.rotation_euler = (0, sg * a, 0); b.location.z = FZ + 0.1 + 0.025 * max(a, 0)
        b.hide_render = True
        FACE["Eye" + nm].scale = (0.042 * (1.15 if ey > 1.25 else 1.0), 0.006, 0.108 * ey)
    closed = mo[1] <= 0.03; FACE['Mouth'].hide_render = closed; FACE['Smile'].hide_render = not closed
    if closed:
        r2 = round(mo[1], 3); w = mo[0] * 2.6; sag = {0.008: 0.0, 0.01: -0.02, 0.012: 0.075, 0.02: 0.0}.get(r2, 0.0); asy = 0.0 if r2 == 0.012 else (-0.03 if r2 == 0.02 else 0.0)
        for k, pt in enumerate(FACE['Smile'].data.splines[0].points):
            u = k / 12.0 - 1; pt.co = (u * w, FY - 0.002, FZ - 0.1 - sag * (1 - u * u) + asy * u * 0.7, 1.0)
    FACE['Mouth'].scale = (mo[0] * 0.75, 0.006, mo[1] * 0.5)
def seg(name, tg, th):
    bpy.ops.mesh.primitive_cube_add(); a = bpy.context.active_object; a.name = name; S.smooth(a)
    for v in a.data.vertices: v.co.x += 1.0; v.co.x *= 0.58; v.co.y *= 0.29; v.co.z *= 0.29
    a.data.materials.append(skin); bv = a.modifiers.new('B', 'BEVEL'); bv.width = 0.045; bv.segments = 6; bv.harden_normals=True
    wn=a.modifiers.new('FlatFaceNormals','WEIGHTED_NORMAL');wn.keep_sharp=True
    cc = a.constraints.new('TRACK_TO'); cc.target = tg; cc.track_axis = 'TRACK_X'; cc.up_axis = 'UP_Z'; a.scale = (1, th, th); return a
def arm(name, shoulder, target_loc):
    tg = bpy.data.objects.new(name + 'Hand', None); bpy.context.collection.objects.link(tg); tg.location = target_loc
    a = seg(name, tg, 0.3); a.location = shoulder; return a, tg
armR, handR = arm('ArmR', (0.88, CY, 1.2), (0.88, CY, 0.04)); armL, handL = arm('ArmL', (-0.88, CY, 1.2), (-0.88, CY, 0.04))
import bmesh as _bm
CAPS = {}
for _sg in (1, -1):
    _c = bpy.data.objects.new('Cap%d' % _sg, bpy.data.meshes.new('Cap%d' % _sg)); bpy.context.collection.objects.link(_c)
    bpy.context.view_layer.objects.active = _c
    _b = _bm.new(); _bm.ops.create_cube(_b, size=1.0); _b.to_mesh(_c.data); _b.free(); _c.data.materials.append(skin)
    _bv = _c.modifiers.new('B', 'BEVEL'); _bv.width = 0.1; _bv.segments = 4; CAPS[_sg] = _c
capR = CAPS[1]
def arm_len():
    bpy.context.view_layer.update(); th = 0.29 * body.scale.x
    for a_, h_, rs, sg in ((armR, handR, (0.88, 0, 1.2), 1), (armL, handL, (-0.88, 0, 1.2), -1)):
        a_.location = body.matrix_world @ Vector(rs)
        rh = Vector((0.88, 0.0, 0.04)).lerp(Vector((1.2, -0.25, 2.2)), HV['raise_']); rh.x *= (1 if sg == 1 else 1)
        if sg == -1: rh.x = -abs(rh.x)
        rest = body.matrix_world @ rh; gp = HV['gc'] + Vector((sg * (HV['gh'] + 0.12), 0, 0))
        h_.location = rest.lerp(gp, HV['grip'])
        if sg == 1 and HV['hand'] is not None: h_.location = HV['hand']
        _L = 1.16 * body.scale.x; _d = h_.location - a_.location
        if sg == 1 and HV['hand'] is not None: _d.y = 0
        if _d.length < 1e-6: _d = Vector((0, 0, -1))
        h_.location = a_.location + _d.normalized() * _L
        _cp = CAPS[sg]; _cp.hide_render = not (_d.normalized().z > -0.93); _cp.location = a_.location + Vector((-sg * 0.03 * body.scale.x, 0, -0.14 * body.scale.x)); _cp.scale = (th * 1.9,) * 3; _cp.rotation_euler = body.rotation_euler
        bpy.context.view_layer.update(); a_.scale = (body.scale.x,) * 3
hk = bpy.data.lights.new('HeadKey', 'AREA'); hk.energy = 45; hk.size = 1.4; hk.color = (1.0, 0.95, 0.9)
hko = bpy.data.objects.new('HeadKey', hk); bpy.context.collection.objects.link(hko); hko.parent = body; hko.location = (-0.9, -1.6, 2.3)
_tk = hko.constraints.new('TRACK_TO'); _tk.target = headrig; _tk.track_axis = 'TRACK_NEGATIVE_Z'; _tk.up_axis = 'UP_Y'
