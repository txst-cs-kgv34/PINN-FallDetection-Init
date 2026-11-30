"""Independent sampling streams and class-balanced auxiliary BCE."""
from collections import defaultdict
from contextlib import contextmanager
import hashlib
import json
import numpy as np
import torch
import torch.nn.functional as F

ACTIVITIES = ('A10', 'A11', 'A12', 'A13', 'A14')

class PairedSampler:
    def __init__(self, real, synthetic, seed, synthetic_count=30):
        if synthetic_count <= 0 or synthetic_count % 5:
            raise ValueError('synthetic_batch_size must be a positive multiple of five')
        self.seed = seed
        self.synthetic_count = synthetic_count
        self.adl = []
        self.falls = defaultdict(list)
        self.families = {a: defaultdict(list) for a in ACTIVITIES}
        for i, spec in enumerate(real.specs):
            row = real.rows[spec.row_index]
            if row['source_kind'] == 'real_adl': self.adl.append(i)
            elif row['source_kind'] == 'real_fall': self.falls[row['activity_code']].append(i)
            else: raise ValueError('Real dataset contains a synthetic sample')
        for i, spec in enumerate(synthetic.specs):
            row = synthetic.rows[spec.row_index]
            family = row.get('synthetic_family_id', '')
            if row['source_kind'] != 'synthetic_fall' or not family:
                raise ValueError('Invalid synthetic family metadata')
            self.families[row['activity_code']][family].append(i)
        if not self.adl or any(not self.falls[a] or not self.families[a] for a in ACTIVITIES):
            raise ValueError('Each activity needs real falls and synthetic families')

    @staticmethod
    def choose(rng, pool, count):
        return rng.choice(pool, count, replace=len(pool) < count).tolist()

    def batches(self, epoch, steps):
        # Stateless epoch streams: synthetic draws cannot change real draws.
        real_rng = np.random.default_rng(np.random.SeedSequence([self.seed, epoch, 0]))
        syn_rng = np.random.default_rng(np.random.SeedSequence([self.seed, epoch, 1]))
        for _ in range(steps):
            real = self.choose(real_rng, self.adl, 30)
            for a in ACTIVITIES: real.extend(self.choose(real_rng, self.falls[a], 6))
            real_rng.shuffle(real)
            syn = []
            for a in ACTIVITIES:
                families = sorted(self.families[a])
                for family in self.choose(syn_rng, families, self.synthetic_count // 5):
                    pool = self.families[a][family]
                    syn.append(int(pool[int(syn_rng.integers(len(pool)))]))
            syn_rng.shuffle(syn)
            yield real, syn


def auxiliary_loss(real_logits, real_labels, synthetic_logits, alpha):
    if alpha < 0: raise ValueError('alpha cannot be negative')
    if real_logits.shape != real_labels.shape: raise ValueError('Label/logit shape mismatch')
    adl, fall = real_labels == 0, real_labels == 1
    if int(adl.sum()) != 30 or int(fall.sum()) != 30:
        raise ValueError('Expected exactly 30 real ADL and 30 real falls')
    la = F.binary_cross_entropy_with_logits(real_logits[adl], real_labels[adl])
    lf = F.binary_cross_entropy_with_logits(real_logits[fall], real_labels[fall])
    ls = real_logits.new_zeros(())
    if alpha > 0:
        if synthetic_logits is None or synthetic_logits.numel() == 0:
            raise ValueError('Positive alpha requires synthetic predictions')
        ls = F.binary_cross_entropy_with_logits(synthetic_logits, torch.ones_like(synthetic_logits))
    total = .5 * la + .5 * (lf + alpha * ls) / (1 + alpha)
    return total, {'adl_bce': la.detach(), 'real_fall_bce': lf.detach(), 'synthetic_fall_bce': ls.detach()}


@contextmanager
def auxiliary_batchnorm(model):
    """Use real-updated running statistics for synthetic passes; keep gradients."""
    layers = [m for m in model.modules() if isinstance(m, torch.nn.modules.batchnorm._BatchNorm)]
    states = [m.training for m in layers]
    try:
        for m in layers: m.eval()
        yield
    finally:
        for m, state in zip(layers, states): m.train(state)


def sequence_update(digest, dataset, indices):
    identity = [(dataset.rows[dataset.specs[i].row_index]['sample_id'], dataset.specs[i].start, dataset.specs[i].end) for i in indices]
    digest.update((json.dumps(identity, separators=(',', ':'))+'\n').encode())
