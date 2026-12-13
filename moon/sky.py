"""The sky from the time alone: where the sun, the moon and the naked-eye planets are, and what
follows from that (signs, distance, rising and setting, stations). No tables on disk and no network:
the sun and moon are Meeus's series (Astronomical Algorithms ch. 25 and 47, the moon's cut to its
larger terms: good to about 0.01 degrees and 20 km), the planets JPL's mean elements for 1800-2050
(arcminutes for Mercury to Mars, about 0.1 degrees for Jupiter and Saturn)."""
import math
from datetime import datetime, timedelta, timezone
from functools import lru_cache

J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc)
DAY = timedelta(days=1)
SIGNS = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo",
         "Libra", "Scorpio", "Sagittarius", "Capricorn", "Aquarius", "Pisces"]
rad, deg = math.radians, math.degrees


def sind(x):
    return math.sin(rad(x))


def cosd(x):
    return math.cos(rad(x))


def days(t):
    """Days since J2000, UT."""
    return (t - J2000) / DAY


def centuries(t):
    """Julian centuries since J2000 in the ephemerides' uniform time: UT plus 69 s (the 2020s)."""
    return (days(t) + 69 / 86400) / 36525


def wrap(x):
    """An angle difference as -180..180."""
    return (x + 180) % 360 - 180


# ---- the sun and the moon -------------------------------------------------------------------------

def sun(T):
    """The sun's apparent ecliptic longitude of date, degrees."""
    m = 357.52911 + 35999.05029 * T
    c = (1.914602 - 0.004817 * T) * sind(m) + (0.019993 - 0.000101 * T) * sind(2 * m) + 0.000289 * sind(3 * m)
    return (280.46646 + 36000.76983 * T + 0.0003032 * T * T + c - 0.00569 - 0.00478 * sind(125.04 - 1934.136 * T)) % 360


# Meeus table 47.A: multiples of D, M, M', F; the longitude's sine term (1e-6 degrees) and the
# distance's cosine term (m). The terms under a thousandth of a degree are left out.
_LR = [(0, 0, 1, 0, 6288774, -20905355), (2, 0, -1, 0, 1274027, -3699111), (2, 0, 0, 0, 658314, -2955968),
       (0, 0, 2, 0, 213618, -569925), (0, 1, 0, 0, -185116, 48888), (0, 0, 0, 2, -114332, -3149),
       (2, 0, -2, 0, 58793, 246158), (2, -1, -1, 0, 57066, -152138), (2, 0, 1, 0, 53322, -170733),
       (2, -1, 0, 0, 45758, -204586), (0, 1, -1, 0, -40923, -129620), (1, 0, 0, 0, -34720, 108743),
       (0, 1, 1, 0, -30383, 104755), (2, 0, 0, -2, 15327, 10321), (0, 0, 1, 2, -12528, 0),
       (0, 0, 1, -2, 10980, 79661), (4, 0, -1, 0, 10675, -34782), (0, 0, 3, 0, 10034, -23210),
       (4, 0, -2, 0, 8548, -21636), (2, 1, -1, 0, -7888, 24208), (2, 1, 0, 0, -6766, 30824),
       (1, 0, -1, 0, -5163, -8379), (1, 1, 0, 0, 4987, -16675), (2, -1, 1, 0, 4036, -12831),
       (2, 0, 2, 0, 3994, -10445), (4, 0, 0, 0, 3861, -11650), (2, 0, -3, 0, 3665, 14403),
       (0, 1, -2, 0, -2689, -7003), (2, 0, -1, 2, -2602, 0), (2, -1, -2, 0, 2390, 10056),
       (1, 0, 1, 0, -2348, 6322), (2, -2, 0, 0, 2236, -9884), (0, 1, 2, 0, -2120, 5751),
       (0, 2, 0, 0, -2069, 0), (2, -2, -1, 0, 2048, -4950), (2, 0, 1, -2, -1773, 4130),
       (2, 0, 0, 2, -1595, 0), (4, -1, -1, 0, 1215, -3958), (0, 0, 2, 2, -1110, 0),
       (2, 0, -1, -2, 0, 8752), (0, 0, 2, -2, -381, -4421)]
# Table 47.B: the latitude's sine term (1e-6 degrees).
_B = [(0, 0, 0, 1, 5128122), (0, 0, 1, 1, 280602), (0, 0, 1, -1, 277693), (2, 0, 0, -1, 173237),
      (2, 0, -1, 1, 55413), (2, 0, -1, -1, 46271), (2, 0, 0, 1, 32573), (0, 0, 2, 1, 17198),
      (2, 0, 1, -1, 9266), (0, 0, 2, -1, 8822), (2, -1, 0, -1, 8216), (2, 0, -2, -1, 4324),
      (2, 0, 1, 1, 4200), (2, 1, 0, -1, -3359), (2, -1, -1, 1, 2463), (2, -1, 0, 1, 2211),
      (2, -1, -1, -1, 2065), (0, 1, -1, -1, -1870), (4, 0, -1, -1, 1828), (0, 1, 0, 1, -1794),
      (0, 0, 0, 3, -1749), (0, 1, -1, 1, -1565), (1, 0, 0, 1, -1491), (0, 1, 1, 1, -1475),
      (0, 1, 1, -1, -1410), (0, 1, 0, -1, -1344), (1, 0, 0, -1, -1335), (0, 0, 3, 1, 1107),
      (4, 0, 0, -1, 1021)]


