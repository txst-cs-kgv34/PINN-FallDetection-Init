"""Deterministic nested subject scarcity and unique synthetic additions."""
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import numpy as np
import detector_core as core

HERE = Path(__file__).resolve().parent

def digest(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''): h.update(chunk)
    return h.hexdigest()

def load():
    return core.load_config(HERE/'config.json')

def windows(row, cfg, training=True):
    if int(row['label']) == 1: return 1
    n = len(core.window_starts(int(row['sample_count']), cfg['window_length'], cfg['adl_stride']))
    cap = cfg['max_train_adl_windows_per_trial']
    return min(n, cap) if training and cap else n

def subject_order(real, seed):
    subjects = sorted({r['subject'] for r in real})
    if len(subjects) != 10: raise ValueError(f'Expected ten fall subjects, got {subjects}')
    rng = np.random.default_rng(seed)
    for _ in range(10000):
        order = list(rng.permutation(subjects))
        if {r['activity_code'] for r in real if r['subject'] in order[:2]} == set(core.FALL_ACTIVITIES):
            return order
    raise ValueError('No two-subject subset covers all five fall activities')

def synthetic_order(candidates, real, seed):
    """Proportional activity schedule; visit every family before its next variant."""
    rng = np.random.default_rng(seed)
    weights = Counter(r['activity_code'] for r in real)
    pools = {}
    for activity in sorted(weights):
        families = defaultdict(list)
        for r in candidates:
            if r['activity_code'] == activity: families[r['source_real_trial']].append(r)
        names = sorted(families)
        rng.shuffle(names)
        for name in names:
            families[name].sort(key=lambda r:r['sample_id']); rng.shuffle(families[name])
        pools[activity] = [families[name][k] for k in range(max(map(len, families.values()), default=0))
                           for name in names if k < len(families[name])]
    used = Counter(); result = []
    while any(pools[a] for a in pools):
        available = [a for a in pools if pools[a]]
        a = max(available, key=lambda a: ((len(result)+1)*weights[a]/sum(weights.values())-used[a], a))
        result.append(pools[a].pop(0)); used[a] += 1
    return result

def build_plans(rows, cfg):
    plans=[]
    for fi in range(len(cfg['folds'])):
        split, _ = core.split_rows(rows, cfg, fi, True)
        real = [r for r in split['train'] if r['source_kind']=='real_fall']
        adl = [r for r in split['train'] if r['source_kind']=='real_adl']
        syn = [r for r in split['train'] if r['source_kind']=='synthetic_fall']
        if any(r['source_subject'] not in cfg['folds'][fi]['train'] for r in syn):
            raise ValueError('Synthetic source outside fold training subjects')
        order = subject_order(real, cfg['subset_seed']+fi)
        candidates = synthetic_order(syn, real, cfg['synthetic_selection_seed']+fi)
        for n in cfg['subject_tiers']:
            selected = [r for r in real if r['subject'] in order[:n]]
            selected_adl = [r for r in adl if r['subject'] in order[:n]]
            if {r['activity_code'] for r in selected_adl} != set(cfg['young_adl_activities']):
                raise ValueError(f'Fold {fi+1}, tier {n}: missing a young ADL activity')
            for pct in cfg['synthetic_percentages']:
                count = (pct*len(real)+50)//100
                if count > len(candidates): raise ValueError('Insufficient unique gated candidates')
                synthetic = candidates[:count]
                train = selected_adl+selected+synthetic
                key=f'fold_{fi+1:02d}/subjects_{n:02d}/syn_{pct:03d}'
                plans.append(dict(key=key, fold=fi+1, subjects=n, synthetic_percent=pct,
                    active_subjects=order[:n], subject_order=order, full_real_falls=len(real),
                    real_falls=len(selected), synthetic_falls=count, real_adl_trials=len(selected_adl),
                    real_adl_windows=sum(windows(r,cfg) for r in selected_adl),
                    train_windows=sum(windows(r,cfg) for r in train),
                    train_ids=[r['sample_id'] for r in train],
                    validation_ids=[r['sample_id'] for r in split['validation']],
                    test_ids=[r['sample_id'] for r in split['test']],
                    fall_activity_counts=dict(Counter(r['activity_code'] for r in selected)),
                    adl_activity_counts=dict(Counter(r['activity_code'] for r in selected_adl)),
                    adl_subjects_with_trials=len({r['subject'] for r in selected_adl}),
                    synthetic_activity_counts=dict(Counter(r['activity_code'] for r in synthetic)),
                    synthetic_source_families=len({r['source_real_trial'] for r in synthetic})))
    return plans

def rows_for(plan, rows):
    lookup={r['sample_id']:r for r in rows}
    if len(lookup)!=len(rows): raise ValueError('Duplicate sample IDs')
    return {role:[lookup[i] for i in plan[role+'_ids']] for role in ('train','validation','test')}

def save_scenarios(plans, path):
    import csv
    keys=['key','active_subjects','full_real_falls','real_falls','synthetic_falls','real_adl_trials',
          'real_adl_windows','train_windows','fall_activity_counts','adl_activity_counts',
          'adl_subjects_with_trials','synthetic_activity_counts','synthetic_source_families']
    with Path(path).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader()
        for p in plans:w.writerow({k:json.dumps(p[k]) if isinstance(p[k],(dict,list)) else p[k] for k in keys})
