"""Reusable macro-studio look for vertical Shorts (Blender 4.2 LTS, Cycles).

Run:  blender -b -P template/studio.py -- --shot 1 --stage 2 --out out/still.png
Options: --shot N (camera preset 1..4)  --stage N (HUD stage 1..4)  --res W H
         --samples N   --frame N (for animation: --anim START END renders PNG frames)
Everything is built from code. Props are neutral placeholders: replace build_props()
with story props. The look (backdrop, lights, camera DoF, materials, HUD) lives in the
other functions and does not change.
"""
import bpy, bmesh, sys, math, argparse
from mathutils import Vector

argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
ap = argparse.ArgumentParser()
ap.add_argument('--shot', type=int, default=1)
ap.add_argument('--stage', type=int, default=1)
ap.add_argument('--out', default='//out/still.png')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920])
ap.add_argument('--samples', type=int, default=64)
ap.add_argument('--stages', nargs='+', default=['1', '2', '3', '4'])
ap.add_argument('--hud', default='A')
ap.add_argument('--progress', type=float, default=0.5)
ap.add_argument('--hud-only', action='store_true')
ap.add_argument('--device', default='CPU')          # CPU or GPU (his PC: GPU)
ap.add_argument('--save-blend', default='')
A, _unknown = ap.parse_known_args(argv)

# ---------------------------------------------------------------- helpers
def clear():
    bpy.ops.wm.read_factory_settings(use_empty=True)

def mat(name, color, rough=0.3, metal=0.0, coat=0.0, coat_rough=0.05, emit=None, spec=0.5):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    b.inputs['Coat Weight'].default_value = coat
    b.inputs['Coat Roughness'].default_value = coat_rough
    b.inputs['Specular IOR Level'].default_value = spec
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1)
        b.inputs['Emission Strength'].default_value = emit[1]
    return m

def bevel(o, w=0.04, seg=4):
    m = o.modifiers.new('Bevel', 'BEVEL'); m.width = w; m.segments = seg; m.limit_method = 'ANGLE'
    return o

def smooth(o):
    for p in o.data.polygons: p.use_smooth = True

def add(kind, name, loc=(0, 0, 0), scale=(1, 1, 1), material=None, **kw):
    getattr(bpy.ops.mesh, f'primitive_{kind}_add')(location=loc, **kw)
    o = bpy.context.active_object; o.name = name; o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if material: o.data.materials.append(material)
    smooth(o); return o

# ---------------------------------------------------------------- backdrop
def build_backdrop():
    """Curved studio cove: floor sweeping into a wall, soft vertical gradient."""
    bm = bmesh.new(); prof = []
    for i in range(0, 9): prof.append((-2.0 + i * 0.5, 0))                 # flat floor y -2..2
    R = 4.0
    for i in range(1, 13):                                                  # cove arc
        a = i / 12 * math.pi / 2
        prof.append((2.0 + R * math.sin(a), R * (1 - math.cos(a))))
    for i in range(1, 9): prof.append((2.0 + R, R + i * 1.2))               # wall
    cols = []
    for x in (-30, 30):
        cols.append([bm.verts.new((x, y, z)) for (y, z) in prof])
    for i in range(len(prof) - 1):
        bm.faces.new((cols[0][i], cols[0][i + 1], cols[1][i + 1], cols[1][i]))
    me = bpy.data.meshes.new('Cove'); bm.to_mesh(me); bm.free()
    o = bpy.data.objects.new('Backdrop', me); bpy.context.collection.objects.link(o)
    o.location.z = -0.3      # floor sits under the table so nothing is coplanar
    smooth(o)
    m = bpy.data.materials.new('BackdropMat'); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links
    b = n['Principled BSDF']; b.inputs['Roughness'].default_value = 0.55
    tc = n.new('ShaderNodeTexCoord'); sep = n.new('ShaderNodeSeparateXYZ')
    mp = n.new('ShaderNodeMapRange'); cr = n.new('ShaderNodeValToRGB')
    l.new(tc.outputs['Object'], sep.inputs[0])
    l.new(sep.outputs['Y'], mp.inputs['Value'])           # gradient runs floor front -> wall
    mp.inputs['From Min'].default_value = -2.0; mp.inputs['From Max'].default_value = 10.0
    l.new(mp.outputs['Result'], cr.inputs['Fac'])
    cr.color_ramp.elements[0].color = (0.62, 0.64, 0.68, 1)    # light cool grey at the table
    cr.color_ramp.elements[1].color = (0.20, 0.23, 0.30, 1)    # deeper blue-grey up the wall
    l.new(cr.outputs['Color'], b.inputs['Base Color'])
    o.data.materials.append(m); return o