@lru_cache(maxsize=4096)
def moon(T):
    """The moon's apparent ecliptic longitude and latitude of date (degrees) and the distance
    between the centres of the earth and the moon (km)."""
    lp = 218.3164477 + 481267.88123421 * T - 0.0015786 * T * T
    d = 297.8501921 + 445267.1114034 * T - 0.0018819 * T * T
    m = 357.5291092 + 35999.0502909 * T
    mp = 134.9633964 + 477198.8675055 * T + 0.0087414 * T * T
    f = 93.2720950 + 483202.0175233 * T - 0.0036539 * T * T
    e = 1 - 0.002516 * T                      # the sun's terms shrink with the earth's eccentricity
    a1, a2, a3 = 119.75 + 131.849 * T, 53.09 + 479264.290 * T, 313.45 + 481266.484 * T
    sl = 3958 * sind(a1) + 1962 * sind(lp - f) + 318 * sind(a2)
    sr = 0.0
    for kd, km, kmp, kf, cl, cr in _LR:
        arg = rad(kd * d + km * m + kmp * mp + kf * f)
        k = e ** abs(km)
        sl += cl * k * math.sin(arg)
        sr += cr * k * math.cos(arg)
    sb = (-2235 * sind(lp) + 382 * sind(a3) + 175 * sind(a1 - f) + 175 * sind(a1 + f)
          + 127 * sind(lp - mp) - 115 * sind(lp + mp))
    for kd, km, kmp, kf, cb in _B:
        sb += cb * e ** abs(km) * sind(kd * d + km * m + kmp * mp + kf * f)
    nutation = -0.00478 * sind(125.04 - 1934.136 * T)
    return (lp + sl / 1e6 + nutation) % 360, sb / 1e6, 385000.56 + sr / 1000


def elongation(t):
    """How far the moon is east of the sun along the ecliptic, 0..360: 0 new, 180 full."""
    T = centuries(t)
    return (moon(T)[0] - sun(T)) % 360


