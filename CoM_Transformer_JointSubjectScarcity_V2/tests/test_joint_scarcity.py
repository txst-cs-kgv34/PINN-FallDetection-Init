import unittest

import scarcity as sc
import train


def fixture():
    subjects = [f"S{i:02d}" for i in range(15)]
    cfg = sc.load()
    cfg["folds"] = [dict(name="fold_01", train=subjects[:10],
                         validation=subjects[10:12], test=subjects[12:])]
    rows = []
    for subject in subjects:
        for activity in [*sc.core.FALL_ACTIVITIES, *cfg["young_adl_activities"]]:
            fall = activity in sc.core.FALL_ACTIVITIES
            trial = subject + activity
            row = dict(sample_id=trial, subject=subject, source_subject=subject,
                       split_group=subject, source_kind="real_fall" if fall else "real_adl",
                       label=str(int(fall)), activity=activity, activity_code=activity,
                       sample_count="70", duration_s="2.3", data_file=trial + ".npz",
                       source_real_trial=trial, generator_fold="")
            rows.append(row)
            if fall and subject in subjects[:10]:
                for seed in (1, 2):
                    rows.append(dict(row, sample_id=trial + f"syn{seed}",
                                     source_kind="synthetic_fall", generator_fold="1",
                                     detector_eligible="true"))
    return rows, cfg


class JointScarcityTests(unittest.TestCase):
    def test_tiers_and_additive_synthetic(self):
        rows, cfg = fixture()
        plans = sc.build_plans(rows, cfg)
        self.assertEqual(len(plans), 55)
        for n in cfg["subject_tiers"]:
            baseline = next(p for p in plans if p["subjects"] == n and p["synthetic_percent"] == 0)
            full = next(p for p in plans if p["subjects"] == n and p["synthetic_percent"] == 100)
            self.assertEqual(baseline["real_falls"], 5 * n)
            self.assertEqual(baseline["real_adl_trials"], 8 * n)
            self.assertEqual(full["synthetic_falls"], 50)
            self.assertEqual(full["real_falls"], baseline["real_falls"])
            self.assertEqual(full["real_adl_trials"], baseline["real_adl_trials"])
            self.assertEqual(baseline["validation_ids"], full["validation_ids"])
            self.assertEqual(baseline["test_ids"], full["test_ids"])
            self.assertTrue(all(r["subject"] in baseline["active_subjects"]
                                for r in sc.rows_for(baseline, rows)["train"]
                                if r["source_kind"].startswith("real_")))

    def test_balanced_training_batches(self):
        class Dataset:
            labels = [1] * 8 + [0] * 24
        cfg = sc.load()
        batches = list(train.balanced_batches(Dataset(), cfg, 11, 0))
        self.assertEqual(len(batches), cfg["steps_per_epoch"])
        for batch in batches:
            self.assertEqual(len(batch), cfg["batch_size"])
            self.assertEqual(sum(Dataset.labels[index] for index in batch), cfg["batch_size"] // 2)


if __name__ == "__main__":
    unittest.main()
