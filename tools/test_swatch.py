"""Material + toolkit smoke test: renders a row of sample shapes."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from shipkit import geo, mats, scene as sc
from shipkit.geo import MB

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "swatch.png"
s = sc.reset()
sc.setup_render(s, samples=96, res=(1600, 900))
sc.setup_world(s, stars=0.0)

names = ['panel_alu', 'paint_white', 'paint_grey', 'steel', 'titanium', 'gunmetal', 'carbon',
         'mli_silver', 'mli_gold', 'mli_black', 'beta_cloth', 'cc_fin', 'cc_pipe', 'rad_white',
         'tile', 'radar_face', 'glass_coated', 'mirror_gold', 'hazard', 'niobium', 'copper', 'tungsten']
cols = 8
for i, n in enumerate(names):
    cx = (i % cols) * 3.2
    cz = -(i // cols) * 3.6
    mb = MB("sw_" + n)
    mb.cyl(1.0, 2.2, loc=(0, 0, 0), axis=geo.Z, mat=n, segs=48)
    mb.box((1.0, 1.0, 1.0), loc=(0.9, -1.0, -0.4), mat=n)
    mb.plates_on_quad((-1.3, -1.6, -1.1), (2.6, 0, 0), (0, 0.9, 0), 4, 2, mat=n, gap=0.03, thick=0.03)
    mb.tube([(-1.2, -1.2, -0.6), (-1.2, -1.2, 0.8), (-0.2, -1.2, 0.8), (-0.2, -1.5, 1.3)], 0.12, mat=n, fillet=0.25)
    ob = mb.build()
    ob.location = (cx, 0, cz)

sc.add_sun("Sun", (0.5, 0.7, -0.6), 5.0)
sc.add_sun("Fill", (-0.6, 0.5, 0.4), 0.35, color=(0.6, 0.75, 1.0), angle_deg=120)
cam = sc.add_camera("Cam", (11.2, -30, -2.0), (11.2, 0, -3.8), lens=50)
sc.render(s, cam, out)
