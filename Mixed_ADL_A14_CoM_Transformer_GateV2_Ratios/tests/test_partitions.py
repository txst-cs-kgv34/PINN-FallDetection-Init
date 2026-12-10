import sys
import unittest
import importlib.util
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
if importlib.util.find_spec("torch") is not None:
    import detector_core as core


class PartitionTests(unittest.TestCase):
    @unittest.skipIf(importlib.util.find_spec("torch") is None, "Requires Sun PyTorch environment")
    def test_synthetic_only_in_matching_train_fold(self):
        config = {"folds": [{"train": ["S01"], "validation": ["S02"], "test": ["S03"]}]}
        rows = [{"subject": s, "source_subject": s, "split_group": s, "source_kind": k,
                 "label": label, "generator_fold": f, "detector_eligible": eligibility}
                for s in ("S01", "S02", "S03")
                for k, label, f, eligibility in (("real_fall", 1, "", ""), ("real_adl", 0, "", ""),
                                                 ("synthetic_fall", 1, "1", "true"),
                                                 ("synthetic_adl", 0, "2", "true"))]
        split, _ = core.split_rows(rows, config, 0, True)
        self.assertEqual([r["source_kind"] for r in split["train"]], ["real_fall", "real_adl", "synthetic_fall"])
        for part in ("validation", "test"):
            self.assertEqual([r["source_kind"] for r in split[part]], ["real_fall", "real_adl"])


if __name__ == "__main__":
    unittest.main()
