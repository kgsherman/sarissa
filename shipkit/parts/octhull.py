"""Frames on the octagonal forward hull (weapons module and tapered bus)."""
import bpy
from math import pi, sin, cos, tan, radians, sqrt, atan, atan2
from mathutils import Vector, Matrix

from ..geo import MB, T, RX, RY, RZ, S, polar, radial_frame, empty, instance, text_decal, fillet_path, tagged, X, Y, Z
from .. import mats
from .ref import *


def oct_frame(k, x, r=OCT):
    return radial_frame(radians(45 * k), x, r)


def bus_frame(k, s, lift=0.04):
    """Frame on face k of the tapered forward bus; s = 0..1 from aft to forward edge."""
    x = X_BUS[0] + (X_BUS[1] - X_BUS[0]) * s
    r = OCT - (OCT - BUS_R1) * s
    return radial_frame(radians(45 * k), x, r) @ RY(BUS_BETA) @ T((0, 0, lift))
