# Render wrapper: runs the scene script (env SCENE, default template/ice.py) unchanged and applies cycles overrides (env OV, json) every frame.
import bpy, sys, os, json
OV = json.loads(os.environ.get('OV', '{}') or '{}')
SCENE = os.environ.get('SCENE', 'template/ice.py')
def apply(scene, *a):
    c = scene.cycles
    for k, v in OV.items():
        setattr(c, k, v)
    print('RENDER effective:', {k: getattr(c, k) for k in ('samples', 'max_bounces', 'transmission_bounces', 'transparent_max_bounces', 'use_denoising')}, 'res', scene.render.resolution_x, scene.render.resolution_y, 'frame', scene.frame_current, flush=True)
p = os.path.join(os.getcwd(), SCENE)
src = open(p).read()
key = 'bpy.app.handlers.frame_change_pre.append(on_frame)'
key2 = 'bpy.ops.render.render(animation=True'
if key in src:
    src = src.replace(key, 'bpy.app.handlers.frame_change_pre.insert(0, __BENCH_APPLY__)\n' + key)
elif key2 in src:
    src = src.replace(key2, 'bpy.app.handlers.frame_change_pre.insert(0, __BENCH_APPLY__)\n' + key2)
else:
    raise SystemExit('render_wrap: no hook point found in ' + SCENE)
g = {'__file__': p, '__name__': '__main__', '__BENCH_APPLY__': apply}
exec(compile(src, p, 'exec'), g)
