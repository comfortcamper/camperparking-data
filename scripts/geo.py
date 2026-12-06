"""Koppelt hoogtebalken en hoogtes op toegangswegen aan de parking waar ze bij horen.

Werkt zonder osmium, zodat het los te testen is. Afstanden in meter op een vlakke
benadering rond de parking (ruim nauwkeurig genoeg voor enkele tientallen meter).

Een punt telt voor een parking als het
  - binnen de omtrek ligt, of
  - op of vlak bij de omtrek ligt (balk: 20 m, punt van een weg met hoogte: 15 m), of
  - bij een parking zonder omtrek (alleen een punt in OSM): binnen 50 m (balk) of 25 m (weg).
"""
import math

CELL = 200            # rasterhokjes van 1/200 graad (± 550 m)
BARRIER_EDGE = 20     # m
WAY_EDGE = 15         # m
BARRIER_POINT = 50    # m
WAY_POINT = 25        # m
_SEARCH = max(BARRIER_POINT, WAY_POINT, BARRIER_EDGE, WAY_EDGE) + 5


class PointIndex:
    """Raster met hoogtepunten: (lat, lon, hoogte_cm of None, 'b' balk of 'w' weg)."""

    def __init__(self):
        self.cells = {}
        self.count = 0

    def add(self, lat, lon, h, src):
        key = (math.floor(lat * CELL), math.floor(lon * CELL))
        self.cells.setdefault(key, []).append((lat, lon, h, src))
        self.count += 1

    def near(self, minlat, minlon, maxlat, maxlon):
        for la in range(math.floor(minlat * CELL), math.floor(maxlat * CELL) + 1):
            for lo in range(math.floor(minlon * CELL), math.floor(maxlon * CELL) + 1):
                for p in self.cells.get((la, lo), ()):
                    if minlat <= p[0] <= maxlat and minlon <= p[1] <= maxlon:
                        yield p


def _proj(lat0):
    kx = 111320.0 * math.cos(math.radians(lat0))
    ky = 110540.0
    return lambda lat, lon: (lon * kx, lat * ky)


def _seg_dist(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    L = dx * dx + dy * dy
    t = 0.0 if L == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / L))
    cx, cy = ax + t * dx, ay + t * dy
    return math.hypot(px - cx, py - cy)


def _inside(px, py, ring):
    c = False
    n = len(ring)
    for i in range(n):
        ax, ay = ring[i]
        bx, by = ring[i - 1]
        if (ay > py) != (by > py) and px < (bx - ax) * (py - ay) / (by - ay) + ax:
            c = not c
    return c


def match(index, lat, lon, rings=None):
    """Geeft (laagste gekende hoogte in cm of None, True als er een balk zonder hoogte bij ligt).

    rings: lijst van ringen/lijnen [(lat, lon), ...] voor parkings met een omtrek, anders None.
    """
    if index.count == 0:
        return None, False
    pts = [p for r in (rings or []) for p in r]
    if pts:
        minlat = min(p[0] for p in pts); maxlat = max(p[0] for p in pts)
        minlon = min(p[1] for p in pts); maxlon = max(p[1] for p in pts)
    else:
        minlat = maxlat = lat
        minlon = maxlon = lon
    dlat = _SEARCH / 110540.0
    dlon = _SEARCH / (111320.0 * max(0.01, math.cos(math.radians(lat))))
    cand = list(index.near(minlat - dlat, minlon - dlon, maxlat + dlat, maxlon + dlon))
    if not cand:
        return None, False
    pr = _proj(lat)
    shapes = []
    for r in (rings or []):
        xy = [pr(a, b) for a, b in r]
        if len(xy) >= 2:
            closed = len(xy) >= 4 and xy[0] == xy[-1]
            shapes.append((xy, closed))
    best, unknown = None, False
    cx, cy = pr(lat, lon)
    for plat, plon, h, src in cand:
        px, py = pr(plat, plon)
        if shapes:
            lim = BARRIER_EDGE if src == "b" else WAY_EDGE
            hit = False
            for xy, closed in shapes:
                if closed and _inside(px, py, xy):
                    hit = True
                    break
                if any(_seg_dist(px, py, *xy[i - 1], *xy[i]) <= lim for i in range(1, len(xy))):
                    hit = True
                    break
        else:
            lim = BARRIER_POINT if src == "b" else WAY_POINT
            hit = math.hypot(px - cx, py - cy) <= lim
        if not hit:
            continue
        if h is None:
            unknown = True
        elif best is None or h < best:
            best = h
    return best, unknown