# ---------------------------------------------------------------- props (placeholders)
def wood_mat():
    m = bpy.data.materials.new('Wood'); m.use_nodes = True
    n = m.node_tree.nodes; l = m.node_tree.links; b = n['Principled BSDF']
    tc = n.new('ShaderNodeTexCoord'); mp = n.new('ShaderNodeMapping')
    mp.inputs['Scale'].default_value = (1.2, 14, 1.2)
    wv = n.new('ShaderNodeTexWave'); wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 3
    wv.inputs['Distortion'].default_value = 9; wv.inputs['Detail'].default_value = 3
    cr = n.new('ShaderNodeValToRGB')
    cr.color_ramp.elements[0].color = (0.30, 0.15, 0.06, 1); cr.color_ramp.elements[1].color = (0.66, 0.42, 0.21, 1)
    nz = n.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 2.2; nz.inputs['Detail'].default_value = 6
    ms = n.new('ShaderNodeMath'); ms.operation = 'MULTIPLY_ADD'; ms.inputs[1].default_value = 0.5; ms.inputs[2].default_value = 0.0
    l.new(tc.outputs['Object'], nz.inputs['Vector']); l.new(nz.outputs['Fac'], ms.inputs[0])
    ad = n.new('ShaderNodeMath'); ad.operation = 'ADD'; l.new(wv.outputs['Fac'], ad.inputs[0]); l.new(ms.outputs[0], ad.inputs[1])
    l.new(tc.outputs['Object'], mp.inputs[0]); l.new(mp.outputs[0], wv.inputs['Vector'])
    l.new(ad.outputs[0], cr.inputs['Fac']); l.new(cr.outputs['Color'], b.inputs['Base Color'])
    bump = n.new('ShaderNodeBump'); bump.inputs['Strength'].default_value = 0.15
    b.inputs['Roughness'].default_value = 0.5; b.inputs['Coat Weight'].default_value = 0.3; b.inputs['Coat Roughness'].default_value = 0.32
    return m

def build_props(extras=True):
    P = {}
    table = add('cube', 'Table', (0, -1.0, -0.15), (4.5, 5.2, 0.15), wood_mat()); bevel(table, 0.06, 4); P['table'] = table
    if not extras: return P
    white = mat('Shell', (0.95, 0.93, 0.88), 0.18, coat=0.8, coat_rough=0.03)
    egg = add('uv_sphere', 'Egg', (-0.55, 0.0, 0.62), (0.5, 0.5, 0.66), white, segments=64, ring_count=32); P['egg'] = egg
    steel = mat('Can', (0.78, 0.8, 0.84), 0.22, metal=1.0, coat=0.3)
    can = add('cylinder', 'Can', (0.62, 0.12, 0.55), (0.34, 0.34, 0.55), steel, vertices=64); bevel(can, 0.03, 4); P['can'] = can
    red = mat('Label', (0.75, 0.08, 0.06), 0.3, coat=0.6)
    lab = add('cylinder', 'CanLabel', (0.62, 0.12, 0.55), (0.345, 0.345, 0.2), red, vertices=64); P['label'] = lab
    for o in bpy.data.objects:
        if o.type == 'MESH' and o.name not in ('Backdrop',):
            o.modifiers.new('x', 'SUBSURF') if False else None
    return P

# ---------------------------------------------------------------- lights
def area(name, loc, target, energy, size, color=(1, 1, 1)):
    d = bpy.data.lights.new(name, 'AREA'); d.energy = energy; d.size = size; d.color = color
    o = bpy.data.objects.new(name, d); bpy.context.collection.objects.link(o); o.location = loc
    c = o.constraints.new('TRACK_TO'); c.target = target; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    return o

