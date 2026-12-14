"""Shadow shield: tungsten aft, lithium hydride forward. Everything ahead of it sits in its shadow."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from ..ship import Part
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS


def build_shield(root):
    mb = MB("ShadowShield")
    mb.lathe([(19.0, 0.0), (19.0, 3.12), (19.05, 3.17), (19.3, 3.2), (19.3, 0.0)], mat='tungsten', segs=72)
    for k in range(16):
        ph = radians(22.5 * k + 11.25)
        mb.push(radial_frame(ph, 18.985, 0.0))
        mb.box((0.05, 0.07, 1.9), loc=(0, 0, 2.15), mat='steel_satin')
        mb.pop()
    mb.lathe([(19.3, 0.0), (19.3, 3.25), (19.42, 3.3), (20.8, 3.5), (20.95, 3.44), (20.95, 0.0)],
             mat='steel_satin', segs=72)
    mb.curved_plates(19.47, 20.76, 3.325, 16, 1, r1=3.505, mat='paint_white', thick=0.03, gap=0.04, arc_sub=6)
    for x, r in ((19.42, 3.31), (20.8, 3.51)):
        mb.ring(x - 0.04, x + 0.04, r - 0.03, r + 0.06, mat='steel', segs=72)
        mb.bolt_circle(r + 0.035, 48, x + 0.045, r=0.022, h=0.03)
    mb.ring(20.95, 21.02, 0.9, 1.45, mat='steel', segs=48)
    for k in range(12):
        ph = radians(30 * k)
        mb.push(radial_frame(ph, 20.97, 0.0))
        mb.box((0.06, 0.08, 1.9), loc=(0, 0, 2.45), mat='steel_satin')
        mb.pop()
    # lifting / handling lugs on the rim
    for k in range(4):
        mb.push(radial_frame(radians(90 * k + 22.5), 20.1, 3.43))
        mb.box((0.3, 0.12, 0.2), loc=(0, 0, 0.1), mat='steel', rot=RY(radians(-7.6)))
        mb.pop()
    mb.build(parent=root)


def detail_shield(root):
    mb = MB("ShadowShield_Detail")
    # the shield soaks up megawatts: coolant circuit on the forward face
    for R_ in (1.75, 2.25, 2.75, 3.2):
        mb.torus(R_, 0.03, loc=(21.035, 0, 0), axis=X, mat='steel_satin', seg_major=72, seg_minor=6)
    for k in range(4):
        ph = radians(15 + 90 * k)
        mb.tube([polar(3.25, ph, 21.07), polar(1.42, ph, 21.07), polar(1.42, ph, 21.4)], 0.04, mat='steel_satin',
                segs=8, fillet=0.06)
    # penetrations enter and leave at different clock angles so radiation has no straight path
    for k in range(4):
        mb.flange(polar(2.32, radians(67.5 + 90 * k), 18.97), X, 0.2, n=10, t=0.06, lip=0.09)
        mb.flange(polar(2.77, radians(45 + 90 * k), 21.03), X, 0.2, n=10, t=0.06, lip=0.09)
        for i in (0, 2, 4, 6):
            pf = radians(90 * k + 9 + 3.2 * i)
            mb.tube([polar(2.2, pf, 18.8), polar(2.2, pf, 19.0)], 0.045, mat='rubber', segs=8)
            mb.cyl(0.075, 0.07, loc=polar(2.2, pf, 18.97), axis=X, mat='steel', segs=10)
    for ph_deg in (90, 270):
        mb.flange(polar(1.5, radians(ph_deg), 18.98), X, 0.1, n=8, t=0.04, lip=0.06)
    # dose-rate monitors and their harness
    for k in range(4):
        mb.push(radial_frame(radians(75 + 90 * k), 21.07, 3.0))
        mb.box((0.12, 0.3, 0.22), mat='paint_grey')
        mb.cyl(0.028, 0.08, loc=(0.0, 0.18, 0.0), axis=Y, mat='connector', segs=8)
        mb.pop()
    mb.torus(3.36, 0.014, loc=(21.02, 0, 0), axis=X, mat='rubber', seg_major=72, seg_minor=5)
    # markings
    mb.lathe([(20.56, 3.511), (20.64, 3.522)], mat='hazard', segs=72)
    slope = atan(0.14)
    for ph_deg in (35, 145, 215, 325):
        ph = radians(ph_deg)
        f = radial_frame(ph, 20.02, 3.325 + 0.14 * (20.02 - 19.47) + 0.036) @ RY(-slope)
        mb.text("SHADOW SHIELD", 0.13, matrix=_upright(f, ph), mat='stencil_black', bend=3.44)
        f2 = radial_frame(ph + radians(22.5), 20.02, 3.325 + 0.14 * (20.02 - 19.47) + 0.036) @ RY(-slope)
        mb.text("ACTIVATED STRUCTURE", 0.085, matrix=_upright(f2, ph + radians(22.5)), mat='stencil_red', bend=3.44)
    return mb.build(parent=root)


class ShadowShield(Part):
    """Shadow shield, 2 m thick, 7 m across. Goes directly forward of the engine. Everything forward of
    it must stay inside the cone it casts: parts declare their widest points with ship.must_shadow()."""
    NAME = "ShadowShield"
    X0 = X_ENG_FWD
    LENGTH = X_SHIELD_FWD - X_ENG_FWD
    NOTES = [
        [r"^ShadowShield", "Shadow shield", "7 m disc, tungsten aft and lithium hydride forward; everything ahead of it sits in its shadow"],
    ]

    def build(self, ship, mount):
        build_shield(mount)
        detail_shield(mount)
        ship.set_shadow(self.station(X_SHIELD_FWD), SHIELD_RIM_R * self.scale)
