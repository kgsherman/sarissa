"""The ship framework.

A ship is a stack of parts along the +X axis, aft end first, with small units (guns, thruster pods,
dishes) mounted on frames that the parts publish:

    ship = Ship("Sarissa-class ACS", class_word="SARISSA", hull_number="ACS-04")
    ship.add(FusionEngine())
    ship.add(ShadowShield())
    power = ship.add(PowerModule())
    ship.add(Spine(bays=7))
    ...
    units.pd_gun(ship, "PD_aft_dorsal", ship.mounts["PD_aft_dorsal"])

Conventions, everywhere in the kit: metres; +X toward the nose with x = 0 at the aft end of the ship;
+Z dorsal; the radiators lie in the XY plane.

Each part's geometry is written in the coordinates of the reference hull it was first drawn for
(parts/ref.py). Ship.add() hangs the part from an empty, its mount, which carries it from there to
its place in this ship, so a part can sit at any station, be scaled, or be used twice.
"""
import bpy
from mathutils import Matrix, Vector

from . import geo, mats
from .geo import T, S, empty

# Descriptions for objects that no part claims (see Ship.notes).
GENERIC_NOTES = [
    [r"^Decal|^txt_", "Hull marking", "Stencilled lettering"],
]


# Whole-ship views every ship gets in the viewers: the direction to look from, in ship axes.
DEFAULT_VIEWS = [
    {"name": "Three-quarter", "fit": [129, -96, 51]},
    {"name": "Stern", "fit": [-120, -84, 42]},
    {"name": "Side", "fit": [0, -1, 0.02], "margin": 0.16},
    {"name": "Top", "fit": [0, -0.0005, 1], "margin": 0.16},
]


class Part:
    """One section of a ship (engine, spine, tank section ...).

    Subclasses set NAME, X0 (the reference station of the part's aft face), LENGTH, and NOTES (what a
    viewer says about its objects: [name pattern, title, description]), and implement build().
    Parts that take dimensions compute LENGTH in __init__.
    """
    NAME = "Part"
    X0 = 0.0
    LENGTH = 0.0
    NOTES = []

    def __init__(self, scale=1.0, tag=""):
        self.scale = scale        # uniform scale of the whole part: a bigger or smaller unit of the same family
        self.tag = tag            # appended to every object name; give the second copy of a part in one ship a tag
        self.ship = None
        self.x = None             # station of the aft face in the ship, set by Ship.add
        self.matrix = Matrix.Identity(4)
        self.mount = None

    @property
    def length(self):
        return self.LENGTH * self.scale

    def station(self, x_ref):
        """Where a reference station of this part ends up along the ship."""
        return self.x + (x_ref - self.X0) * self.scale

    def frame(self, local):
        """A 4x4 frame given in the part's reference coordinates, in ship coordinates."""
        return self.matrix @ local

    def build(self, ship, mount):
        """Create the part's objects as children of `mount`. Publish mounting frames with
        ship.mounts[name] = self.frame(...)."""
        raise NotImplementedError


