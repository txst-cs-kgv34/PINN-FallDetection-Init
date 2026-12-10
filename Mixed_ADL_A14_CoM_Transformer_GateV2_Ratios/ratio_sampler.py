"""Exact per-batch real/synthetic quotas, balanced by activity and source trial."""
from collections import defaultdict

import numpy as np


FALL_ACTIVITIES = ("A10", "A11", "A12", "A13", "A14")
ADL_ACTIVITIES = ("A08_TUG", "A08_WALK", "A09_SITSTAND")


def balanced_activity_counts(total, activities, offset=0):
    base, rem = divmod(total, len(activities))
    counts = {activity: base for activity in activities}
    for index in range(rem):
        counts[activities[(index + offset) % len(activities)]] += 1
    return counts


class ActivityFamilyBatchSampler:
    """30 fall and 30 ADL windows, with exact source quotas each batch."""

    def __init__(self, labels, source_kinds, activities, family_ids, batch_size, steps, seed,
                 real_falls, synthetic_falls, real_adls, synthetic_adls):
        if batch_size != 60 or real_falls + synthetic_falls != 30 or real_adls + synthetic_adls != 30:
            raise ValueError("Expected 60 windows with 30 in each class")
        if min(real_falls, synthetic_falls, real_adls, synthetic_adls) < 0:
            raise ValueError("Negative source quota")
        if len(set(map(len, (labels, source_kinds, activities, family_ids)))) != 1:
            raise ValueError("Sampler metadata lengths differ")
        self.counts = {"real_fall": real_falls, "synthetic_fall": synthetic_falls,
                       "real_adl": real_adls, "synthetic_adl": synthetic_adls}
        self.pools = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
        for index, (label, kind, activity, family) in enumerate(zip(labels, source_kinds, activities, family_ids)):
            activities_expected = FALL_ACTIVITIES if int(label) else ADL_ACTIVITIES
            if activity not in activities_expected or kind != ("synthetic_" if kind.startswith("synthetic_") else "real_") + ("fall" if label else "adl"):
                raise ValueError(f"Unexpected source/activity: {kind}/{activity}")
            if not family:
                raise ValueError("Missing real or synthetic source-trial family")
            self.pools[kind][activity][family].append(index)
        for kind, count in self.counts.items():
            if count and any(not self.pools[kind][a] for a in (FALL_ACTIVITIES if kind.endswith("fall") else ADL_ACTIVITIES)):
                raise ValueError(f"Missing activity pool for {kind}")
        self.steps, self.seed, self.epoch = int(steps), int(seed), 0

    def __iter__(self):
        rng = np.random.default_rng(self.seed + self.epoch * 100003)
        epoch = self.epoch
        self.epoch += 1
        for step in range(self.steps):
            indices = []
            for kind, quota in self.counts.items():
                activities = FALL_ACTIVITIES if kind.endswith("fall") else ADL_ACTIVITIES
                for activity, count in balanced_activity_counts(quota, activities, epoch + step).items():
                    families = self.pools[kind][activity]
                    if count:
                        names = sorted(families)
                        for position in rng.integers(0, len(names), size=count):
                            variants = families[names[int(position)]]
                            indices.append(variants[int(rng.integers(0, len(variants)))])
            if len(indices) != 60:
                raise AssertionError("Incomplete batch")
            rng.shuffle(indices)
            yield indices

    def __len__(self):
        return self.steps

    def batch_composition(self):
        return {**self.counts, "total": 60}