def build_lights(tgt):
    area('Key', (-3.2, -3.0, 4.2), tgt, 1400, 6.0, (1.0, 0.95, 0.88))   # big soft key: soft shadows
    area('Fill', (3.6, -2.5, 2.0), tgt, 260, 4.5, (0.85, 0.9, 1.0))
    area('Rim', (1.5, 3.2, 3.0), tgt, 520, 1.5, (1.0, 1.0, 1.0))        # edge highlights
    w = bpy.data.worlds.new('W'); w.use_nodes = True
    w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.04, 0.045, 0.06, 1)
    w.node_tree.nodes['Background'].inputs['Strength'].default_value = 0.6
    bpy.context.scene.world = w

# ---------------------------------------------------------------- camera presets
SHOTS = {  # (camera location, look-at, focal mm, f-stop) -> macro = long lens, wide open
    1: ((-0.2, -3.6, 1.1), (-0.55, 0, 0.62), 85, 2.0),     # egg macro
    2: ((0.15, -3.1, 0.4), (0.0, 0.05, 0.55), 85, 1.8),   # low angle, both props
    3: ((0.2, -4.6, 1.5), (0.0, 0.0, 0.5), 50, 4.0),         # wider table shot, soft background
    4: ((1.5, -2.9, 0.95), (0.62, 0.12, 0.6), 85, 2.0),      # can macro
}
def build_camera(shot, res):
    loc, look, mm, fs = SHOTS[shot]
    t = bpy.data.objects.new('FocusTarget', None); bpy.context.collection.objects.link(t); t.location = look
    cd = bpy.data.cameras.new('Cam'); cd.lens = mm; cd.sensor_width = 36
    cd.sensor_fit = 'HORIZONTAL'; cd.dof.use_dof = True; cd.dof.focus_object = t; cd.dof.aperture_fstop = fs
    co = bpy.data.objects.new('Camera', cd); bpy.context.collection.objects.link(co); co.location = loc
    c = co.constraints.new('TRACK_TO'); c.target = t; c.track_axis = 'TRACK_NEGATIVE_Z'; c.up_axis = 'UP_Y'
    bpy.context.scene.camera = co; return co

