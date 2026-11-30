import argparse
from pathlib import Path
import numpy as np
import detector_core as core
from training_utils import make_dataset
from auxiliary import PairedSampler
from provenance import audit
HERE=Path(__file__).resolve().parent

def validate(config,strict=False):
    if config['batch_size']!=60 or config['num_workers']!=0: raise ValueError('Use batch_size=60 and num_workers=0 for this paired protocol')
    if config['max_epochs']<=0 or config['steps_per_epoch']<=0: raise ValueError('Training budget must be positive')
    for c in config['conditions'].values():
        if not np.isfinite(c['alpha']) or c['alpha']<0: raise ValueError('Invalid alpha')
    root=Path(config['data_root']); rows=core.read_manifest(root)
    if len({r['sample_id'] for r in rows})!=len(rows): raise ValueError('Duplicate sample IDs')
    groups=config['paired_subject_groups']
    for row in rows:
        if core.logical_group(row,config)!=groups.get(row['source_subject'],row['source_subject']): raise ValueError('Source subject and split group differ')
        if row['source_kind'] not in {'real_adl','real_fall','synthetic_fall'}: raise ValueError('Unexpected source kind')
        if int(row['label']) != int(row['source_kind']!='real_adl'): raise ValueError('Source/label mismatch')
        path=(root/row['data_file']).resolve()
        if not path.is_relative_to(root.resolve()): raise ValueError('Data path escapes data root')
        values,mask=core.load_trajectory(str(path))
        if len(values)!=int(row['sample_count']) or not mask.any(): raise ValueError(f'Invalid samples: {row["sample_id"]}')
    reports=[]
    for i in range(len(config['folds'])):
        split,partition=core.split_rows(rows,config,i,True)
        provenance=audit(split,partition,config); reports.append({'fold':config['folds'][i]['name'],**{k:v for k,v in provenance.items() if k!='issues'}})
        if strict and not provenance['strict_pass']: raise ValueError('Generator exposure overlap: current data supports a diagnostic only; strict evaluation requires aligned generators')
        scaler=core.fit_real_training_scaler(split['train'],root)
        for part in ['train','validation','test']:
            dataset=make_dataset(split[part],config,scaler,part=='train')
            for spec in dataset.specs:
                row=dataset.rows[spec.row_index]; _,mask=core.load_trajectory(str((root/row['data_file']).resolve()))
                if not mask[spec.start:spec.end].any(): raise ValueError(f'Window has no observed frames: {row["sample_id"]}')
        real=make_dataset(sorted([r for r in split['train'] if r['source_kind']!='synthetic_fall'],key=lambda r:r['sample_id']),config,scaler,True)
        syn=make_dataset(sorted([r for r in split['train'] if r['source_kind']=='synthetic_fall'],key=lambda r:r['sample_id']),config,scaler,True)
        sampler=PairedSampler(real,syn,11,config['synthetic_batch_size']); next(sampler.batches(1,1))
    core.write_json(Path(config['output_root'])/'preflight.json',{'rows':len(rows),'folds':reports,'strict_generator_provenance':all(r['strict_pass'] for r in reports)})
    print(f'Validated {len(rows)} trajectories. Generator overlap in {sum(not r["strict_pass"] for r in reports)}/{len(reports)} folds; DEVELOPMENT DIAGNOSTIC ONLY.',flush=True)
    return rows

def main():
    p=argparse.ArgumentParser(); p.add_argument('--config',type=Path,default=HERE/'config.json'); p.add_argument('--data-root',type=Path); p.add_argument('--strict-provenance',action='store_true'); a=p.parse_args(); c=core.load_config(a.config)
    if a.data_root:c['data_root']=str(a.data_root.resolve())
    validate(c,a.strict_provenance)
if __name__=='__main__':main()
