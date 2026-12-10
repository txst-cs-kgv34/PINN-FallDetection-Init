"""Small behavioral checks for metrics and training-only calibration."""
import hashlib
import io
import json
import unittest
import zipfile

import numpy as np

from gate import (MIXED_TRAINING_PROTOCOL, boundary_metrics, calibration,
                  comparison, complete_pass, validate_provenance)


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

    def test_complete_pass_requires_all_boundary_and_both_shape_and_five_kinematic(self):
        boundary = [f"boundary_{i}" for i in range(4)]
        kinematic = [f"kinematic_{i}" for i in range(6)]
        checks = {key: True for key in (*boundary, *kinematic, "normalized_rmse", "normalized_dtw")}
        checks[kinematic[0]] = False
        self.assertTrue(complete_pass(checks, boundary, kinematic))
        for key in (*boundary, "normalized_rmse", "normalized_dtw", kinematic[1]):
            altered = {**checks, key: False}
            self.assertFalse(complete_pass(altered, boundary, kinematic), key)

    def test_v1_mixed_selection_rejected_even_when_prepared_manifest_matches(self):
        real = {"trial": "S43A10T01", "label": "A10", "sha256": "source", "usable_samples": 90}
        manifest = json.dumps({"included": [real]}).encode()
        digest = hashlib.sha256(manifest).hexdigest()

        def archive(files):
            buffer = io.BytesIO()
            with zipfile.ZipFile(buffer, "w") as target:
                for name, value in files.items():
                    target.writestr(name, value if isinstance(value, bytes) else json.dumps(value))
            buffer.seek(0)
            return zipfile.ZipFile(buffer)

        a14 = archive({
            "results/rotation/full/selected_physics_seeds.json": {
                "context_protocol": "observed_only_gradient_v2", "split_protocol": "mixed_young_aligned_v1"},
            "outputs/real_data_full/rotation_manifest.json": {"included_trials": [{"activity": "A14"}]},
            "MIXED_SPLITS.json": {"folds": []}, "experiment.json": {"folds": []},
        })
        v1 = archive({"prepared/manifest.json": manifest,
                      "runs/selected_physics_seeds.json": {
                          "context_protocol": "observed_only_gradient_v2", "source_manifest_sha256": digest}})
        with self.assertRaisesRegex(ValueError, "V2 selection"):
            validate_provenance(v1, a14, [real])
        v2 = archive({"prepared/manifest.json": manifest,
                      "runs/selected_physics_seeds.json": {
                          "context_protocol": "observed_only_gradient_v2",
                          "training_protocol": MIXED_TRAINING_PROTOCOL,
                          "source_manifest_sha256": digest}})
        self.assertEqual(validate_provenance(v2, a14, [real])[-1][real["trial"]], real)


if __name__ == "__main__":
    unittest.main()