# ---------------------------------------------------------------- HUD (own scene, composited on top, never blurred)
def build_hud_scene(res, stages, current, STYLE='A', PROGRESS=0.5):
    import os
    FONT = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'NotoSans-Bold.ttf'))
    hud = bpy.data.scenes.new('HUD'); W, H = res
    hud.render.resolution_x, hud.render.resolution_y = W, H
    hud.render.engine = 'CYCLES'; hud.cycles.samples = 1; hud.render.film_transparent = True
    hud.cycles.use_denoising = False
    cd = bpy.data.cameras.new('HudCam'); cd.type = 'ORTHO'; cd.sensor_fit = 'HORIZONTAL'; cd.ortho_scale = 10.8   # width 10.8 units
    co = bpy.data.objects.new('HudCam', cd); co.location = (0, 0, 10); hud.collection.objects.link(co); hud.camera = co
    asp = H / W; top = 5.4 * asp                      # half-height in units
    def emis(c, a=1.0, s=1.0):
        m = bpy.data.materials.new('h'); m.use_nodes = True; n = m.node_tree.nodes
        for x in list(n): n.remove(x)
        e = n.new('ShaderNodeEmission'); e.inputs['Color'].default_value = (*c, 1); e.inputs['Strength'].default_value = s
        t = n.new('ShaderNodeBsdfTransparent'); mx = n.new('ShaderNodeMixShader'); mx.inputs['Fac'].default_value = a
        o = n.new('ShaderNodeOutputMaterial')
        m.node_tree.links.new(t.outputs[0], mx.inputs[1]); m.node_tree.links.new(e.outputs[0], mx.inputs[2]); m.node_tree.links.new(mx.outputs[0], o.inputs[0])
        return m
    def rbox(name, x, y, w, h, r, m):
        """Flat rounded rectangle (true pill when r = h/2), built from arc vertices, no modifiers."""
        r = min(r, w / 2, h / 2); pts = []
        for cx, cy, a0 in ((w/2 - r, h/2 - r, 0), (-w/2 + r, h/2 - r, 90), (-w/2 + r, -h/2 + r, 180), (w/2 - r, -h/2 + r, 270)):
            for k in range(13):
                a = math.radians(a0 + k * 90 / 12); pts.append((cx + r * math.cos(a), cy + r * math.sin(a), 0))
        bm = bmesh.new(); vs = [bm.verts.new(p) for p in pts]; bm.faces.new(vs)
        me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
        o = bpy.data.objects.new(name, me); hud.collection.objects.link(o)
        o.location = (x, y, 0); o.data.materials.append(m); return o
    n = len(stages); bar_w = 9.2; y = top - 1.55; cell = bar_w / n
    MONO = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fonts', 'NotoSansMono-Bold.ttf'))
    GOLD, WHITE = (1.0, 0.56, 0.03), (1.0, 1.0, 1.0)
    def label(txt, x, yy, size, col, a=1.0, track=1.0, font=MONO):
        bpy.ops.object.text_add(location=(x, yy, 0.05)); t = bpy.context.active_object; t.name = 'T' + txt
        bpy.context.collection.objects.unlink(t); hud.collection.objects.link(t)
        t.data.font = font; t.data.body = txt; t.data.align_x = 'CENTER'; t.data.align_y = 'CENTER'
        t.data.size = size; t.data.space_character = track; t.data.extrude = 0.0
        t.data.materials.append(emis(col, a, 1.0)); return t
    if STYLE == 'A':      # typographic: heavy mono figures, wide tracking, gold + underline on the active stage
        rbox('Scrim', 0, y - 0.1, 10.8, 2.3, 0.2, emis((0, 0, 0), 0.28))
        for i, s in enumerate(stages):
            cx = -bar_w / 2 + cell * (i + 0.5); on = (i + 1 == current)
            label(s, cx, y, 0.95, GOLD if on else WHITE, 1.0 if on else 0.42, 1.25)
            rbox('Rule%d' % i, cx, y - 0.78, cell - 0.5, 0.11, 0.05, emis(WHITE, 0.26, 1.0))          # quiet full-length track
            fw = cell - 0.5; fo = rbox('Fill%d' % i, cx, y - 0.78, fw, 0.11, 0.05, emis(GOLD, 1.0, 1.0))   # gold fill, left to right
            for v in fo.data.vertices: v.co.x += fw / 2
            fo.location.x = cx - fw / 2; fo.location.z = 0.03; fo.scale.x = max(0.001, PROGRESS if on else 0.0)
    elif STYLE == 'B':    # segmented progress line, labels small underneath
        rbox('Scrim', 0, y - 0.15, 10.8, 2.5, 0.2, emis((0, 0, 0), 0.22))
        for i, s in enumerate(stages):
            cx = -bar_w / 2 + cell * (i + 0.5); w = cell - 0.3; yy = y + 0.35
            rbox('Seg%d' % i, cx, yy, w, 0.17, 0.085, emis(WHITE, 0.28, 1.0))
            f = 1.0 if i + 1 < current else (PROGRESS if i + 1 == current else 0.0)
            if f > 0.02: rbox('Fill%d' % i, cx - w * (1 - f) / 2, yy, w * f, 0.17, 0.085, emis(GOLD, 1.0, 1.0))
            label(s, cx, y - 0.45, 0.62, GOLD if i + 1 == current else WHITE, 1.0 if i + 1 == current else 0.55, 1.1)
    else:                 # classic pill strip
        rbox('Bar', 0, y, 9.6, 1.25, 0.62, emis((0.02, 0.02, 0.03), 0.62))
        for i, s in enumerate(stages):
            cx = -4.8 + (9.6 / n) * (i + 0.5); on = (i + 1 == current)
            if on: rbox('Hi', cx, y, 9.6 / n - 0.2, 1.01, 0.5, emis(GOLD, 1.0, 2.2))
            label(s, cx, y, 0.62, (0.05, 0.05, 0.05) if on else WHITE, 1.0, 1.0, FONT)
    return hud

