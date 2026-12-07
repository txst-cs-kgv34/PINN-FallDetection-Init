"""Run with PyTorch: verify context derivatives never read forecast frames."""
import unittest

import torch


class ContextBoundaryTest(unittest.TestCase):
    def test_past_only_derivative(self):
        from mixed_core import core
        build_context_windows = core.build_context_windows

        dt = .01
        t = torch.arange(60, dtype=torch.float64)[None, :] * dt
        base = {"time_s": t, "theta_rad": 2*t, "x_m": 3*t,
                "yaw_rad": 4*t}
        config = {"model": {"context_region_s": .4, "context_window_s": .1,
                            "context_windows": 4, "theta_scale_rad": 1.,
                            "x_scale_m": 1., "yaw_scale_rad": 1.}}
        original, _ = build_context_windows(base, config, "rotation")
        changed = {key: value.clone() for key, value in base.items()}
        for key in ("theta_rad", "x_m", "yaw_rad"):
            changed[key][:, 41:] += 1000
        future_changed, _ = build_context_windows(changed, config, "rotation")
        torch.testing.assert_close(original, future_changed)
        self.assertAlmostEqual(original[0, -1, -1, 2].item(), 2., places=5)
        self.assertAlmostEqual(original[0, -1, -1, 3].item(), 12., places=5)
        self.assertAlmostEqual(original[0, -1, -1, 5].item(), 4., places=5)


if __name__ == "__main__":
    unittest.main()
