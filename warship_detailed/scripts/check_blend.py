"""Opens the saved .blend and renders three frames of the radiator animation to prove it plays back."""
import bpy, os, sys
out = sys.argv[sys.argv.index("--") + 1]
s = bpy.context.scene
prefs = bpy.context.preferences.addons['cycles'].preferences
prefs.compute_device_type = 'OPTIX'
prefs.refresh_devices()
for d in prefs.devices:
    d.use = (d.type == 'OPTIX')
s.cycles.device = 'GPU'
s.render.resolution_x, s.render.resolution_y = 1280, 720
s.cycles.samples = 48
s.camera = bpy.data.objects["Cam_spine"]
print("INFO frames", s.frame_start, s.frame_end, "objects", len(bpy.data.objects), "actions", len(bpy.data.actions))
for fr in (1, 45, 120):
    s.frame_set(fr)
    s.render.filepath = os.path.join(out, f"anim_check_{fr:03d}.png")
    bpy.ops.render.render(write_still=True)
    print("RENDERED", s.render.filepath)
