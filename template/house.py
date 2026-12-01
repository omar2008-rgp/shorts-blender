"""House price contrast. 795 frames, 30 fps, 26.5 seconds. Five supplied VO lines. Depends on studio.py and character_v3.py."""
import bpy, sys, os, math, json, importlib.util
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('studio', os.path.join(HERE, 'studio.py')); S = importlib.util.module_from_spec(spec); spec.loader.exec_module(S)
import argparse
ap = argparse.ArgumentParser()
ap.add_argument('--frames', type=int, nargs=2, default=[0, 794]); ap.add_argument('--out-dir', default='//out/frames')
ap.add_argument('--res', type=int, nargs=2, default=[1080, 1920]); ap.add_argument('--samples', type=int, default=96)
ap.add_argument('--device', default='CPU'); ap.add_argument('--step', type=int, default=1)
ap.add_argument('--save-blend', default=''); ap.add_argument('--no-hud', action='store_true'); ap.add_argument('--hud-only', action='store_true')
A, _ = ap.parse_known_args(sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else [])
S.A.res = A.res; S.A.device = A.device
FPS = 30; T0 = 5.5; STAGES = ['$1','$1,000','$1,000,000']
sm = lambda x: x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * max(0, min(1, x))
def hsm(x): return sm(max(0.0, min(1.0, x)))
def pw(t, pts):
    for (t0, v0), (t1, v1) in zip(pts, pts[1:]):
        if t <= t1: return lerp(v0, v1, (t - t0) / (t1 - t0))
    return pts[-1][1]
S.clear(); scene = bpy.context.scene
S.build_backdrop()
for o_ in bpy.data.objects:
    if o_.name in ('Table', 'Backdrop', 'Cove'): o_.location.z -= 1.4
for n_ in bpy.data.materials['BackdropMat'].node_tree.nodes:
    if n_.bl_idname == 'ShaderNodeValToRGB': n_.color_ramp.elements[0].color = (0.22, 0.23, 0.25, 1); n_.color_ramp.elements[1].color = (0.03, 0.033, 0.04, 1)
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


GR=-1.4
VL=[5.376,2.808,4.8,2.496,3.12]; P=[2.5]
for k in range(4):P.append(P[-1]+VL[k]+1.2)
TOTAL=P[-1]+VL[-1]+.6; NF=math.ceil(TOTAL*30)
X=[-3.1,0,3.1]
def mat(n,c):return S.mat(n,c,.5,coat=.12)
GROUND=mat('Ground',(.16,.27,.12));GROUND.node_tree.nodes['Principled BSDF'].inputs['Roughness'].default_value=1.;GROUND.node_tree.nodes['Principled BSDF'].inputs['Specular IOR Level'].default_value=0.
GRASS=mat('Grass',(.19,.4,.18)); SOIL=mat('Soil',(.14,.1,.07)); CARD=mat('Cardboard',(.27,.105,.025)); INSIDE=mat('Inside',(.25,.13,.05)); WALL=mat('HouseWall',(.79,.75,.59)); ROOF=mat('Roof',(.34,.16,.12)); WHITE=mat('Trim',(.9,.92,.92)); DARK=mat('Door',(.07,.11,.15)); BLUE=mat('Window',(.12,.5,.7)); WATER=S.mat('Water',(.03,.5,.75),.12,metal=.3,coat=.5)
fnt=bpy.data.fonts.load(os.path.join(HERE,'fonts','NotoSans-Bold.ttf'))
def ob(n,m,sz,lc,par=None,b=.035):
    o=cube(n,m,b);o.scale=sz;o.location=lc
    if par:o.parent=par
    return o
def root(n):
    r=bpy.data.objects.new(n,None);bpy.context.collection.objects.link(r);return r
def hide(o,v):
    o.hide_render=v
    for c in o.children:hide(c,v)
ob('Ground',GROUND,(100,100,.05),(0,0,GR-.26))
for i,x in enumerate(X):
    ob('Plot%d'%i,GRASS,(1.45,6,.03),(x,.4,GR-.05))
    ob('Path%d'%i,SOIL,(.07,7,.025),(x+1.5,.4,GR-.02))
    ob('Sign%d'%i,DARK,(.69,.035,.20),(x,-1.25,GR+.23))
    cu=bpy.data.curves.new('Price%d'%i,'FONT');cu.body=STAGES[i];cu.font=fnt;cu.align_x='CENTER';cu.align_y='CENTER';cu.size=.24 if i<2 else .19;cu.extrude=.003
    t=bpy.data.objects.new('Price%d'%i,cu);bpy.context.collection.objects.link(t);t.data.materials.append(WHITE);t.location=(x,-1.29,GR+.23);t.rotation_euler=(math.pi/2,0,0)
for _x in range(-7,9,2):
    ob('Hedge',GRASS,(.99,.35,.58),(_x,4.5,GR+.4))
