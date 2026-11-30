# Bench wrapper: runs template/ice.py unchanged, applying cycles overrides (env OV, json) right before the render starts.
import bpy, sys, os, json, runpy
OV = json.loads(os.environ.get('OV', '{}'))
def apply(scene, *a):
    c = scene.cycles
    for k, v in OV.items():
        setattr(c, k, v)
    print('BENCH effective:', {k: getattr(c, k) for k in ('samples', 'adaptive_threshold', 'adaptive_min_samples', 'max_bounces', 'transmission_bounces', 'transparent_max_bounces', 'use_light_tree', 'sample_clamp_indirect', 'use_denoising')}, 'res', scene.render.resolution_x, scene.render.resolution_y, flush=True)
bpy.app.handlers.render_init.append(apply)
runpy.run_path(os.path.join(os.getcwd(), 'template', 'ice.py'), run_name='__main__')
