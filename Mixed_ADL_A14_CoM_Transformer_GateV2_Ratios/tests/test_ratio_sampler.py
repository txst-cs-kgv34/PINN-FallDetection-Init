import sys
import unittest
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from ratio_sampler import ADL_ACTIVITIES, FALL_ACTIVITIES, ActivityFamilyBatchSampler


CONDITIONS = ((30, 0, 30, 0), (18, 12, 30, 0), (12, 18, 30, 0),
              (30, 0, 18, 12), (30, 0, 12, 18), (18, 12, 18, 12), (12, 18, 12, 18))


class SamplerTests(unittest.TestCase):
    def test_exact_quota_and_activity_balance(self):
        kinds, labels, activities, families = [], [], [], []
        for source in ("real", "synthetic"):
            for label, names in ((1, FALL_ACTIVITIES), (0, ADL_ACTIVITIES)):
                for activity in names:
                    for trial in range(3):
                        for window in range(2):
                            kinds.append(source + ("_fall" if label else "_adl"))
                            labels.append(label)
                            activities.append(activity)
                            families.append(f"{activity}_trial_{trial}")
        for quotas in CONDITIONS:
            sampler = ActivityFamilyBatchSampler(labels, kinds, activities, families, 60, 4, 11, *quotas)
            again = ActivityFamilyBatchSampler(labels, kinds, activities, families, 60, 4, 11, *quotas)
            self.assertEqual(list(sampler), list(again))
            for batch in ActivityFamilyBatchSampler(labels, kinds, activities, families, 60, 4, 11, *quotas):
                self.assertEqual(len(batch), 60)
                observed = Counter(kinds[i] for i in batch)
                expected = dict(zip(("real_fall", "synthetic_fall", "real_adl", "synthetic_adl"), quotas))
                for key, value in expected.items():
                    self.assertEqual(observed[key], value)
                    if value:
                        counts = Counter(activities[i] for i in batch if kinds[i] == key)
                        self.assertLessEqual(max(counts.values()) - min(counts.values()), 1)


if __name__ == "__main__":
    unittest.main()
