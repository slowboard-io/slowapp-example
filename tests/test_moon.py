"""Moon app unit tests, run inside the base image by the app workflow (PYTHONPATH=.:/opt/slowapp)."""
import unittest
from datetime import datetime, timedelta, timezone

from moon import phase, sky

UTC = timezone.utc


def utc(*a):
    return datetime(*a, tzinfo=UTC)


def near(a, b, **within):
    return abs(a - b) <= timedelta(**within)


class Phase(unittest.TestCase):
    def test_known_moons(self):
        # 2026-10-26 04:12 UTC full moon; 2026-10-10 15:50 UTC new moon (published tables)
        self.assertGreater(phase.illumination(datetime(2026, 10, 26, 4, 12, tzinfo=timezone.utc)), 0.97)
        self.assertLess(phase.illumination(datetime(2026, 10, 10, 15, 50, tzinfo=timezone.utc)), 0.03)

    def test_the_quarters_to_the_minute(self):
        # The same two, and full moons from Espenak's tables (astropixels.com, Full Moon at Perigee).
        for start, f, when in ((utc(2026, 10, 7), 0.0, utc(2026, 10, 10, 15, 50)),
                               (utc(2026, 10, 7), 0.5, utc(2026, 10, 26, 4, 12)),
                               (utc(2026, 1, 1), 0.5, utc(2026, 1, 3, 10, 3)),
                               (utc(2026, 12, 1), 0.5, utc(2026, 12, 24, 1, 28)),
                               (utc(2028, 1, 1), 0.5, utc(2028, 1, 12, 4, 3))):
            self.assertTrue(near(phase.next_phase(start, f), when, minutes=3), (when, phase.next_phase(start, f)))

    def test_next_phase_is_ahead_and_within_a_month(self):
        t = datetime(2026, 10, 7, 16, tzinfo=timezone.utc)
        for f in (0.0, 0.5):
            n = phase.next_phase(t, f)
            self.assertTrue(t <= n < t + timedelta(days=phase.SYNODIC_DAYS))



class KeepClear(unittest.TestCase):
    """On the Slowboard 470 the board draws the app strip over the card, so every full card leaves
    it blank; down the right edge, where the keys are, there's only the card's own key hints."""

    def cards(self):
        from types import SimpleNamespace
        from PIL import Image
        from moon import draw
        t = datetime(2026, 11, 18, 10, tzinfo=timezone(timedelta(hours=-7)))
        ctx = SimpleNamespace(for_=t, now=t, canvas=lambda s, fill: Image.new("RGB", (s.w, s.h), fill))
        surface = SimpleNamespace(w=540, h=960, inks="g16")
        fs = (draw.full, draw.phases, draw.month, draw.year, draw.sky_card)
        self.assertEqual(len(fs), len(draw.FULL_DECK))
        cards = [(f.__name__, draw.key_hints(f(ctx, surface, False), surface, i).convert("RGB")) for i, f in enumerate(fs)]
        # Home again with a place: three lines of facts, the longest it gets.
        return cards + [("full at a place", draw.key_hints(draw.full(ctx, surface, False, (49.28, -123.12)), surface, 0).convert("RGB"))]

    def test_the_full_deck_leaves_the_strip_blank(self):
        from slowapp_kit import grey
        for name, img in self.cards():
            self.assertEqual(img.crop((0, 900, 540, 960)).getcolors(), [(540 * 60, grey(15))], name)

    def test_its_key_hints_and_nothing_else_by_the_keys(self):
        from slowapp_kit import grey
        blank = lambda img, box: img.crop(box).getcolors() == [((box[2] - box[0]) * (box[3] - box[1]), grey(15))]  # noqa: E731
        for name, img in self.cards():
            self.assertFalse(blank(img, (470, 188, 540, 212)), f"{name}: no hint by K1")
            self.assertFalse(blank(img, (470, 298, 540, 322)), f"{name}: no hint by K2")
            for box in ((470, 0, 540, 152), (470, 214, 540, 296), (470, 324, 540, 860)):
                self.assertTrue(blank(img, box), f"{name}: something else by the keys {box}")


