"""Small helpers shared by the parts: profiles, frames, mesh instancing."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats


def capsule(x0, x1, r, n=7):
    """(x, r) profile of a cylinder with hemispherical ends."""
    prof = []
    for k in range(n + 1):
        a = (pi / 2) * k / n
        prof.append((x0 + r - r * cos(a), r * sin(a)))
    for k in range(n, -1, -1):
        a = (pi / 2) * k / n
        prof.append((x1 - r + r * cos(a), r * sin(a)))
    return prof


def dome(x_base, h, r, sign, n=14):
    """(x, r) profile of an elliptical tank dome. sign=-1: apex aft of base; +1: apex forward."""
    pts = []
    for k in range(n + 1):
        a = (pi / 2) * k / n
        pts.append((x_base + sign * h * cos(a), r * sin(a)))
    return pts if sign < 0 else list(reversed(pts))


def align_x(d):
    return X.rotation_difference(Vector(d).normalized()).to_matrix().to_4x4()


def _mesh_of(mb):
    ob = mb.build()
    me = ob.data
    bpy.data.objects.remove(ob)
    return me


def _obj(me, name, parent, matrix):
    o = bpy.data.objects.new(tagged(name), me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = parent
    o.matrix_local = matrix
    return o


def _collars(mb, p0, p1, r, off=0.3, mat='titanium'):
    """End fittings on an existing strut."""
    d = p1 - p0
    if d.length < 2.5 * off:
        return
    u = d.normalized()
    mb.cyl(r * 1.4, 0.16, loc=p0 + u * off, axis=u, mat=mat, segs=8)
    mb.cyl(r * 1.4, 0.16, loc=p1 - u * off, axis=u, mat=mat, segs=8)


def _upright(f, ph):
    return f @ RZ(pi) if -cos(ph) < 0 else f


FACE_AFT = Matrix(((0, 0, -1, 0), (-1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))   # local XY plane -> faces -X
FACE_FWD = Matrix(((0, 0, 1, 0), (1, 0, 0, 0), (0, 1, 0, 0), (0, 0, 0, 1)))     # local XY plane -> faces +X
SIDE_NEG = RX(pi / 2)                    # local XY plane -> faces -Y, glyph up = +Z
SIDE_POS = RZ(pi) @ RX(pi / 2)           # local XY plane -> faces +Y, glyph up = +Z


def _bolts_z(mb, R, n, z, r=0.014, h=0.016, mat='steel', phase=0.0):
    for k in range(n):
        a = phase + 2 * pi * k / n
        mb.cyl(r, h, loc=(R * cos(a), R * sin(a), z + h / 2), axis=Z, mat=mat, segs=6)


def _bolts_y(mb, R, n, c, y, r=0.014, h=0.02, mat='steel'):
    for k in range(n):
        a = 2 * pi * k / n
        mb.cyl(r, h, loc=(c[0] + R * cos(a), y, c[1] + R * sin(a)), axis=Y, mat=mat, segs=6)
