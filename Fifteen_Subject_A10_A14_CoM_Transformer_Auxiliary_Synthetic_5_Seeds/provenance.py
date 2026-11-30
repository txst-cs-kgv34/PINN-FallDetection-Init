"""Audit source membership AND generator subject exposure."""
import json
from pathlib import Path
import detector_core as core

HERE = Path(__file__).resolve().parent

def audit(split, groups, config):
    folds = json.loads((HERE/'generator_folds.json').read_text())
    mapping = config.get('paired_subject_groups', {})
    def group(x): return mapping.get(x, x)
    issues = []; unknown = []; checked = 0
    for row in split['train']:
        if row['source_kind'] != 'synthetic_fall': continue
        checked += 1
        try:
            gf = next(f for f in folds[row['model_group']] if int(f['id']) == int(row['generator_fold']))
        except (KeyError, ValueError, StopIteration):
            unknown.append(row['sample_id']); continue
        val = gf['validation']; val = [val] if isinstance(val, str) else val
        train_overlap = sorted(set(map(group, gf['train'])) & (groups['validation'] | groups['test']))
        selection_overlap = sorted(set(map(group, val)) & (groups['validation'] | groups['test']))
        if train_overlap or selection_overlap:
            issues.append({'sample_id':row['sample_id'],'model_group':row['model_group'],'generator_fold':int(row['generator_fold']),'generator_training_overlap':train_overlap,'generator_selection_overlap':selection_overlap})
    return {'scope':'development optimization diagnostic; not a clean held-out generalization experiment',
            'checked_synthetic_samples':checked, 'samples_with_generator_overlap':len(issues),
            'unknown_provenance':unknown, 'strict_pass':not issues and not unknown,
            'issues':issues,
            'note':'Generator fold metadata bundled from the supplied planar V2 and A14 experiment configs. It is not a checkpoint-level attestation. Original quality-gate calibration provenance must also be checked for a confirmatory study.'}
