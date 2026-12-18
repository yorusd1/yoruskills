import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from check_continuity import check


def combo():
    plan = [dict(action="flip", frames=[1, 6], flight=[2, 4, 5]),
            dict(action="knee", frames=[1, 2])]
    rows = [dict(action="flip", tick=i, frame=i, grounded=i not in (2, 3))
            for i in range(1, 7)]
    rows += [dict(action="knee", tick=i+6, frame=i) for i in (1, 2)]
    return dict(hz=60, phases=plan, samples=rows)


def run():
    stride = dict(frames=[0, 6], changes=[2, 5], tolerance=0, min_distance=5)
    rows = [dict(tick=i, action="run", frame=i, lead=x, root=[i, 0, 0])
            for i, x in enumerate([2, 1, -1, -2, -1, 1, 2])]
    return dict(hz=60, phases=[dict(action="run", frames=[0, 6], stride=stride)], samples=rows)


def errors(data):
    return {item[0] for item in check(data)["errors"]}


class ContinuityTests(unittest.TestCase):
    def test_full_combo_and_run(self):
        self.assertFalse(errors(combo()))
        self.assertEqual(check(combo())["phases"][0]["landed"], 4)
        self.assertFalse(errors(run()))
        self.assertEqual(check(run())["phases"][0]["changes"], [2, 5])

    def test_early_cut_even_if_reticked(self):
        data = combo()
        del data["samples"][3:6]
        for i, row in enumerate(data["samples"]):
            row["tick"] = i
        self.assertEqual(errors(data), {"incomplete_phase", "flight_or_recovery"})

    def test_missed_or_early_support(self):
        for i in (2, 5):
            data = combo()
            data["samples"][i-1]["grounded"] = i == 2
            self.assertIn("flight_or_recovery", errors(data))

    def test_observation_gap_and_source_jump(self):
        data = combo()
        del data["samples"][1]
        self.assertTrue({"source_jump", "sample_gap_or_reorder"} <= errors(data))
        data["samples"] = data["samples"][:-2]
        self.assertIn("phase_order", errors(data))

    def test_slide_or_stall(self):
        data = run()
        for row in data["samples"]:
            row["lead"] = 1
        self.assertEqual(errors(data), {"frozen_travel", "stride_timing"})
        data = run()
        for row in data["samples"]:
            row["root"] = [0, 0, 0]
        self.assertEqual(errors(data), {"short_travel"})

    def test_same_count_wrong_cadence(self):
        data = run()
        data["samples"][2]["lead"] = .5
        self.assertEqual(errors(data), {"stride_timing"})

    def test_angle_wrap_and_handoff_cut(self):
        data = combo()
        data["watch"] = dict(wrist=dict(kind="degrees", max_speed=130),
                             tip=dict(kind="point", max_speed=12))
        for i, row in enumerate(data["samples"]):
            row.update(wrist=(-179 if i % 2 else 179), tip=[0, int(i >= 6), 0])
        result = check(data)
        self.assertFalse(result["errors"])
        self.assertEqual(result["review"], [["speed", "tip", 7, 60, 12]])
        self.assertEqual(result["peak_speeds"]["wrist"], 120)

    def test_low_speed_shake_across_join(self):
        data = combo()
        data["watch"] = dict(tip=dict(kind="point", max_speed=10, reversal_step=.02))
        for i, row in enumerate(data["samples"]):
            row["tip"] = [0, .04 if i == 5 else 0, 0]
        result = check(data)
        self.assertEqual(result["review"], [["reversal", "tip", 6, .04, .04]])
        data["samples"][5]["tip"][1] = .001
        self.assertFalse(check(data)["review"])

    def test_reversal_only_records_peak_without_implied_speed_limit(self):
        data = combo()
        data["watch"] = dict(base=dict(kind="point", reversal_step=.1))
        for i, row in enumerate(data["samples"]):
            row["base"] = [i, 0, 0]
        result = check(data)
        self.assertEqual(result["peak_speeds"]["base"], 60)
        self.assertFalse(result["review"])
        del data["watch"]["base"]["reversal_step"]
        with self.assertRaises(ValueError):
            check(data)

    def test_smooth_angle_wrap(self):
        data = combo()
        data["watch"] = dict(arm=dict(kind="degrees", max_speed=125, reversal_step=.5))
        for i, row in enumerate(data["samples"]):
            row["arm"] = (175+2*i+180) % 360 - 180
        self.assertFalse(check(data)["review"])
        data["watch"]["arm"]["reversal_step"] = -1
        with self.assertRaises(ValueError):
            check(data)

    def test_refuse_nonfinite(self):
        data = run()
        data["samples"][2]["lead"] = float("nan")
        with self.assertRaises(ValueError):
            check(data)


if __name__ == "__main__":
    unittest.main()