# ---------------------------------------------------------------- render setup + compositing
def setup_render(scene, res, samples):
    r = scene.render; r.engine = 'CYCLES'; r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100
    c = scene.cycles; c.samples = samples; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.02
    c.use_denoising = True; c.denoiser = 'OPENIMAGEDENOISE'
    c.max_bounces = 5; c.diffuse_bounces = 2; c.glossy_bounces = 4; c.transmission_bounces = 2
    c.sample_clamp_indirect = 6.0; c.use_light_tree = True
    if A.device == 'GPU':
        p = bpy.context.preferences.addons['cycles'].preferences
        for t in ('OPTIX', 'CUDA', 'HIP', 'METAL', 'ONEAPI'):
            try:
                p.compute_device_type = t; p.get_devices(); break
            except Exception: continue
        for d in p.devices: d.use = True
        c.device = 'GPU'
    else:
        c.device = 'CPU'
    scene.view_settings.view_transform = 'Standard'   # HUD keeps true colours; the scene gets its filmic curve in composite()
    r.image_settings.file_format = 'PNG'; r.image_settings.color_mode = 'RGB'

def composite(scene, hud):
    scene.use_nodes = True; n = scene.node_tree.nodes; l = scene.node_tree.links
    for x in list(n): n.remove(x)
    a = n.new('CompositorNodeRLayers'); a.scene = scene
    b = n.new('CompositorNodeRLayers'); b.scene = hud
    ov = n.new('CompositorNodeAlphaOver'); out = n.new('CompositorNodeComposite')
    # subtle vignette so the eye stays on the subject
    ell = n.new('CompositorNodeEllipseMask'); ell.width = 0.95; ell.height = 0.95
    bl = n.new('CompositorNodeBlur'); bl.size_x = bl.size_y = 260; bl.use_relative = False
    mx = n.new('CompositorNodeMixRGB'); mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 0.0
    inv = n.new('CompositorNodeInvert')
    # color = scene * (0.55 + 0.45 * mask)
    mr = n.new('CompositorNodeMath'); mr.operation = 'MULTIPLY_ADD'; mr.inputs[1].default_value = 0.45; mr.inputs[2].default_value = 0.55
    mc = n.new('CompositorNodeMixRGB'); mc.blend_type = 'MULTIPLY'; mc.inputs[0].default_value = 1.0
    cm = n.new('CompositorNodeCombineColor')
    l.new(ell.outputs[0], bl.inputs['Image']); l.new(bl.outputs[0], mr.inputs[0])
    l.new(mr.outputs[0], cm.inputs[0]); l.new(mr.outputs[0], cm.inputs[1]); l.new(mr.outputs[0], cm.inputs[2])
    cv = n.new('CompositorNodeCurveRGB')
    pts = [(0.0, 0.0), (0.12, 0.09), (0.35, 0.36), (0.6, 0.64), (0.8, 0.80), (1.0, 0.93)]   # gentle shoulder, keeps highlights
    cu = cv.mapping.curves[3]
    while len(cu.points) > 2: cu.points.remove(cu.points[1])
    cu.points[0].location = pts[0]; cu.points[1].location = pts[-1]
    for pt in pts[1:-1]: cu.points.new(*pt)
    cv.mapping.update()
    l.new(a.outputs['Image'], cv.inputs['Image']); l.new(cv.outputs[0], mc.inputs[1]); l.new(cm.outputs[0], mc.inputs[2])
    l.new(mc.outputs[0], ov.inputs[1]); l.new(b.outputs['Image'], ov.inputs[2])
    l.new(ov.outputs[0], out.inputs['Image'])

# ---------------------------------------------------------------- main
def main():
    global scene
    clear()
    scene = bpy.context.scene
    build_backdrop(); P = build_props()
    focus = bpy.data.objects.new('LightTarget', None); bpy.context.collection.objects.link(focus); focus.location = (0, 0, 0.5)
    build_lights(focus); build_camera(A.shot, A.res)
    setup_render(scene, A.res, A.samples)
    hud = build_hud_scene(A.res, A.stages, A.stage, A.hud, A.progress)
    composite(scene, hud)
    if A.save_blend: bpy.ops.wm.save_as_mainfile(filepath=A.save_blend)
    if A.hud_only:
        hud.render.image_settings.color_mode='RGBA'; hud.render.filepath = A.out; bpy.ops.render.render(write_still=True, scene='HUD'); sys.exit()
    scene.render.filepath = A.out
    bpy.ops.render.render(write_still=True, scene=scene.name)
    print('RENDERED', A.out)


if __name__ == '__main__':
    main()
