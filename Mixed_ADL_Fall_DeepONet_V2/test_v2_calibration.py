"""Check the calibrated objective on an unequal-length two-activity batch."""

import hashlib
import importlib.util
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from loss_calibration import calibrated_losses, ramped_weight
from loss_calibration import TRAINING_PROTOCOL
from mixed_core import CONTEXT_PROTOCOL, core

spec = importlib.util.spec_from_file_location("mixed_v2_select", Path(__file__).with_name("select.py"))
selection = importlib.util.module_from_spec(spec)
spec.loader.exec_module(selection)


class CalibrationTest(unittest.TestCase):
    def test_weight_ramp(self):
        self.assertAlmostEqual(ramped_weight(.01, 1, 100), .0001)
        self.assertAlmostEqual(ramped_weight(.01, 100, 100), .01)
        self.assertAlmostEqual(ramped_weight(.01, 200, 100), .01)

    def test_scaled_residual_averages_heads_not_frames(self):
        try:
            import torch
        except ImportError:
            self.skipTest("PyTorch is required for tensor loss test")
        gravity = 9.81
        length = .57
        r1 = torch.tensor([[gravity / length, 0, 0], [0, 0, 0]])
        r2 = torch.tensor([[gravity, 0, 0], [0, 0, 0]])
        mask = torch.tensor([[True, False, False], [True, True, True]])
        batch = {"valid_mask": mask, "time_s": torch.zeros((2, 3)),
                 "activity_vector": torch.tensor([[1., 0.], [0., 1.]]),
                 "physics_mask": mask, "mass_kg": torch.ones(2),
                 "height_m": torch.ones(2)}
        cfg = {"physics": {"gravity_m_s2": gravity, "stick_length_m": length},
               "training": {"data_weight": 1.}}

        class Model:
            gain_scale = torch.ones(4)

        with (patch.object(core, "infer", return_value=(torch.zeros((2, 3, 2)), torch.zeros((2, 4)), None)),
              patch.object(core, "trajectory_target", return_value=torch.zeros((2, 3, 2))),
              patch.object(core, "masked_normalized_mse", return_value=torch.tensor(2.)),
              patch.object(core, "physics_residual_components", return_value=(r1, r2, None, mask))):
            loss = calibrated_losses(Model(), batch, cfg, .1, ["A10", "A08_WALK"])
        # Each channel: mean over activity heads of [SmoothL1(1), SmoothL1(0)] = .25.
        self.assertAlmostEqual(loss["angular"].item(), .25)
        self.assertAlmostEqual(loss["horizontal"].item(), .25)
        self.assertAlmostEqual(loss["total"].item(), 2.05, places=5)

    def test_zero_weight_can_win_over_selected_physics(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            prepared = root / "prepared"
            prepared.mkdir()
            (prepared / "manifest.json").write_text("{}")
            (root / "config.json").write_text("{}")
            digest = hashlib.sha256(b"{}").hexdigest()
            weights = [0., .0001, .001, .01]
            run = root / "runs/fold_01/seed_01"
            for index, weight in enumerate(weights):
                arm = run / f"lambda_{weight:g}"
                arm.mkdir(parents=True)
                (arm / "best_model_state.pt").write_bytes(b"checkpoint")
                (arm / "selection.json").write_text(json.dumps({
                    "fold": 1, "seed_index": 1, "training_complete": True,
                    "source_manifest_sha256": digest, "config_sha256": digest,
                    "context_protocol": CONTEXT_PROTOCOL, "training_protocol": TRAINING_PROTOCOL,
                    "initial_state_sha256": "same-initial-state",
                    "best_validation_forecast_mse": 1. + index / 10,
                    "best_validation_fall_forecast_mse": 2. + index / 10,
                    "best_validation_adl_forecast_mse": .5 + index / 10,
                }))
            with (patch.object(selection, "HERE", root),
                  patch.object(selection, "config", return_value=({"training": {"physics_weights": weights}}, {})),
                  patch.object(sys, "argv", ["select.py", "--fold", "1", "--seed-index", "1"])):
                selection.main()
            chosen = json.loads((run / "selected_physics.json").read_text())
            self.assertEqual(chosen["overall_best"]["weight"], 0.)
            self.assertEqual(chosen["selected"]["weight"], .0001)


if __name__ == "__main__":
    unittest.main()
