"""Reference stations: the hull coordinates the library parts were first drawn against.

Each part's geometry is written in these coordinates (metres along the axis from the aft end of the
reference hull, the standard Sarissa). A ship does not have to put a part at its reference station:
Ship.add() hangs every part from a mount that carries it to wherever it is actually placed. So these
numbers describe the parts, not any particular ship."""
from math import pi, cos, atan

# aft half
X_THROAT = 7.0
X_ENG_FWD = 19.0
X_SHIELD_FWD = 21.0
X_PWR_FWD = 30.5
X_SPINE_FWD = 64.1            # forward end of the reference spine (seven 4.8 m bays)
SPINE_HALF = 1.3              # half width of the square spine truss
BAY_PITCH = 4.8               # one radiator bay of spine
CAGE_R = 2.75                 # engine thrust cage
SRC_X = 9.0                   # aft end of the plasma column: apex of the shadow cone
SHIELD_RIM_R = 3.5            # rim radius of the shadow shield at its forward face
HOOPS = [(5.3, 2.20, 0.23), (3.1, 3.05, 0.26), (0.75, 3.90, 0.29)]   # magnetic nozzle: x, major R, tube r
COIL_X = [8.5 + 1.26 * i for i in range(8)]
FRAMES = [7.2, 10.15, 13.1, 16.05, 19.0]

# forward half (octagonal hull)
X_WPN = (98.0, 111.0)
X_BUS = (111.0, 119.0)
OCT = 3.5                     # weapons module, half distance across flats
OCT_IN = 3.38
BUS_R1 = 2.2
C8 = cos(pi / 8)
BUS_BETA = atan((OCT - BUS_R1) / (X_BUS[1] - X_BUS[0]))
