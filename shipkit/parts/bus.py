"""Forward bus: laser generators, computers, radar faces, infrared sensors, star trackers."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from ..ship import Part
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS
from .octhull import oct_frame, bus_frame


def build_forward_bus(root):
    mb = MB("ForwardBus")
    x0, x1 = X_BUS
    mb.lathe([(x0, 0.0), (x0, OCT_IN / C8), (x1, (BUS_R1 - 0.12) / C8), (x1, 0.0)], mat='paint_dark', segs=8, phase=pi / 8)
    w0 = 2 * OCT * tan(pi / 8)
    for k in range(8):
        ph = radians(45 * k)
        tang = Vector((0, sin(ph), -cos(ph)))
        o = polar(OCT, ph, x0 + 0.05) - tang * (w0 / 2 - 0.03)
        u = polar(BUS_R1, ph, x1 - 0.05) - polar(OCT, ph, x0 + 0.05)
        v = tang * (w0 - 0.06)
        mb.plates_on_quad(o, u, v, 4, 2, gap=0.04, thick=0.045, mat='paint_white', taper=(1.0, BUS_R1 / OCT), bolts=0.08)
        pc = radians(45 * k + 22.5)
        mb.rod(polar(OCT / C8 + 0.01, pc, x0), polar(BUS_R1 / C8 + 0.01, pc, x1), 0.07, mat='alu', segs=10)
    mb.ring(x1 - 0.12, x1 + 0.02, 1.7, BUS_R1 / C8 + 0.06, mat='alu', segs=8, phase=pi / 8, chamfer=0.02)

    to_z = RY(-pi / 2)     # lathe axis (x) -> local z
    for k in range(8):
        if k % 2 == 1:
            # phased-array radar face
            mb.push(bus_frame(k, 0.40))
            mb.ring(0.0, 0.2, 0.96, 1.1, mat='paint_grey', segs=8, phase=pi / 8, matrix=to_z, chamfer=0.03)
            mb.lathe([(0.0, 0.0), (0.0, 0.97), (0.15, 0.97), (0.15, 0.0)], mat='radar_face', segs=8, phase=pi / 8, matrix=to_z)
            mb.bolt_circle(1.03, 16, 0.2, r=0.02, h=0.02, axis=Z, phase=pi / 16)
            for sy in (-1, 1):
                mb.box((0.5, 0.12, 0.1), loc=(-1.25, sy * 0.3, 0.05), mat='steel_satin')
            mb.pop()
            # conformal comm patch array further forward
            mb.push(bus_frame(k, 0.90))
            mb.box((0.56, 0.56, 0.05), loc=(0, 0, 0.025), mat='paint_grey')
            mb.box((0.48, 0.48, 0.02), loc=(0, 0, 0.055), mat='radar_face')
            mb.pop()
        else:
            # infrared search-and-track blister
            mb.push(bus_frame(k, 0.30))
            mb.cyl(0.42, 0.16, loc=(0, 0, 0.08), axis=Z, mat='paint_grey', segs=28)
            mb.sphere(0.3, loc=(0, 0, 0.36), mat='paint_dark', segs=28, rings=14)
            mb.sphere(0.2, loc=(0.13, 0, 0.45), mat='glass_coated', segs=24, rings=12)
            mb.box((0.1, 0.72, 0.3), loc=(-0.05, 0, 0.3), mat='paint_grey')
            mb.pop()
            # star tracker cluster (three baffled heads)
            mb.push(bus_frame(k, 0.60))
            mb.box((0.5, 0.6, 0.12), loc=(0, 0, 0.06), mat='mli_fine')
            for j, (tx, ty) in enumerate(((35, 0), (-20, 32), (-20, -32))):
                d = RY(radians(tx)) @ RX(radians(ty))
                mb.push(T((0.1 * (1 - j % 2), 0.17 * (j - 1), 0.12)) @ d)
                mb.cyl(0.075, 0.3, loc=(0, 0, 0.15), axis=Z, mat='black_matte', segs=14, r2=0.105)
                mb.cyl(0.07, 0.01, loc=(0, 0, 0.05), axis=Z, mat='glass_dark', segs=14)
                mb.pop()
            mb.pop()
            # blade + whip antennas
            mb.push(bus_frame(k, 0.86))
            mb.prism([(-0.16, 0.0), (0.16, 0.0), (0.05, 0.34), (-0.1, 0.34)], 0.03, matrix=RX(pi / 2), mat='paint_white')
            mb.cyl(0.012, 0.9, loc=(-0.35, 0.25, 0.45), axis=Z, mat='steel', segs=6)
            mb.cyl(0.03, 0.08, loc=(-0.35, 0.25, 0.04), axis=Z, mat='paint_dark', segs=8)
            mb.pop()
    # laser-comm terminals, dorsal + ventral
    for k in (2, 6):
        mb.push(bus_frame(k, 0.47, lift=0.04) @ T((0, 0.75, 0)))
        mb.cyl(0.14, 0.2, loc=(0, 0, 0.1), axis=Z, mat='paint_grey', segs=16)
        mb.box((0.08, 0.36, 0.3), loc=(0, 0, 0.3), mat='paint_grey')
        mb.sphere(0.16, loc=(0, 0, 0.42), mat='paint_white', segs=20, rings=10)
        mb.cyl(0.09, 0.02, loc=(0.15, 0, 0.42), axis=X, mat='glass_coated', segs=16)
        mb.pop()
    return mb.build(parent=root)


def detail_bus(root):
    mb = MB("ForwardBus_Detail")
    for k in range(8):
        ph = radians(45 * k)
        if k % 2 == 1:
            # radar faces are built from replaceable transmit/receive tiles
            mb.push(bus_frame(k, 0.40))
            for i in range(-2, 3):
                for j in range(-2, 3):
                    if abs(i) == 2 and abs(j) == 2:
                        continue
                    mb.box((0.275, 0.275, 0.014), loc=(i * 0.3, j * 0.3, 0.157), mat='radar_face')
            for sy in (-1, 1):                                                  # array coolant
                mb.tube([(-1.5, sy * 0.3, 0.06), (-3.05, sy * 0.3, 0.06)], 0.03, mat='steel', segs=6)
                for xq in (-1.9, -2.6):
                    mb.box((0.06, 0.12, 0.05), loc=(xq, sy * 0.3, 0.03), mat='alu')
            mb.pop()
            f = bus_frame(k, 0.215, lift=0.05) @ T((0, -0.8, 0))
            mb.text("DANGER   HIGH POWER RF", 0.065, matrix=_upright(f, ph), mat='stencil_red')
        elif k in (0, 4):
            mb.hatch(1.5, 1.05, matrix=bus_frame(k, 0.455, lift=0.05), mat='paint_white', pitch=0.18)
            f = bus_frame(k, 0.455, lift=0.075)
            mb.text(f"LASER BANK {'A' if k == 0 else 'B'}   1.5 MW", 0.08, matrix=_upright(f, ph), mat='stencil_black')
            mb.push(bus_frame(k, 0.72))
            for sy in (-1, 1):                                                  # dry-nitrogen purge vents
                mb.box((0.3, 0.22, 0.04), loc=(0, sy * 0.62, 0.02), mat='paint_dark')
                for q in range(4):
                    mb.box((0.26, 0.01, 0.02), loc=(0, sy * 0.62 - 0.075 + q * 0.05, 0.05), mat='alu')
            mb.pop()
            mb.grapple(bus_frame(k, 0.745))
        else:
            f = bus_frame(k, 0.45, lift=0.05) @ T((0, -0.47, 0))
            mb.hatch(0.9, 0.9, matrix=f, mat='paint_grey', t=0.05, pitch=0.12, hinge=False)
            nm = 'A' if k == 2 else 'B'
            mb.text(f"AUTONOMY CORE {nm}", 0.07, matrix=_upright(f @ T((0, 0, 0.053)), ph) @ T((0, 0.1, 0)), mat='stencil_white')
            mb.text("ARMOURED VAULT", 0.055, matrix=_upright(f @ T((0, 0, 0.053)), ph) @ T((0, -0.1, 0)), mat='stencil_white')
            mb.push(bus_frame(k, 0.0))
            for sy in (-1, 1):                                                  # thermal-store coolant arrives here
                mb.tube([(-0.1, sy * 1.15, 0.1), (0.7, sy * 1.15, 0.1)], 0.05, mat='mli_silver_fine', segs=10)
                mb.box((0.3, 0.3, 0.2), loc=(0.85, sy * 1.15, 0.1), mat='paint_grey')
                mb.flange((0.69, sy * 1.15, 0.1), X, 0.05, n=6, t=0.03, lip=0.04)
            mb.pop()
            mb.push(bus_frame(k, 0.74))
            mb.cyl(0.09, 0.03, loc=(0, 0.55, 0.015), axis=Z, mat='alu', segs=14)
            mb.cyl(0.06, 0.4, loc=(0, 0.55, 0.22), axis=Z, mat='paint_white', segs=14)          # helix antenna radome
            mb.sphere(0.11, loc=(0, -0.55, 0.02), mat='paint_white', segs=16, rings=8, scale=(1, 1, 0.55))
            mb.pop()
    # warning receivers on every corner near the nose
    for kc in range(8):
        pc = radians(45 * kc + 22.5)
        mb.push(radial_frame(pc, X_BUS[0] + 8 * 0.93, (OCT - (OCT - BUS_R1) * 0.93) / C8 + 0.02))
        mb.box((0.16, 0.16, 0.08), loc=(0, 0, 0.03), mat='paint_grey')
        mb.sphere(0.06, loc=(0, 0, 0.09), mat='glass_dark', segs=12, rings=8)
        mb.pop()
    return mb.build(parent=root)


def bus_decals(root, hull_number):
    # hull number on the diagonal faces
    for k in (1, 3, 5, 7):
        ph = radians(45 * k)
        text_decal(hull_number, 0.44, root, _upright(bus_frame(k, 0.685, lift=0.05), ph), mat='stencil_black')


class ForwardBus(Part):
    """Tapered octagonal forward bus, 8 m long, with the ship's sensors and the hull number. Its aft face
    matches the weapons module (or the forward bulkhead of the tank section)."""
    NAME = "ForwardBus"
    X0 = X_BUS[0]
    LENGTH = X_BUS[1] - X_BUS[0]
    NOTES = [
        [r"^ForwardBus", "Forward bus", "Laser generator bank, computer vault, radar faces, infrared sensors and star trackers"],
    ]

    def build(self, ship, mount):
        build_forward_bus(mount)
        detail_bus(mount)
        bus_decals(mount, ship.hull_number)
