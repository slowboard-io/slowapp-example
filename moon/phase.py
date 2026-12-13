"""The moon's phase from the time alone: how far round from the sun the moon is (sky.py), so the
quarters are good to a couple of minutes, and what a new or full moon brings with it (an eclipse,
a name, a supermoon)."""
import math
from datetime import timedelta
from functools import lru_cache

from . import sky

SYNODIC_DAYS = 29.530588853
NAMES = ["New moon", "Waxing crescent", "First quarter", "Waxing gibbous",
         "Full moon", "Waning gibbous", "Last quarter", "Waning crescent"]


def age(t):
    """The phase as days into a mean month, 0 <= age < SYNODIC_DAYS: 0 new, half of it full."""
    return sky.elongation(t) / 360 * SYNODIC_DAYS


def illumination(t):
    """Lit fraction of the disc, 0..1."""
    return (1 - math.cos(2 * math.pi * age(t) / SYNODIC_DAYS)) / 2


def name(t):
    return NAMES[int(age(t) / SYNODIC_DAYS * 8 + 0.5) % 8]


def next_phase(t, fraction):
    """The next time the moon is `fraction` of the way round (0 new, 0.5 full) after t, in t's zone."""
    return _next(t, fraction).astimezone(t.tzinfo)    # equal times in two zones share a cache entry


@lru_cache(maxsize=512)
def _next(t, fraction):
    target = fraction * 360
    when = t + timedelta(days=(target - sky.elongation(t)) % 360 / 360 * SYNODIC_DAYS)
    for _ in range(4):        # the mean rate lands within hours; each step cuts that about tenfold
        when += timedelta(days=sky.wrap(target - sky.elongation(when)) / 360 * SYNODIC_DAYS)
    return when


def ahead(t, fraction, n):
    """The next n of them."""
    out = []
    for _ in range(n):
        t = next_phase(t, fraction)
        out.append(t)
        t += timedelta(days=1)
    return out


# ---- what comes with a new or a full moon ---------------------------------------------------------

def eclipse(when, lunar):
    """The eclipse at this new moon (or full moon, `lunar`), for the earth as a whole: "total",
    "annular", "hybrid", "partial", "penumbral", or None for the usual month, when the moon passes
    clear of the line. Meeus ch. 54: the shadow's least distance from the centre (gamma) and its
    radius (u), from the mean arguments of the lunation."""
    half = 0.5 if lunar else 0.0
    k = round((sky.days(when) + 2451545 - 2451550.09766) / 29.530588861 - half) + half
    T = k / 1236.85
    E = 1 - 0.002516 * T
    m = 2.5534 + 29.10535670 * k
    mp = 201.5643 + 385.81693528 * k + 0.0107582 * T * T
    f = 160.7108 + 390.67050284 * k - 0.0016118 * T * T
    if abs(sky.sind(f)) > 0.36:               # too far from a node
        return None
    f1 = f - 0.02665 * sky.sind(124.7746 - 1.56375588 * k)
    s, c = sky.sind, sky.cosd
    p = (0.2070 * E * s(m) + 0.0024 * E * s(2 * m) - 0.0392 * s(mp) + 0.0116 * s(2 * mp)
         - 0.0073 * E * s(mp + m) + 0.0067 * E * s(mp - m) + 0.0118 * s(2 * f1))
    q = (5.2207 - 0.0048 * E * c(m) + 0.0020 * E * c(2 * m) - 0.3299 * c(mp)
         - 0.0060 * E * c(mp + m) + 0.0041 * E * c(mp - m))
    g = abs((p * c(f1) + q * s(f1)) * (1 - 0.0048 * abs(c(f1))))
    u = 0.0059 + 0.0046 * E * c(m) - 0.0182 * c(mp) + 0.0004 * c(2 * mp) - 0.0005 * c(m + mp)
    if lunar:
        if 1.0128 - u - g >= 0.5450:          # the umbra's magnitude is 1 or more
            return "total"
        return "partial" if 1.0128 - u - g > 0 else "penumbral" if 1.5573 + u - g > 0 else None
    if g > 1.5433 + u:
        return None
    if g > 0.9972 + abs(u):
        return "partial"
    if u < 0:
        return "total"
    # Between the two the cone's tip reaches the ground on part of the path only.
    return "annular" if u > 0.0047 or g > 0.9972 or u >= 0.00464 * math.sqrt(1 - g * g) else "hybrid"


def next_eclipse(t, lunar):
    """(when, kind) of the next lunar or solar eclipse after t; `when` is the full or new moon,
    within a quarter of an hour of the eclipse's greatest."""
    for when in ahead(t, 0.5 if lunar else 0.0, 14):      # a season comes round every six months
        kind = eclipse(when, lunar)
        if kind:
            return when, kind
    return None, None


# The full moons' traditional (North American almanac) names, by the month they fall in.
MOONS = ["Wolf", "Snow", "Worm", "Pink", "Flower", "Strawberry", "Buck", "Sturgeon", "Corn", "Hunter's",
         "Beaver", "Cold"]


def moon_name(when, before=None):
    """The name of the full moon at `when` (in the timezone it is given in). The one nearest the
    September equinox is the Harvest moon; a second in a calendar month (`before` is the full moon
    before it) is a Blue moon."""
    if before is not None and (before.year, before.month) == (when.year, when.month):
        return "Blue"
    equinox = when.replace(month=9, day=22, hour=18, minute=0)
    if abs(when - equinox) < timedelta(days=SYNODIC_DAYS / 2):
        return "Harvest"
    return MOONS[when.month - 1]


def size(when):
    """A full moon's "supermoon" or "micromoon", else None: within a tenth of the way from that
    orbit's perigee to its apogee, or from its apogee (Espenak's rule; there is no official one)."""
    start = when - timedelta(days=14)         # the perigee and the apogee nearest it
    near, far = sky.apsis(start, True)[1], sky.apsis(start, False)[1]
    rel = (far - sky.distance(when)) / (far - near)
    return "supermoon" if rel >= 0.9 else "micromoon" if rel <= 0.1 else None