class Sky(unittest.TestCase):
    """Against published values (the source by each), so the series and elements in sky.py and the
    eclipse rules in phase.py are right, not just consistent."""

    def test_rising_and_setting(self):
        # US Naval Observatory, aa.usno.navy.mil "Complete Sun and Moon Data for One Day":
        # place, zone, date, sunrise, sunset, moonrise, moonset.
        for lat, lon, zone, day, *times in (
                (49.28, -123.12, -7, (2026, 10, 7), "07:22", "18:38", "03:49", "17:25"),      # Vancouver
                (-33.87, 151.21, 10, (2027, 6, 21), "07:00", "16:54", "18:45", "08:37"),      # Sydney
                (51.48, 0.0, 0, (2026, 10, 25), "06:41", "16:46", "16:01", "05:48")):         # Greenwich
            t = datetime(*day, 12, tzinfo=timezone(timedelta(hours=zone)))
            got = sky.rise_set(t, lat, lon, "sun") + sky.rise_set(t, lat, lon, "moon")
            for when, want in zip(got, times):
                want = t.replace(hour=int(want[:2]), minute=int(want[3:]))
                self.assertTrue(near(when, want, seconds=90), (lat, want, when))

    def test_no_rising_where_there_is_none(self):
        t = datetime(2026, 6, 21, 12, tzinfo=timezone(timedelta(hours=2)))       # Svalbard, midsummer
        self.assertEqual(sky.rise_set(t, 78.2, 15.6, "sun"), (None, None))
        self.assertTrue(sky.is_up(t, 78.2, 15.6, "sun"))

    def test_distance_perigee_and_apogee(self):
        # Espenak, astropixels.com "Moon at Perigee and Apogee" and "Full Moon at Perigee".
        self.assertAlmostEqual(sky.distance(utc(2026, 12, 24, 1, 28)), 356740, delta=50)
        for start, nearest, when, km in ((utc(2026, 10, 7), True, utc(2026, 10, 28, 18, 1), 364411),
                                         (utc(2026, 10, 7), False, utc(2026, 10, 16, 22, 56), 404639),
                                         (utc(2026, 12, 23), True, utc(2026, 12, 24, 8, 30), 356650),
                                         (utc(2026, 12, 23), False, utc(2027, 1, 7, 8, 10), 406610)):
            got, got_km = sky.apsis(start, nearest)
            self.assertTrue(near(got, when, hours=1), (when, got))
            self.assertAlmostEqual(got_km, km, delta=50)

    def test_supermoons_and_micromoons(self):
        # Espenak's lists for 2026 and 2027 (Full Moon at Perigee / at Apogee), by UTC date.
        fulls = phase.ahead(utc(2025, 12, 20), 0.5, 25)
        self.assertEqual([f"{f:%Y-%m-%d}" for f in fulls if phase.size(f) == "supermoon"],
                         ["2026-01-03", "2026-11-24", "2026-12-24", "2027-01-22", "2027-02-20"])
        self.assertEqual([f"{f:%Y-%m-%d}" for f in fulls if phase.size(f) == "micromoon"],
                         ["2026-05-01", "2026-05-31", "2026-06-29", "2027-06-19", "2027-07-18", "2027-08-17"])

    def test_eclipses(self):
        # NASA's catalogues (eclipse.gsfc.nasa.gov, LEdecade2021 and SEdecade2021): the day of greatest
        # eclipse, UTC, and the type. One of NASA's is missing here: the penumbral of 2027-07-18, whose
        # magnitude is 0.001 (the moon's limb grazes the penumbra), which Meeus's rule calls a miss.
        lunar = [("2024-03-25", "penumbral"), ("2024-09-18", "partial"), ("2025-03-14", "total"),
                 ("2025-09-07", "total"), ("2026-03-03", "total"), ("2026-08-28", "partial"),
                 ("2027-02-20", "penumbral"), ("2027-08-17", "penumbral"), ("2028-01-12", "partial"),
                 ("2028-07-06", "partial"), ("2028-12-31", "total"), ("2029-06-26", "total"), ("2029-12-20", "total")]
        solar = [("2024-04-08", "total"), ("2024-10-02", "annular"), ("2025-03-29", "partial"),
                 ("2025-09-21", "partial"), ("2026-02-17", "annular"), ("2026-08-12", "total"),
                 ("2027-02-06", "annular"), ("2027-08-02", "total"), ("2028-01-26", "annular"),
                 ("2028-07-22", "total"), ("2029-01-14", "partial"), ("2029-06-12", "partial"),
                 ("2029-07-11", "partial"), ("2029-12-05", "partial")]
        for is_lunar, want in ((True, lunar), (False, solar)):
            got, t = [], utc(2023, 12, 1)
            while len(got) < len(want):
                t, kind = phase.next_eclipse(t, is_lunar)
                got.append((f"{t:%Y-%m-%d}", kind))
                t += timedelta(days=1)
            self.assertEqual(got, want)
        # The next from the example's morning.
        self.assertEqual(phase.next_eclipse(utc(2026, 10, 7, 16), True)[1], "penumbral")
        self.assertEqual(phase.next_eclipse(utc(2026, 10, 7, 16), False)[1], "annular")

    def test_mercury_retrograde(self):
        # Farmers' Almanac (farmersalmanac.com/mercury-retrograde) and The Old Farmer's Almanac: the
        # periods of 2026 and 2027, and the sign each of 2026's is in. A station can fall a day either
        # side of a US date in UTC.
        periods = [((2026, 2, 26), (2026, 3, 20), "Pisces"), ((2026, 6, 29), (2026, 7, 23), "Cancer"),
                   ((2026, 10, 24), (2026, 11, 13), "Scorpio"), ((2027, 2, 9), (2027, 3, 3), None),
                   ((2027, 6, 10), (2027, 7, 4), None), ((2027, 10, 7), (2027, 10, 28), None)]
        t = utc(2026, 1, 1)
        for begins, ends, sign in periods:
            retro, turn = sky.retrograde("Mercury", t)
            self.assertFalse(retro)
            self.assertTrue(near(turn, utc(*begins, 12), hours=24), (begins, turn))
            retro, t = sky.retrograde("Mercury", turn + timedelta(days=2))
            self.assertTrue(retro)
            self.assertTrue(near(t, utc(*ends, 12), hours=24), (ends, t))
            if sign:
                self.assertEqual(sky.sign(sky.planet("Mercury", turn)), sign)
            t += timedelta(days=2)
        # Direct at 10:54 Eastern on 13 November 2026 (the same page).
        self.assertTrue(near(sky.retrograde("Mercury", utc(2026, 11, 1))[1], utc(2026, 11, 13, 15, 54), hours=1))

    def test_signs(self):
        # The sun crosses into Aries at the March equinox: 2026-03-20 14:46 UTC.
        self.assertEqual(sky.sign(sky.sun(sky.centuries(utc(2026, 3, 20, 14, 36)))), "Pisces")
        self.assertEqual(sky.sign(sky.sun(sky.centuries(utc(2026, 3, 20, 14, 56)))), "Aries")
        # Venus and Saturn retrograde with Mercury from 24 October to 13 November 2026, when Venus
        # turns too (Farmers' Almanac's retrograde calendar); Jupiter not yet.
        t = utc(2026, 11, 1)
        self.assertTrue(near(sky.retrograde("Venus", t)[1], utc(2026, 11, 13, 12), hours=24))
        self.assertTrue(sky.retrograde("Venus", t)[0])
        self.assertTrue(sky.retrograde("Saturn", t)[0])
        self.assertFalse(sky.retrograde("Jupiter", t)[0])
        # Checked against PyEphem only, not a published table: the moon's sign and when it leaves it,
        # and the other planets' signs, on the example's morning.
        t = utc(2026, 10, 7, 16)
        sign, until = sky.moon_sign(t)
        self.assertEqual(sign, "Virgo")
        self.assertTrue(near(until, utc(2026, 10, 9, 8, 10), minutes=5))
        self.assertEqual([sky.sign(sky.planet(p, t)) for p in sky.PLANETS], ["Scorpio", "Scorpio", "Leo", "Leo", "Aries"])

    def test_full_moon_names(self):
        fulls = phase.ahead(utc(2025, 12, 20), 0.5, 13)       # 2026's thirteen
        names = [phase.moon_name(f, b) for b, f in zip([None] + fulls, fulls)]
        self.assertEqual(names, ["Wolf", "Snow", "Worm", "Pink", "Flower", "Blue", "Strawberry", "Buck", "Sturgeon",
                                 "Harvest", "Hunter's", "Beaver", "Cold"])


class Place(unittest.TestCase):
    def test_the_lines_a_place_adds(self):
        from moon import draw
        t = datetime(2026, 10, 7, 9, tzinfo=timezone(timedelta(hours=-7)))
        self.assertEqual(draw.rises(t, (49.28, -123.12), "moon"), "Moonrise 03:49 · moonset 17:25")
        self.assertEqual(draw.rises(t, (49.28, -123.12), "sun"), "Sunrise 07:22 · sunset 18:38")
        t = datetime(2026, 12, 21, 12, tzinfo=timezone(timedelta(hours=1)))
        self.assertEqual(draw.rises(t, (78.2, 15.6), "sun"), "Sun down all day")


if __name__ == "__main__":
    unittest.main()
