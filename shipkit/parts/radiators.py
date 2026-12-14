"""Folding radiator arrays: accordion panels on scissor arms in armoured bays."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from .ref import *
from .common import capsule, dome, align_x, _mesh_of, _obj, _collars, _upright, _bolts_z, _bolts_y, FACE_AFT, FACE_FWD, SIDE_NEG, SIDE_POS


def _panel_fittings(mb, wx, ly, frame_mat, hose_mat='braid'):
    """Hardware common to both radiator types: hinge leaves, stack cup-cones, flex-hose pigtails."""
    for sy in (-1, 1):
        for xk in (-wx / 2 + 0.5, 0, wx / 2 - 0.5):
            mb.cyl(0.038, 0.26, loc=(xk, sy * ly / 2, 0), axis=X, mat=frame_mat, segs=8)
            mb.box((0.3, 0.1, 0.016), loc=(xk, sy * (ly / 2 - 0.06), 0.022), mat=frame_mat)
            mb.box((0.3, 0.1, 0.016), loc=(xk, sy * (ly / 2 - 0.06), -0.022), mat=frame_mat)
        # braided flex hoses carry coolant across each hinge line
        for sx in (-1, 1):
            xh = sx * (wx / 2 - 0.22)
            mb.tube([(xh, sy * (ly / 2 - 0.16), 0.03), (xh, sy * (ly / 2 - 0.06), 0.085), (xh, sy * (ly / 2 + 0.015), 0.085)],
                    0.02, mat=hose_mat, segs=6, fillet=0.04)
            mb.cyl(0.028, 0.05, loc=(xh, sy * (ly / 2 - 0.16), 0.03), axis=Y, mat='steel', segs=8)
    # cup-and-cone fittings: when folded, the stack is preloaded through these for launch and thrust loads
    for sx in (-1, 1):
        for sy in (-1, 1):
            mb.cyl(0.045, 0.075, loc=(sx * wx * 0.3, sy * ly * 0.23, 0), axis=Z, mat=frame_mat, segs=10)


def make_hot_panel(wx=4.4, ly=1.55):
    mb = MB("HotRadiatorPanel")
    mb.box((wx, ly, 0.03), mat='cc_fin')
    n = 20
    for i in range(n):
        xi = -wx / 2 + 0.11 + i * (wx - 0.22) / (n - 1)
        mb.cyl(0.032, ly - 0.06, loc=(xi, 0, 0), axis=Y, mat='cc_pipe', segs=8)
    mb.cyl(0.048, wx - 0.1, loc=(0, -ly / 2 + 0.06, 0), axis=X, mat='cc_pipe', segs=10)
    for i in range(5):                                           # evaporator saddle clamps
        mb.box((0.07, 0.13, 0.115), loc=(-wx / 2 + 0.33 + i * (wx - 0.66) / 4, -ly / 2 + 0.06, 0), mat='niobium')
    for sx in (-1, 1):
        mb.box((0.05, ly, 0.065), loc=(sx * (wx / 2 - 0.025), 0, 0), mat='niobium')
    for yy in (-ly * 0.17, ly * 0.3):                            # cross stiffeners
        mb.box((wx - 0.1, 0.028, 0.078), loc=(0, yy, 0), mat='niobium')
    _panel_fittings(mb, wx, ly, 'niobium')
    return _mesh_of(mb)


def make_white_panel(wx=3.2, ly=1.4):
    mb = MB("ServiceRadiatorPanel")
    mb.box((wx, ly, 0.024), mat='rad_white')
    n = 11
    for i in range(n):
        xi = -wx / 2 + 0.14 + i * (wx - 0.28) / (n - 1)
        mb.box((0.03, ly - 0.08, 0.034), loc=(xi, 0, 0), mat='rad_white')
    for sx in (-1, 1):
        mb.box((0.04, ly, 0.05), loc=(sx * (wx / 2 - 0.02), 0, 0), mat='alu')
    for sy in (-1, 1):
        mb.box((wx - 0.08, 0.035, 0.044), loc=(0, sy * (ly / 2 - 0.018), 0), mat='alu')
    mb.cyl(0.03, wx - 0.06, loc=(0, -ly / 2 + 0.07, 0), axis=X, mat='alu', segs=8)
    _panel_fittings(mb, wx, ly, 'alu')
    return _mesh_of(mb)


def make_standoff_link(wx=4.4, ly=1.55):
    """A link of the accordion with no radiating surface: an open frame carrying the insulated coolant
    lines out to the first hot panel. It folds like a panel and holds the hot panels off the hull."""
    mb = MB("RadiatorStandoffLink")
    for sx in (-1, 1):
        mb.box((0.05, ly, 0.065), loc=(sx * (wx / 2 - 0.025), 0, 0), mat='niobium')
        xp = sx * (wx / 2 - 0.22)                                # supply and return, under foil insulation
        mb.cyl(0.055, ly - 0.3, loc=(xp, 0, 0), axis=Y, mat='mli_gold', segs=12)
        for yy in (-ly / 2 + 0.15, 0.0, ly / 2 - 0.15):
            mb.box((0.16, 0.05, 0.14), loc=(xp, yy, 0), mat='niobium')
    for yy in (-ly / 2 + 0.03, ly / 2 - 0.03):                   # end beams on the hinge lines
        mb.box((wx - 0.1, 0.05, 0.065), loc=(0, yy, 0), mat='niobium')
    half = wx / 2 - 0.3
    for sx in (-1, 1):                                           # diagonal braces keep the open frame square
        mb.rod((sx * 0.05, -ly / 2 + 0.05, 0), (sx * half, ly / 2 - 0.05, 0), 0.022, mat='niobium', segs=6)
    mb.box((0.2, 0.2, 0.05), loc=(0, -ly / 2 + 0.1, 0), mat='niobium')
    _panel_fittings(mb, wx, ly, 'niobium')
    return _mesh_of(mb)


def make_arm(length):
    mb = MB("ScissorArm")
    mb.box((0.012, length, 0.07), mat='alu')                     # I-section web and flanges
    for sz in (-1, 1):
        mb.box((0.045, length, 0.008), loc=(0, 0, sz * 0.035), mat='alu')
    for yy in (-length / 2, length / 2, 0):
        mb.cyl(0.045 if yy else 0.035, 0.06, loc=(0, yy, 0), axis=X, mat='steel', segs=10)
        mb.cyl(0.02, 0.09, loc=(0, yy, 0), axis=X, mat='steel_satin', segs=8)
    return _mesh_of(mb)


def build_array(root, name, frame, n, panel_me, arm_me, wx, ly, bay_half_h, deploy,
                skin='paint_white', door_mat='paint_grey', pitch_stow=0.11, label=None, anim=None, hot=True,
                door_swing=264.0, roof_label=True, standoff=0, standoff_me=None):
    """One accordion radiator of n panels in an armoured bay.

    standoff: links without a radiating surface between the bay and the first panel (mesh standoff_me,
    from make_standoff_link). They hold the hot panels away from whatever sits beside the bay.

    frame: 4x4 whose +Y points outward from the hull. wx, ly: panel size along the hull and outward.
    deploy: 0 = stowed with doors shut, 1 = fully extended. anim: list that receives (objects, pose)
    so the ship can fold and unfold the array later. hot: a main 1,250 K array, not a white service one.
    door_swing: degrees each door turns to open. 264 lays it back on the roof of a bay that stands clear
    of the hull; a bay let into a hull needs less (222 lays the door on an octagon's diagonal face).
    roof_label: stencil the bay's number on its roof; turn it off when the roof is inside a hull."""
    base = empty(name, parent=root, matrix=frame, size=0.3)
    n_hot, n = n, n + standoff                             # from here on n counts every link of the stack
    D = 0.38 + pitch_stow * 1.14 * n
    bw = wx + 0.24
    mb = MB(name + "_Bay")
    mb.box((bw, 0.06, 2 * bay_half_h), loc=(0, 0.03, 0), mat=skin)
    for sz in (-1, 1):
        mb.box((bw, D, 0.05), loc=(0, D / 2, sz * bay_half_h), mat=skin)
        for xr in (-bw / 2 + 0.3, -bw / 6, bw / 6, bw / 2 - 0.3):
            mb.box((0.06, D, 0.07), loc=(xr, D / 2, sz * (bay_half_h + 0.05)), mat='alu')
    for sx in (-1, 1):
        mb.box((0.05, D, 2 * bay_half_h), loc=(sx * bw / 2, D / 2, 0), mat=skin)
        mb.box((0.09, D, 0.09), loc=(sx * bw / 2, D / 2, 0), mat='alu')
    # a bay shallower than about 0.7 m keeps its manifolds and drive housings clear of the panel plane
    shallow = bay_half_h < 0.7
    mb.cyl(0.07, bw - 0.3, loc=(0, 0.13, -bay_half_h + 0.3), axis=X, mat='steel_satin', segs=10)
    mb.cyl(0.055, bw - 0.3, loc=(0, 0.13, -bay_half_h + (0.14 if shallow else 0.5)), axis=X, mat='steel_satin', segs=10)
    dh = min(0.4, bay_half_h - 0.22)
    for sx in (-1, 1):   # deployment drive housings
        mb.box((0.3, 0.3, dh), loc=(sx * (bw / 2 - 0.2), 0.22, bay_half_h - 0.1 - dh / 2), mat='paint_dark')
    mb.build(parent=base)

    # doors (hinge empties carry the motion)
    hinges = []
    for sz in (-1, 1):
        hinge = empty(f"{name}_Hinge{'T' if sz > 0 else 'B'}", parent=base, size=0.2)
        hinge.location = (0, D, sz * bay_half_h)
        hinges.append((hinge, sz))
        dm = MB(f"{name}_Door{'T' if sz > 0 else 'B'}")
        h = bay_half_h - 0.004
        dm.box((bw, 0.05, h), loc=(0, 0.025, -sz * h / 2), mat='paint_dark')
        z_top = -0.03 if sz > 0 else h - 0.03
        dm.plates_on_quad((-bw / 2 + 0.03, 0.05, z_top), (bw - 0.06, 0, 0), (0, 0, -(h - 0.06)), 3, 1,
                          gap=0.035, thick=0.028, mat=door_mat, bolts=0.07)
        dm.box((bw - 0.3, 0.012, 0.07), loc=(0, 0.084, -sz * (h - 0.075)), mat='hazard')
        for xr in (-bw / 2 + 0.25, 0, bw / 2 - 0.25):
            dm.cyl(0.04, 0.34, loc=(xr, 0.03, 0), axis=X, mat='steel', segs=8)
            dm.box((0.14, 0.03, 0.12), loc=(xr, 0.09, -sz * (h - 0.2)), mat='steel_satin')
        dm.build(parent=hinge)
        if label and sz > 0:
            text_decal(label, 0.17, hinge, T((0, 0.08, -h * 0.45)) @ RZ(pi) @ RX(pi / 2), mat='stencil_black')

    # panels + scissor arms
    y0 = 0.2
    arm_len = sqrt(ly * ly + 0.3 * 0.3)
    panels, arms = [], []
    for i in range(n):
        if i < standoff:
            panels.append(_obj(standoff_me, f"{name}_Standoff{i}", base, Matrix.Identity(4)))
        else:
            panels.append(_obj(panel_me, f"{name}_Panel{i - standoff}", base, Matrix.Identity(4)))
        for sx in (-1, 1):
            xa = sx * (wx / 2 + 0.06)
            arms.append((_obj(arm_me, f"{name}_ArmA{i}{'L' if sx < 0 else 'R'}", base, Matrix.Identity(4)), i, xa, 1))
            arms.append((_obj(arm_me, f"{name}_ArmB{i}{'L' if sx < 0 else 'R'}", base, Matrix.Identity(4)), i, xa + sx * 0.04, -1))

    def pose(d):
        f_door = max(0.0, min(1.0, d * 5.0))
        f_door = f_door * f_door * (3 - 2 * f_door)
        for hinge, sz in hinges:
            hinge.rotation_euler = (sz * radians(door_swing) * f_door, 0, 0)
        f = max(0.0, min(1.0, (d - 0.12) / 0.88))
        f = f * f * (3 - 2 * f)
        theta = radians(89.0) * (1 - f) + radians(3.5) * f
        pitch = ly * cos(theta) + pitch_stow * sin(theta)
        a = 0.5 * sqrt(max(arm_len ** 2 - pitch ** 2, 0.0))
        ang = atan2(2 * a, pitch)
        for i, pn in enumerate(panels):
            pn.location = (0, y0 + (i + 0.5) * pitch, 0)
            pn.rotation_euler = ((1 if i % 2 == 0 else -1) * theta, 0, 0)
        for (ob, i, xa, sg) in arms:
            ob.location = (xa, y0 + (i + 0.5) * pitch, 0)
            ob.rotation_euler = (sg * ang, 0, 0)

    pose(deploy)
    if anim is not None:
        anim.append(([h for h, _ in hinges] + panels + [a_[0] for a_ in arms], pose))
    bay_detail(base, name, n, wx, bay_half_h, hot, roof_label)
    return base


def bay_detail(base, name, n, wx, h, hot, roof_label=True):
    """Hardware inside and around one folding-radiator bay."""
    D = 0.38 + 0.11 * 1.14 * n
    bw = wx + 0.24
    mb = MB(name + "_BayDetail")
    mb.box((bw - 0.25, 0.012, 2 * h - 0.2), loc=(0, 0.068, 0), mat='mli_fine' if hot else 'mli_silver_fine')
    for sz in (-1, 1):
        for sx in (-1, 1):
            mb.cyl(0.075, 0.3, loc=(sx * (bw / 2 - 0.75), D - 0.03, sz * (h + 0.075)), axis=X, mat='paint_dark', segs=14)
            mb.box((0.14, 0.12, 0.1), loc=(sx * (bw / 2 - 0.98), D - 0.03, sz * (h + 0.07)), mat='steel_satin')
            # root fittings with pyrotechnic release: a wing that is holed and leaking can be cut loose
            mb.box((0.24, 0.12, 0.22), loc=(sx * (bw / 2 - 0.45), -0.03, sz * (h - 0.3)), mat='titanium')
            mb.cyl(0.04, 0.2, loc=(sx * (bw / 2 - 0.45), -0.03, sz * (h - 0.3)), axis=Y, mat='paint_red', segs=8)
    for sx in (-1, 1):
        mb.box((0.07, 0.12, 0.14), loc=(sx * (bw / 2 + 0.035), D - 0.1, 0), mat='steel')
        mb.cyl(0.1, 0.24, loc=(sx * (bw / 2 - 0.55), 0.2, h - 0.16), axis=X, mat='steel_satin', segs=14)
    if roof_label:
        mb.text(name.split('_')[1], 0.42, matrix=T((0, D / 2, h + 0.03)), mat='stencil_black')
    mb.build(parent=base)
