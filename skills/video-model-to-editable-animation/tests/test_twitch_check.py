"""python -m unittest tests/test_twitch_check.py      (numpy only; no Blender)

One part moves along curves everybody can judge: clean blows have to pass, everything that twitches has to be caught, and by its right name."""
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import twitch_check as tc

FRAMES = 40


def about(axis, deg):
    a = np.array(axis, float) / np.linalg.norm(axis)
    K, d = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]), np.radians(deg)
    return np.eye(3) + np.sin(d) * K + (1 - np.cos(d)) * K @ K


def look(angle=lambda t: 0, way=lambda t: (0, 0, 0), axis=(0, 0, 1), **more):
    """angle(t) in degrees and way(t) in body heights, at any moment t."""
    when = [f + part for f in range(FRAMES) for part in (0, .25, .75)]
    M = np.array([about(axis, angle(t)) for t in when]).reshape(FRAMES, 3, 1, 3, 3)
    P = np.array([way(t) for t in when], float).reshape(FRAMES, 3, 1, 3)
    return tc.findings(["part"], M, P, **more)


def names(found):
    return {q["kind"] for q in found}


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def keyed(values):
    """Straight lines between the frames given, 0 everywhere else."""
    v = np.zeros(FRAMES + 1)
    for f, x in values.items():
        v[f] = x
    return lambda t: np.interp(t, np.arange(FRAMES + 1), v)


swing = lambda t: 150 * ease((t - 12) / 8)                                       # up to 28 degrees a frame
stops = lambda t: 1.1 * min(max(t - 10, 0), 8) ** 2.2                            # faster and faster, then the blow hits


class Fine(unittest.TestCase):
    def test_a_fast_swing(self):
        self.assertEqual(look(swing), [])
        self.assertEqual(look(swing, lambda t: (0, .5 * ease((t - 12) / 8), 0), axis=(1, 2, 3)), [])

    def test_a_blow_that_stops_dead(self):
        self.assertEqual(look(stops), [])
        self.assertEqual(look(way=lambda t: (stops(t) / 250, 0, 0)), [])

    def test_a_part_that_circles(self):
        self.assertEqual(look(way=lambda t: (.35 * np.cos(t / 2), .35 * np.sin(t / 2), 0)), [])

    def test_more_than_half_a_turn(self):
        self.assertEqual(look(lambda t: 14 * t), [])


class Caught(unittest.TestCase):
    def test_a_snap(self):
        """Two poses a frame apart."""
        self.assertIn("snap", names(look(lambda t: 30 * np.clip(t - 20, 0, 1))))
        self.assertIn("snap", names(look(way=lambda t: (0, 0, .06 * np.clip(t - 20, 0, 1)))))

    def test_a_snap_over_two_frames(self):
        self.assertIn("snap", names(look(lambda t: 25 * np.clip(t - 20, 0, 2))))

    def test_a_roll_about_its_own_line(self):
        """The part stays where it is and points the same way: it still snaps."""
        found = look(lambda t: 40 * np.clip(t - 20, 0, 1), axis=(0, 1, 0))
        self.assertEqual((found[0]["part"], found[0]["unit"]), ("part", "degrees"))

    def test_there_and_back(self):
        self.assertIn("flick", names(look(keyed({20: 22}))))
        self.assertIn("flick", names(look(way=lambda t: (keyed({20: .08})(t), 0, 0))))

    def test_aside_in_the_middle_of_a_swing(self):
        """The part flies on and is beside its way for one frame."""
        found = look(way=lambda t: (.6 * ease((t - 12) / 8), keyed({16: .08})(t), 0))
        self.assertIn(16, [q["frames"][0] for q in found if q["kind"] == "flick"])

    def test_a_wobble_no_frame_shows(self):
        """On every frame the part stands still."""
        for wobble in (lambda t: 8 * np.sin(2 * np.pi * t) * (15 < t < 16), lambda t: 14 * np.sin(np.pi * t) ** 2 * (15 < t < 16)):
            self.assertEqual(names(look(wobble)), {"between"})

    def test_a_frame_passed_too_steeply(self):
        """The double image: even steps, but the curve runs through frame 20 at twice their speed."""
        bump = lambda t: 6 * (t - 20) * np.exp(-((t - 20) / .25) ** 2)
        found = look(way=lambda t: ((.05 * t + .05 * bump(t)) if abs(t - 20) < 1 else .05 * t, 0, 0))
        self.assertEqual({(q["kind"], q["frames"][0] in (19, 20)) for q in found}, {("between", True)})


class Say(unittest.TestCase):
    def test_what_somebody_wants_like_that_is_left_out(self):
        snap = lambda t: 30 * np.clip(t - 20, 0, 1)
        self.assertEqual(look(snap, first=100, allow=[("part", 115, 125)]), [])
        self.assertEqual(look(snap, first=100, allow=[("*", 115, 125)]), [])
        self.assertNotEqual(look(snap, first=100, allow=[("part", 100, 110)]), [])

    def test_finer(self):
        little = keyed({20: 5})
        self.assertEqual(look(little), [])
        self.assertIn("flick", names(look(little, fine=4)))

    def test_one_line_for_one_place(self):
        found = look(lambda t: 30 * np.clip(t - 20, 0, 1), lambda t: (.1 * np.clip(t - 20, 0, 1), 0, 0))
        self.assertEqual(len([q for q in found if q["kind"] == "snap"]), 1)
        self.assertIn("20-21", tc.tell("body", FRAMES, found))
        self.assertIn("nothing", tc.tell("body", FRAMES, []))


if __name__ == "__main__":
    unittest.main()
