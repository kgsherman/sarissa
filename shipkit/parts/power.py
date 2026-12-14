"""Power and heat-sink module: closed-Brayton turbo-alternators and lithium heat-sink drums."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from ..ship import Part
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS


def build_power_module(root):
    """Returns mount frames (4x4, ship coords) for the aft point-defence turrets and thruster pods."""
    mb = MB("PowerModule")
    x0, x1 = X_SHIELD_FWD, X_PWR_FWD
    mb.lathe([(x0, 1.12), (x1, 1.12)], mat='mli_gold', segs=40)
    mb.curved_plates(x0 + 0.1, x1 - 0.1, 1.15, 10, 4, mat='panel_alu', thick=0.025, gap=0.035)
    for x in (x0 + 0.05, 24.8, x1 - 0.05):
        mb.ring(x - 0.06, x + 0.06, 1.1, 1.42, mat='alu', segs=48, chamfer=0.02)
        mb.bolt_circle(1.33, 32, x + 0.065, r=0.02, h=0.03)

    # closed-Brayton turbo-alternators
    for k in range(4):
        ph = radians(45 + 90 * k)
        mb.push(radial_frame(ph, 23.0, 2.15))
        # turbine (aft), compressor, alternator (forward)
        mb.torus(0.46, 0.19, loc=(-0.85, 0, 0), axis=X, mat='niobium', seg_major=32, seg_minor=10)
        mb.cylx(-1.12, -0.58, 0.40, mat='niobium', segs=28)
        mb.cyl(0.34, 0.4, loc=(-1.32, 0, 0), axis=X, mat='niobium', segs=24, r2=0.2)   # exhaust diffuser
        mb.cylx(-0.58, -0.15, 0.24, mat='steel_satin', segs=20)
        mb.torus(0.4, 0.15, loc=(0.02, 0, 0), axis=X, mat='steel_satin', seg_major=32, seg_minor=10)
        mb.cylx(-0.15, 0.2, 0.34, mat='steel_satin', segs=24)
        mb.cylx(0.2, 0.42, 0.22, mat='steel', segs=20)
        mb.cylx(0.42, 1.4, 0.37, mat='paint_grey', segs=28)
        for j in range(9):
            mb.ring(0.5 + j * 0.1, 0.53 + j * 0.1, 0.36, 0.43, mat='alu', segs=28)
        mb.cylx(1.4, 1.5, 0.3, mat='steel', segs=24)
        mb.box((0.3, 0.26, 0.2), loc=(0.9, 0, 0.5), mat='steel_satin')
        # hot inlet from the shield, cold leg forward to the manifold
        mb.tube([(-2.0, 0, 0.62), (-0.85, 0, 0.62), (-0.85, 0, 0.5)], 0.2, mat='mli_silver', segs=14, fillet=0.2)
        mb.tube([(0.02, 0.0, 0.45), (0.02, 0, 0.75), (1.72, 0, 0.75), (1.72, 0, 0.1)], 0.15,
                mat='mli_silver_fine', segs=12, fillet=0.18)
        # recuperator
        mb.box((1.2, 0.62, 0.7), loc=(-0.1, 0.78, -0.05), mat='steel_satin')
        for j in range(8):
            mb.box((0.04, 0.66, 0.74), loc=(-0.62 + j * 0.15, 0.78, -0.05), mat='steel')
        mb.tube([(-1.5, 0, 0.0), (-1.75, 0, 0), (-1.75, 0.78, 0), (-0.7, 0.78, 0)], 0.13, mat='niobium',
                segs=10, fillet=0.15)
        # mounts to the thrust tube
        for xm in (-0.9, 0.9):
            mb.box((0.1, 0.5, 0.75), loc=(xm, 0, -0.62), mat='titanium')
        mb.pop()

    # ring manifolds feeding radiators and heat sink
    mb.torus(2.2, 0.15, loc=(24.78, 0, 0), axis=X, mat='mli_silver', seg_major=64, seg_minor=12)
    mb.torus(1.72, 0.11, loc=(24.98, 0, 0), axis=X, mat='mli_silver_fine', seg_major=56, seg_minor=10)

    # lithium heat-sink drums
    dr, dR = 0.72, 2.18
    dx0, dx1 = 25.25, 30.2
    for k in range(6):
        ph = radians(60 * k)
        c = polar(dR, ph)
        mb.lathe(capsule(dx0, dx1, dr), mat='mli_gold', segs=28, matrix=T(c))
        for xs in (26.1, 27.72, 29.35):
            mb.ring(xs - 0.05, xs + 0.05, dr - 0.01, dr + 0.03, mat='steel', segs=28, matrix=T(c))
        # armoured outer shell
        mb.push(T(c))
        mb.curved_plates(dx0 + 0.55, dx1 - 0.55, dr + 0.07, 3, 3, mat='paint_grey', thick=0.04, gap=0.035,
                         phi_range=(ph - radians(75), ph + radians(75)), arc_sub=5)
        mb.pop()
        # saddles and plumbing
        for xs in (26.1, 29.35):
            mb.push(radial_frame(ph, xs, 1.15))
            mb.box((0.12, 0.8, 0.5), loc=(0, 0, 0.2), mat='titanium')
            mb.pop()
        mb.tube([polar(dR, ph, dx0 + 0.02), polar(dR, ph, 24.78)], 0.075, mat='mli_silver_fine', segs=10)
        mb.tube([polar(dR - 0.3, ph, dx0 + 0.1), polar(1.72, ph, 24.98)], 0.05, mat='steel', segs=8)
        mb.cyl(0.09, 0.16, loc=polar(dR, ph, dx1 + 0.06), axis=X, mat='steel', segs=12)

    # pylons for the aft point-defence mounts (dorsal / ventral)
    mounts = {}
    for name, ph_deg in (("PD_aft_dorsal", 90), ("PD_aft_ventral", 270)):
        ph = radians(ph_deg)
        mb.push(radial_frame(ph, 27.7, 0.0))
        mb.box((1.3, 0.5, 1.9), loc=(0, 0, 2.08), mat='paint_grey')
        mb.box((1.9, 1.5, 0.12), loc=(0, 0, 3.05), mat='paint_grey')
        for sx in (-0.8, 0.8):
            mb.rod((sx, 0.6, 3.0), (sx * 0.6, 0.25, 1.6), 0.04, mat='titanium', segs=8)
            mb.rod((sx, -0.6, 3.0), (sx * 0.6, -0.25, 1.6), 0.04, mat='titanium', segs=8)
        mb.pop()
        mounts[name] = radial_frame(ph, 27.7, 3.11)
    mb.build(parent=root)
    return mounts


def detail_power(root):
    mb = MB("PowerModule_Detail")
    for k in range(4):
        mb.push(radial_frame(radians(45 + 90 * k), 23.0, 2.15))
        for (xb_, rb, n) in ((-1.125, 0.36, 16), (-0.575, 0.36, 16), (-0.155, 0.3, 12), (0.205, 0.3, 12),
                             (0.415, 0.33, 14), (1.405, 0.33, 14)):
            mb.bolt_circle(rb, n, xb_, r=0.014, h=0.02)
        mb.bellows((-1.95, 0, 0.62), (-1.6, 0, 0.62), 0.2)
        mb.bands((-1.5, 0, 0.62), (-0.95, 0, 0.62), 0.2, 3)
        # gas cooler: where the Brayton loop hands its waste heat to the radiator loop
        mb.lathe(capsule(-0.8, 0.8, 0.26), mat='steel_satin', segs=20, matrix=T((0, -0.8, -0.05)))
        for xs in (-0.5, 0.5):
            mb.flange((xs, -0.8, -0.05), X, 0.26, n=12, t=0.04, lip=0.05)
            mb.box((0.1, 0.4, 0.3), loc=(xs, -0.8, -0.38), mat='titanium')
        mb.tube([(0.02, -0.4, 0.2), (0.02, -0.8, 0.35), (0.02, -0.8, 0.2)], 0.1, mat='mli_silver_fine', segs=10, fillet=0.1)
        mb.tube([(0.78, -0.8, -0.05), (1.4, -0.8, -0.05), (1.78, -0.3, 0.05)], 0.09, mat='mli_silver_fine', segs=10, fillet=0.2)
        mb.tube([(-0.3, -0.8, 0.2), (-0.3, -0.8, 0.5), (-0.3, -1.25, 0.5)], 0.05, mat='steel', segs=8, fillet=0.08)
        mb.valve((0.5, 0, 0.75), X, 0.15)                                        # turbine bypass
        mb.tube([(0.9, 0.13, 0.5), (0.9, 0.3, 0.5), (-0.6, 0.3, 0.42), (-0.85, 0.25, 0.42)], 0.014, mat='rubber',
                segs=5, fillet=0.06)
        mb.tube([(0.9, -0.13, 0.5), (1.2, -0.2, 0.45), (1.2, -0.2, 0.4)], 0.014, mat='rubber', segs=5, fillet=0.05)
        for dy in (-0.08, 0, 0.08):                                             # three-phase output
            mb.tube([(1.5, dy, 0.0), (1.57, dy, 0.0), (1.57, dy, -0.93)], 0.03, mat='rubber', segs=6, fillet=0.05)
        mb.pop()

    # electronics forward of the shield: RF generators (port/starboard) and power conditioning (dorsal/ventral)
    for k in range(4):
        rf = (k % 2 == 0)
        mb.push(radial_frame(radians(90 * k), 22.95, 1.2))
        mb.equip((2.3, 0.9, 0.34), loc=(0, 0, 0.19), mat='paint_grey', fins=9)
        label = f"RF GENERATOR {k // 2 + 1}   2 MHz" if rf else f"POWER CONDITIONING {k // 2 + 1}"
        mb.text(label, 0.09, matrix=T((0, -0.456, 0.19)) @ RX(pi / 2), mat='stencil_white')
        mb.text(label, 0.09, matrix=T((0, 0.456, 0.19)) @ RZ(pi) @ RX(pi / 2), mat='stencil_white')
        if rf:
            for dy in (-0.3, -0.1, 0.1, 0.3):
                mb.tube([(-1.15, dy, 0.19), (-1.93, dy, 0.19)], 0.04, mat='rubber', segs=8)
                mb.cyl(0.065, 0.06, loc=(-1.9, dy, 0.19), axis=X, mat='steel', segs=10)
                mb.cyl(0.055, 0.05, loc=(-1.17, dy, 0.19), axis=X, mat='connector', segs=10)
        else:
            for sy in (-0.42, 0.42):                                            # busbar ducts forward
                mb.box((6.25, 0.1, 0.05), loc=(4.28, sy, 0.06), mat='alu')
                for j in range(7):
                    mb.box((0.06, 0.14, 0.07), loc=(1.5 + j * 0.95, sy, 0.065), mat='g10')
        for sy in (-0.2, 0.2):                                                  # cold-plate coolant
            mb.tube([(1.15, sy, 0.19), (1.6, sy, 0.19), (2.03, sy, 0.46)], 0.03, mat='steel', segs=6, fillet=0.1)
        mb.pop()

    # helium cryoplant for the magnets (in the gaps between heat-sink drums)
    for ph_deg in (30, 210):
        mb.push(radial_frame(radians(ph_deg), 0.0, 2.78))
        mb.lathe(capsule(25.55, 27.75, 0.28), mat='steel', segs=24)             # vacuum-jacketed cold box
        for xs in (25.95, 27.35):
            mb.flange((xs, 0, 0), X, 0.28, n=14, t=0.04, lip=0.05)
            mb.box((0.1, 0.34, 0.42), loc=(xs, 0, -0.44), mat='titanium')
        mb.cyl(0.07, 0.25, loc=(26.65, 0, 0.36), axis=Z, mat='steel_satin', segs=10)
        mb.cyl(0.1, 0.03, loc=(26.65, 0, 0.49), axis=Z, mat='steel', segs=12)
        for xs in (28.3, 29.25):                                                # compressors
            mb.cylx(xs - 0.35, xs + 0.35, 0.2, mat='paint_dark', segs=20)
            mb.bolt_circle(0.17, 10, xs + 0.355, r=0.012, h=0.02)
            mb.bolt_circle(0.17, 10, xs - 0.355, r=0.012, h=0.02)
            mb.box((0.5, 0.3, 0.12), loc=(xs, 0, -0.26), mat='alu')
            mb.box((0.1, 0.3, 0.4), loc=(xs, 0, -0.5), mat='titanium')
        mb.tube([(27.75, 0, 0), (27.95, 0, 0)], 0.05, mat='steel', segs=8)
        mb.tube([(28.65, 0.1, 0), (28.9, 0.1, 0)], 0.04, mat='steel', segs=8)
        mb.box((1.7, 1.0, 0.03), loc=(28.78, 0, 0.5), mat='rad_white')          # compressor heat rejection
        for sx in (-0.7, 0.7):
            for sy in (-0.4, 0.4):
                mb.cyl(0.02, 0.3, loc=(28.78 + sx, sy, 0.35), axis=Z, mat='alu', segs=6)
        mb.text("He CRYOPLANT  4.5 K", 0.1, matrix=T((28.78, 0, 0.517)), mat='stencil_black')
        mb.tube([(25.55, 0, 0), (25.3, 0, 0), (24.9, 0, 0.2), (21.04, 0, 0.2)], 0.06, mat='mli_silver_fine', segs=10, fillet=0.2)
        mb.flange((21.05, 0, 0.2), X, 0.06, n=6, t=0.03, lip=0.04)
        for xs in (22.2, 23.4, 24.6):
            mb.clamp((xs, 0, 0.2), X, 0.06, -Z, 0.25)
        mb.pop()
    # lithium loop: cover-gas bottle, surge tank, electromagnetic pump
    for ph_deg in (150, 330):
        mb.push(radial_frame(radians(ph_deg), 0.0, 2.78))
        mb.sphere(0.3, loc=(26.0, 0, 0.02), mat='carbon', segs=24, rings=14)
        mb.cyl(0.305, 0.06, loc=(26.0, 0, 0.02), axis=Y, mat='steel', segs=24)
        mb.cyl(0.05, 0.12, loc=(26.34, 0, 0.02), axis=X, mat='anod_blue', segs=8)
        mb.box((0.12, 0.3, 0.4), loc=(26.0, 0, -0.46), mat='titanium')
        mb.lathe(capsule(26.7, 28.2, 0.27), mat='mli_gold', segs=20)
        for xs in (27.0, 27.9):
            mb.cyl(0.285, 0.05, loc=(xs, 0, 0), axis=X, mat='steel', segs=20)
            mb.box((0.1, 0.3, 0.4), loc=(xs, 0, -0.44), mat='titanium')
        mb.cylx(28.55, 29.75, 0.24, mat='steel_satin', segs=20)                 # induction pump, no moving parts
        for j in range(6):
            mb.cyl(0.262, 0.07, loc=(28.72 + j * 0.17, 0, 0), axis=X, mat='copper', segs=20)
        mb.flange((28.5, 0, 0), X, 0.13, n=8, t=0.04, lip=0.06)
        mb.flange((29.8, 0, 0), X, 0.13, n=8, t=0.04, lip=0.06)
        mb.box((0.1, 0.3, 0.4), loc=(29.15, 0, -0.42), mat='titanium')
        mb.tube([(28.2, 0, 0), (28.5, 0, 0)], 0.1, mat='mli_silver_fine', segs=10)
        mb.tube([(29.8, 0, 0), (30.0, 0, 0), (30.0, 0, -0.5)], 0.1, mat='mli_silver_fine', segs=10, fillet=0.1)
        mb.tube([(26.7, 0, 0), (26.5, 0, -0.3), (25.2, 0, -0.45), (24.8, 0, -0.5)], 0.08, mat='mli_silver_fine', segs=10, fillet=0.2)
        mb.equip((0.3, 0.22, 0.14), loc=(29.15, 0, 0.33), mat='paint_grey', feet=False, conn=2)
        mb.text("Li LOOP  EM PUMP", 0.07, matrix=T((27.45, 0, 0.275)), mat='stencil_black', bend=0.275)
        mb.text("Ar COVER GAS", 0.06, matrix=T((26.0, 0.0, 0.32)), mat='stencil_white')
        mb.pop()

    # lithium heat-sink drums: trace heating (lithium freezes at 454 K), relief, fill valves, cover gas
    dr, dR = 0.72, 2.18
    for k in range(6):
        ph = radians(60 * k)
        mb.helix_x(25.7, 29.75, dr + 0.012, 10, 0.012, mat='copper', matrix=T(polar(dR, ph)), phase=ph)
        mb.valve(polar(dR, ph, 30.42), X, 0.055, act=polar(1.0, ph))
        mb.push(radial_frame(ph, 29.9, dR))
        mb.cyl(0.045, 0.36, loc=(0, 0, 0.72), axis=Z, mat='steel_satin', segs=10)
        mb.cyl(0.07, 0.03, loc=(0, 0, 0.9), axis=Z, mat='steel', segs=12)
        mb.pop()
        mb.push(radial_frame(ph, 25.5, dR))
        mb.cyl(0.02, 0.3, loc=(0, 0, 0.6), axis=Z, mat='steel', segs=6)             # level probe
        mb.box((0.08, 0.08, 0.1), loc=(0, 0, 0.78), mat='connector')
        mb.pop()
        mb.rod(polar(2.47, ph, 30.14), polar(2.72, ph, 30.14), 0.015, mat='steel', segs=6)
        f = radial_frame(ph, 27.72, dR + dr + 0.115)
        mb.text(f"Li HEAT SINK {k + 1}   3.3 t   454-1500 K", 0.085, matrix=_upright(f, ph), mat='stencil_white', bend=dr + 0.115)
    mb.torus(2.72, 0.018, loc=(30.14, 0, 0), axis=X, mat='steel', seg_major=64, seg_minor=5)

    # point-defence pylons: magazine door, conduit, stencils
    for i, ph_deg in enumerate((90, 270)):
        mb.push(radial_frame(radians(ph_deg), 27.7, 0.0))
        mb.hatch(0.8, 0.9, matrix=T((0, -0.25, 2.1)) @ RX(pi / 2), mat='paint_grey')
        mb.text(f"MAGAZINE {i + 3}   30 MM   1200 RDS", 0.06, matrix=T((0, -0.256, 2.72)) @ RX(pi / 2), mat='stencil_white')
        mb.tube([(0.5, 0.29, 1.25), (0.5, 0.29, 2.98)], 0.04, mat='steel_satin', segs=8)
        for zc in (1.5, 2.1, 2.7):
            mb.box((0.14, 0.05, 0.06), loc=(0.5, 0.27, zc), mat='alu')
        mb.pop()
    return mb.build(parent=root)


class PowerModule(Part):
    """Power and heat-sink module, 9.5 m long. Publishes the mounts PD_aft_dorsal and PD_aft_ventral
    (pylons for point-defence guns)."""
    NAME = "PowerModule"
    X0 = X_SHIELD_FWD
    LENGTH = X_PWR_FWD - X_SHIELD_FWD
    NOTES = [
        [r"^PowerModule", "Power and heat-sink module", "Four closed-Brayton turbo-alternators and six lithium heat-sink drums"],
    ]

    def build(self, ship, mount):
        for name, f in build_power_module(mount).items():
            ship.mounts[name] = self.frame(f)
        detail_power(mount)