BOX=root('CardboardBox')
for n,sz,lc in [('Bottom',(.66,.60,.04),(0,0,.04)),('Front',(.66,.035,.55),(0,-.565,.55)),('Back',(.66,.035,.55),(0,.565,.55)),('SideL',(.035,.53,.55),(-.625,0,.55)),('SideR',(.035,.53,.55),(.625,0,.55))]:ob(n,CARD,sz,lc,BOX)
LID=root('BoxLid');LID.parent=BOX;LID.location=(0,.6,1.1)
ob('LidPanel',CARD,(.66,.60,.035),(0,-.6,0),LID)
TAPE=mat('PackingTape',(.57,.34,.10))
ob('Tape',TAPE,(.09,.60,.006),(0,-.6,.041),LID)
ob('BoxTape',TAPE,(.09,.007,.55),(0,-.607,.55),BOX)
for _side in (-1,1):ob('FlapFold',INSIDE,(.009,.6,.01),(_side*.56,-.6,.04),LID)

# A clear open front exposes the character hunching inside the one-room house.
ROOM=root('OneRoom')
for n,sz,lc in [('RoomFloor',(1.,.9,.05),(0,0,.05)),('BackWall',(1.,.05,.73),(0,.85,.73)),('LeftWall',(.06,.9,.73),(-.94,0,.73)),('RightWall',(.06,.9,.73),(.94,0,.73)),('Ceiling',(1.07,.96,.07),(0,0,1.5))]:ob(n,WALL,sz,lc,ROOM)
ob('SmallRoof',ROOF,(1.12,1.0,.13),(0,0,1.7),ROOM)
for x in (-.95,.95):ob('FrontPost',WHITE,(.07,.07,.73),(x,-.9,.73),ROOM)
ob('BackWindow',BLUE,(.32,.015,.30),(0,.79,.85),ROOM)
MANS=root('Mansion')
ob('MansionBody',WALL,(1.15,.75,1.25),(0,.6,1.25),MANS)
ob('MansionRoof',ROOF,(1.25,.88,.16),(0,.6,2.6),MANS)
ob('Door',DARK,(.23,.025,.53),(0,-.17,.53),MANS)
for x in (-.7,.7):
    for z in (.7,1.85):
        ob('WindowTrim',WHITE,(.31,.035,.36),(x,-.17,z),MANS)
        ob('Glass',BLUE,(.26,.04,.30),(x,-.21,z),MANS)
ob('PoolRim',WHITE,(.98,.65,.07),(0,-.75,.09),MANS)
ob('Pool',WATER,(.89,.56,.025),(0,-.75,.17),MANS)
BALL=sph('BeachBall',mat('Ball',(.95,.17,.11)),.16,20);BALL.parent=MANS;BALL.location=(.27,-.8,.35)
for q in range(4):
    o=ob('Gate',WHITE,(.04,.04,.35),(-1.16+q*.77,-1.22,.35),MANS)
ob('GateRail',WHITE,(1.18,.035,.035),(0,-1.22,.57),MANS)
for _c in MANS.children:
    if _c.name.startswith('Gate'):_c.hide_render=True
# Dust for the dropping box.
DUST=[]; DUSTMAT=mat('Dust',(.72,.66,.53))
for j in range(7):DUST.append(sph('Dust%d'%j,DUSTMAT,.11,12))
cd=bpy.data.cameras.new('Cam');cd.sensor_fit='HORIZONTAL';cd.lens=44;cd.dof.use_dof=False
cam=bpy.data.objects.new('Camera',cd);bpy.context.collection.objects.link(cam)
focus=root('Focus');tc=cam.constraints.new('TRACK_TO');tc.target=focus;tc.track_axis='TRACK_NEGATIVE_Z';tc.up_axis='UP_Y';scene.camera=cam
S.setup_render(scene,A.res,A.samples)
hud=S.build_hud_scene(A.res,STAGES,1,'A');S.composite(scene,hud)
for i,label in enumerate(STAGES):
    ho=hud.objects['T'+label];ho.data.size=[.65,.57,.40][i];ho.data.space_character=1.0

