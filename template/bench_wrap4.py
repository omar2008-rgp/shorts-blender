# Bench wrapper v3: runs template/ice.py unchanged, applies cycles overrides (env OV, json) in frame_change_pre (before each frame renders).
# OV key cheap_ice=1 additionally rebuilds the Ice material principled into a cheap frosted look (subsurface + roughness instead of deep refraction).
import bpy, sys, os, json, runpy
OV = json.loads(os.environ.get('OV', '{}'))
CHEAP = bool(OV.pop('cheap_ice', 0))
def cheap_ice():
    m = bpy.data.materials.get('Ice')
    if m is None or not m.use_nodes:
        print('BENCH cheap_ice: material Ice not found', flush=True); return
    b = next((x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'), None)
    if b is None:
        print('BENCH cheap_ice: no principled node in Ice', flush=True); return
    b.inputs['Transmission Weight'].default_value = 0.45
    b.inputs['Roughness'].default_value = 0.22
    b.inputs['Subsurface Weight'].default_value = 0.08
    b.inputs['Subsurface Radius'].default_value = (0.4, 0.7, 1.0)
    print('BENCH cheap_ice applied: transmission 0.45 roughness 0.22 subsurface 0.08', flush=True)
def apply(scene, *a):
    c = scene.cycles
    for k, v in OV.items():
        setattr(c, k, v)
    if CHEAP:
        cheap_ice()
    print('BENCH effective:', {k: getattr(c, k) for k in ('samples', 'adaptive_threshold', 'adaptive_min_samples', 'max_bounces', 'transmission_bounces', 'transparent_max_bounces', 'use_light_tree', 'use_denoising')}, 'res', scene.render.resolution_x, scene.render.resolution_y, flush=True)
# ice.py wipes handlers during scene reset, so inject our hook right after ice.py registers its own.
p = os.path.join(os.getcwd(), 'template', 'ice.py')
src = open(p).read()
key = 'bpy.app.handlers.frame_change_pre.append(on_frame)'
assert key in src
src = src.replace(key, 'bpy.app.handlers.frame_change_pre.insert(0, __BENCH_APPLY__)\n' + key)
g = {'__file__': p, '__name__': '__main__', '__BENCH_APPLY__': apply}
exec(compile(src, p, 'exec'), g)