class Ship:
    def __init__(self, name, class_word, hull_number, root_name=None):
        self.name = name
        self.class_word = class_word      # stencilled on tanks and labels
        self.hull_number = hull_number
        self.root = empty(root_name or name.replace(" ", "_"), size=2.0)
        self.x = 0.0                      # station where the next part goes
        self.parts = []
        self.mounts = {}                  # name -> 4x4 frame in ship coordinates, +Z out of the hull
        self.anim = []                    # (objects, pose(deploy)) for everything that folds
        self.controls = []                # things a viewer can pose: see parts/turret.py
        self.extra_notes = []
        self.cache = {}                   # shared meshes of mounted units
        self.plasma_x = None              # aft end of the plasma column: apex of the shadow cone
        self.shadow_slope = None
        self._in_shadow = []

    # ---- assembling --------------------------------------------------------------------------------
    def add(self, part, gap=0.0, x=None):
        """Mount `part` with its aft face at station x (default: where the last part ended, plus gap)."""
        x = self.x + gap if x is None else x
        part.ship, part.x = self, x
        part.matrix = T((round(x - part.X0 * part.scale, 6), 0, 0)) @ S(part.scale)
        geo.NAME_TAG = part.tag
        try:
            part.mount = empty(part.NAME + "_Mount", parent=self.root, matrix=part.matrix, size=1.0)
            part.build(self, part.mount)
        finally:
            geo.NAME_TAG = ""
        self.x = max(self.x, x + part.length)
        self.parts.append(part)
        return part

    def part(self, name):
        for p in self.parts:
            if p.NAME + p.tag == name:
                return p
        raise KeyError(name)

    # ---- the shadow cone -------------------------------------------------------------------------------
    def set_shadow(self, rim_x, rim_r):
        """Called by the shadow shield: the cone from the plasma column past the shield's rim."""
        if self.plasma_x is None:
            raise RuntimeError("a shadow shield needs an engine aft of it")
        self.shadow_slope = rim_r / (rim_x - self.plasma_x)

    def shadow_radius(self, x):
        return (x - self.plasma_x) * self.shadow_slope

    def must_shadow(self, label, x, r):
        """A part declares a point (station x, radius r) that has to stay inside the shadow cone."""
        self._in_shadow.append((label, x, r))

    def shadow_report(self):
        """[(label, x, r, allowed radius)] for every declared point that sticks out of the cone.
        A ship with no reactor has no cone and nothing to report; one with a reactor and no shield
        has every point outside."""
        if self.plasma_x is None:
            return []
        if self.shadow_slope is None:
            return [(l, x, r, 0.0) for (l, x, r) in self._in_shadow]
        return [(l, x, r, self.shadow_radius(x)) for (l, x, r) in self._in_shadow if r > self.shadow_radius(x)]

    # ---- folding and animation -----------------------------------------------------------------------
    def pose(self, deploy):
        for _objs, pose in self.anim:
            pose(deploy)

    def keyframe(self, scene, n_frames, deploy, glow):
        """Keys the fold from stowed (frame 1) to deployed (frame n_frames), with the radiator glow."""
        scene.frame_start, scene.frame_end = 1, n_frames
        keys = sorted(set([1, n_frames] + list(range(1, n_frames + 1, max(1, n_frames // 24)))))
        for fr in keys:
            d = (fr - 1) / (n_frames - 1)
            for objs, pose in self.anim:
                pose(d)
                for o in objs:
                    o.keyframe_insert("location", frame=fr)
                    o.keyframe_insert("rotation_euler", frame=fr)
            g = max(0.0, min(1.0, (d - 0.7) / 0.3)) * glow
            for _nt, node in mats.GLOW_NODES:
                node.outputs[0].default_value = g
                node.outputs[0].keyframe_insert("default_value", frame=fr)
        scene.frame_set(n_frames if deploy > 0.5 else 1)
        return sum(len(o) for o, _ in self.anim), len(keys)

    # ---- facts about the finished ship -----------------------------------------------------------------
    def points(self):
        """World-space bounding-box corners of everything drawn, without the exhaust."""
        bpy.context.view_layer.update()
        pts = []
        for o in bpy.data.objects:
            if o.type == 'MESH' and not o.name.startswith(("ExhaustPlume", "PlasmaCore")):
                pts.extend(o.matrix_world @ Vector(c) for c in o.bound_box)
        return pts

    def stations(self):
        """[(part name, aft station, forward station)], aft to forward."""
        return [(p.NAME + p.tag, round(p.x, 3), round(p.x + p.length, 3)) for p in self.parts]

    def notes(self):
        """[pattern, title, description] for a viewer's part labels; the first matching pattern wins."""
        out, seen = [], set()
        for row in [r for p in self.parts for r in p.NOTES] + self.extra_notes + GENERIC_NOTES:
            if row[0] not in seen:
                seen.add(row[0])
                out.append(list(row))
        return out
