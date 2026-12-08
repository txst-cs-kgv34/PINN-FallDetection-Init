"""Small behavioral checks for metrics and training-only calibration."""
import unittest

import numpy as np

from gate import boundary_metrics, calibration, comparison


class GateMetricsTest(unittest.TestCase):
    def setUp(self):
        t = np.arange(121) / 100
        self.signal = {"time_s": t, "theta_rad": 2 * t, "x_m": 3 * t}

    def test_linear_motion_has_no_velocity_gap_and_identical_shape(self):
        checks = boundary_metrics(self.signal, ("theta_rad", "x_m"))
        self.assertEqual(len(checks), 4)
        self.assertAlmostEqual(checks["theta_rad_position_step"], .02)
        self.assertAlmostEqual(checks["x_m_position_step"], .03)
        self.assertAlmostEqual(checks["theta_rad_velocity_gap"], 0, places=10)
        self.assertAlmostEqual(checks["x_m_velocity_gap"], 0, places=10)
        shape = comparison(self.signal, self.signal, np.array([1, 1]), ("theta_rad", "x_m"))
        self.assertEqual(len(shape), 8)  # two shape plus six kinematic metrics
        self.assertTrue(all(value == 0 for value in shape.values()))

    def test_change_after_context_changes_both_shape_metrics(self):
        other = {k: v.copy() for k, v in self.signal.items()}
        other["x_m"][41:] += np.linspace(0, 1, 80)
        shape = comparison(self.signal, other, np.array([1, 1]), ("theta_rad", "x_m"))
        self.assertGreater(shape["normalized_rmse"], 0)
        self.assertGreater(shape["normalized_dtw"], 0)

    def test_calibration_pairs_exclude_same_subject(self):
        modified = {k: v.copy() for k, v in self.signal.items()}
        modified["x_m"] *= 2
        _, limits, pairs = calibration([("S01", self.signal), ("S01", self.signal),
                                        ("S02", modified)], ("theta_rad", "x_m"), 1, "A08_WALK")
        self.assertEqual(pairs, 2)
        self.assertEqual(len(limits), 12)  # four boundary, two shape, six kinematic


if __name__ == "__main__":
    unittest.main()