# Wide opening, then close views of each action. Cut back only after each reveal reads.
K=[(0,(0,-12,4),(0,.2,-.6)),(2.5,(0,-11,3.8),(0,.2,-.6)),(P[0]+2.0,(0,-11,3.8),(0,.2,-.6)),(P[0]+4.8,(-2.65,-4.5,.9),(-2.65,0,-.45)),(P[2]-.3,(-2.65,-4.5,.9),(-2.65,0,-.45)),(P[2]+.3,(0,-3.8,.8),(0,0,-.45)),(P[3]-.3,(0,-3.8,.8),(0,0,-.45)),(P[3]+.4,(3.1,-5.8,1.5),(3.1,.5,1.4)),(P[4]-.3,(3.1,-5.8,1.5),(3.1,.5,1.4)),(P[4]+.65,(-2.85,-4.0,.8),(-2.85,0,-.5)),(TOTAL,(-3.1,-3.4,.7),(-3.1,0,-.6))]
def set_state(t):
    drop=P[1]+.35; roomt=P[2]+.25; mant=P[3]+.15; enter=P[4]+.5
    BOX.scale=(.82,)*3;BOX.location=(X[0],.15,GR+max(0,2.8*(1-hsm((t-drop)/.45))));hide(BOX,t<drop)
    LID.rotation_euler=(-1.9*(1-hsm((t-(P[4]+2.15))/.6)),0,0)
    hide(ROOM,t<roomt);ROOM.location=(0,.25,GR);q=.8+.2*hsm((t-roomt)/.2);ROOM.scale=(q,q,q)
    hide(MANS,t<mant);
    for _c in MANS.children:
        if _c.name.startswith('Gate'):_c.hide_render=True
    MANS.location=(3.1,1.1,GR);q=.8+.2*hsm((t-mant)/.25);MANS.scale=(q*2.0,q*1.5,q*2.7)
    BALL.location=(.27,-.8,.35);BALL.hide_render=True
    bx=pw(t,[(0,5.8),(2.2,.2),(P[1]-.5,-2.0),(P[1],-2.0),(P[2]+.5,-1.8),(P[2]+1.3,0),(P[3]-.4,0),(P[3]+.7,2.2),(P[4],2.2),(enter+1.,-3.1)])
    scale=.69; bz=GR+1.12*scale; angle=0
    if roomt+.8<t<P[3]-.3:
        h=hsm((t-roomt-.8)/.3);bz-=.12*h;angle=.19*h
    if t>enter+1.:
        u=hsm((t-enter-1.)/1.2);bz-=.95*u
    body.scale=(scale,scale,scale*(.72 if roomt+.8<t<P[3]-.3 else 1.0));body.location=(bx,-1.25 if mant<t<P[4]+1.5 else -.35,bz);body.rotation_euler=(angle,0,0)
    hidden=t>P[4]+2.45
    hide(body,hidden)
    ex='focus'
    if drop+.45<t<roomt:ex='blank'
    elif roomt+.9<t<P[3]:ex='shock'
    elif mant<t<P[4]:ex='awe'
    face_apply(*EXPR[ex]);HV.update(grip=0.,raise_=.25 if mant<t<P[4] else 0.,hand=None);arm_len()
    for o in (armR,armL,CAPS[1],CAPS[-1]):o.hide_render=hidden or (o.name.startswith('Cap') and HV['raise_']==0)
    for j,o in enumerate(DUST):
        s=t-(drop+.45);o.hide_render=not(0<s<.7);o.location=(X[0]+math.cos(j)*s,.15+math.sin(j)*s,GR+.08+.1*math.sin(s*4));o.scale=(max(.001,1-s/.7),)*3
    k=max(i for i in range(len(K)) if t>=K[i][0]);a=K[k];b=K[min(k+1,len(K)-1)];u=hsm((t-a[0])/max(.001,b[0]-a[0]));cam.location=Vector(a[1]).lerp(Vector(b[1]),u);focus.location=Vector(a[2]).lerp(Vector(b[2]),u)
    # Keep the visible actor inside the frame while moving between close views.
    if not hidden:
        from bpy_extras.object_utils import world_to_camera_view
        for _ in range(5):
            bpy.context.view_layer.update()
            pts=[world_to_camera_view(scene,cam,o.matrix_world@Vector(c)) for o in list(body.children_recursive)+[armR,armL] if o.type=='MESH' and not o.hide_render for c in o.bound_box]
            if not pts:break
            lo=min(p.x for p in pts);hi=max(p.x for p in pts)
            if hi-lo>.80:
                cam.location=focus.location+(cam.location-focus.location)*((hi-lo)/.80);continue
            err=lo-.08 if lo<.08 else hi-.92 if hi>.92 else 0
            if abs(err)<.001:break
            span=(cam.location-focus.location).length*36/cd.lens
            cam.location.x+=err*span;focus.location.x+=err*span
    stage=0 if t<P[2] else 1 if t<P[3] else 2 if t<P[4] else 0
    for i,label in enumerate(STAGES):
        hud.objects['T'+label].hide_render=False;hud.objects['T'+label].data.materials[0].node_tree.nodes.get('Emission').inputs['Color'].default_value=(1,.56,.03,1) if i==stage else (1,1,1,1);hud.objects['Fill%d'%i].hide_render=True
    for o in hud.objects:
        if o.name.startswith('Rule'):o.hide_render=True
    if hidden:hide(body,True)
    for o in FACE.values():
        if hidden:o.hide_render=True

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