def sign(lon):
    """The tropical sign an ecliptic longitude of date is in."""
    return SIGNS[int(lon % 360 // 30)]


def moon_sign(t):
    """The sign the moon is in, and when it leaves it."""
    lon = moon(centuries(t))[0]
    edge = (lon // 30 + 1) * 30
    when = t + DAY * ((edge - lon) / 13.18)
    for _ in range(4):                        # 13.18 degrees a day is the mean; a few steps settle it
        when += DAY * (wrap(edge - moon(centuries(when))[0]) / 13.18)
    return sign(lon), when


def distance(t):
    """Centre to centre, km."""
    return moon(centuries(t))[2]


def apsis(t, nearest):
    """The next perigee (nearest) or apogee after t: (when, km), the time good to half an hour."""
    k = 1 if nearest else -1
    f = lambda x: k * distance(x)             # noqa: E731
    a = t - DAY                               # from a day back, so one that is hours away is bracketed
    fa, fb = f(a), f(a + DAY)
    while True:
        fc = f(a + DAY * 2)
        if fa > fb <= fc:                     # a minimum within these two days: golden section
            g = (math.sqrt(5) - 1) / 2
            lo, hi = a, a + DAY * 2
            x1, x2 = hi - (hi - lo) * g, lo + (hi - lo) * g
            f1, f2 = f(x1), f(x2)
            for _ in range(9):                # 48 hours to under one
                if f1 < f2:
                    hi, x2, f2 = x2, x1, f1
                    x1 = hi - (hi - lo) * g
                    f1 = f(x1)
                else:
                    lo, x1, f1 = x1, x2, f2
                    x2 = lo + (hi - lo) * g
                    f2 = f(x2)
            when = lo + (hi - lo) / 2
            if when > t:
                return when, distance(when)
        a, fa, fb = a + DAY, fb, fc


# ---- rising and setting ---------------------------------------------------------------------------

def _above(t, lat, lon, body):
    """Degrees the body's centre stands above the altitude at which its upper limb touches the
    horizon: -0.833 for the sun (refraction and its radius); the moon's also has its parallax."""
    T = centuries(t)
    if body == "sun":
        l, b, h0 = sun(T), 0.0, -0.8333
    else:
        l, b, km = moon(T)
        h0 = 0.7275 * deg(math.asin(6378.14 / km)) - 0.5667
    eps = 23.4393 - 0.0130 * T
    ra = math.atan2(sind(l) * cosd(eps) - math.tan(rad(b)) * sind(eps), cosd(l))
    dec = math.asin(sind(b) * cosd(eps) + cosd(b) * sind(eps) * sind(l))
    hour = rad(280.46061837 + 360.98564736629 * days(t) + lon) - ra      # sidereal time less RA
    alt = math.asin(sind(lat) * math.sin(dec) + cosd(lat) * math.cos(dec) * math.cos(hour))
    return deg(alt) - h0


def is_up(t, lat, lon, body):
    return _above(t, lat, lon, body) > 0


def rise_set(t, lat, lon, body):
    """When the sun or the moon ("sun", "moon") rises and sets on t's local day at lat, lon (degrees,
    north and east positive): (rise, set) in t's timezone, None for one that doesn't happen that day
    (the moon skips a rising and a setting each month; near the poles either may skip many)."""
    start = t.replace(hour=0, minute=0, second=0, microsecond=0)
    end = (start + DAY).astimezone(timezone.utc)      # the next local midnight, whatever the clocks do
    start = start.astimezone(timezone.utc)
    hours = round((end - start) / timedelta(hours=1))
    out = [None, None]
    a, fa = start, _above(start, lat, lon, body)
    for i in range(1, hours + 1):
        b = start + timedelta(hours=i)
        fb = _above(b, lat, lon, body)
        if (fa < 0) != (fb < 0) and out[fa >= 0] is None:
            lo, hi, rising = a, b, fa < 0
            for _ in range(10):                       # an hour halved ten times: under four seconds
                mid = lo + (hi - lo) / 2
                if (_above(mid, lat, lon, body) < 0) == rising:
                    lo = mid
                else:
                    hi = mid
            out[fa >= 0] = lo.astimezone(t.tzinfo)
        a, fa = b, fb
    return tuple(out)


# ---- the planets ----------------------------------------------------------------------------------

# JPL's "approximate positions of the planets", 1800-2050: a (au), e, inclination, mean longitude,
# longitude of perihelion, of the node (degrees, J2000 ecliptic), each with its change per century.
_ELEMENTS = {
    "Mercury": ((0.38709927, 0.20563593, 7.00497902, 252.25032350, 77.45779628, 48.33076593),
                (0.00000037, 0.00001906, -0.00594749, 149472.67411175, 0.16047689, -0.12534081)),
    "Venus": ((0.72333566, 0.00677672, 3.39467605, 181.97909950, 131.60246718, 76.67984255),
              (0.00000390, -0.00004107, -0.00078890, 58517.81538729, 0.00268329, -0.27769418)),
    "Earth": ((1.00000261, 0.01671123, -0.00001531, 100.46457166, 102.93768193, 0.0),
              (0.00000562, -0.00004392, -0.01294668, 35999.37244981, 0.32327364, 0.0)),
    "Mars": ((1.52371034, 0.09339410, 1.84969142, -4.55343205, -23.94362959, 49.55953891),
             (0.00001847, 0.00007882, -0.00813131, 19140.30268499, 0.44441088, -0.29257343)),
    "Jupiter": ((5.20288700, 0.04838624, 1.30439695, 34.39644051, 14.72847983, 100.47390909),
                (-0.00011607, -0.00013253, -0.00183714, 3034.74612775, 0.21252668, 0.20469106)),
    "Saturn": ((9.53667594, 0.05386179, 2.48599187, 49.95424423, 92.59887831, 113.66242448),
               (-0.00125060, -0.00050991, 0.00193609, 1222.49362201, -0.41897216, -0.28867794)),
}
PLANETS = ("Mercury", "Venus", "Mars", "Jupiter", "Saturn")


def _helio(name, T):
    """Heliocentric x, y in the J2000 ecliptic, au."""
    a, e, inc, ml, peri, node = (v + r * T for v, r in zip(*_ELEMENTS[name]))
    m = rad(wrap(ml - peri))
    ea = m
    for _ in range(8):                        # Kepler's equation; e is at most 0.21
        ea = m + e * math.sin(ea)
    xp, yp = a * (math.cos(ea) - e), a * math.sqrt(1 - e * e) * math.sin(ea)
    w, o, ci = rad(peri - node), rad(node), cosd(inc)
    cw, sw, co, so = math.cos(w), math.sin(w), math.cos(o), math.sin(o)
    return ((cw * co - sw * so * ci) * xp + (-sw * co - cw * so * ci) * yp,
            (cw * so + sw * co * ci) * xp + (-sw * so + cw * co * ci) * yp)


def planet(name, t):
    """A planet's geocentric ecliptic longitude of date, degrees (the light's travel time, minutes
    of arc at most, is ignored)."""
    T = centuries(t)
    (x, y), (ex, ey) = _helio(name, T), _helio("Earth", T)
    return (deg(math.atan2(y - ey, x - ex)) + 1.3969 * T) % 360     # precession since J2000


def _retro(name, t):
    return wrap(planet(name, t + DAY / 2) - planet(name, t - DAY / 2)) < 0


def retrograde(name, t):
    """(is it moving backwards through the signs now, when that next changes): the next station."""
    now = _retro(name, t)
    a = t
    while _retro(name, a + DAY) == now:       # Mercury's longest run is about a hundred days
        a += DAY
    lo, hi = a, a + DAY
    for _ in range(6):
        mid = lo + (hi - lo) / 2
        if _retro(name, mid) == now:
            lo = mid
        else:
            hi = mid
    return now, hi
