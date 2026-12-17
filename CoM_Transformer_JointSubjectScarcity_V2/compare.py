"""Descriptive paired comparisons; seeds are averaged within folds."""
import argparse
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
import scarcity as sc
from train import fingerprint

METRICS=['trial_accuracy','trial_balanced_accuracy','trial_f1','trial_precision','trial_sensitivity','trial_auprc',
         'trial_tp','trial_tn','trial_fp','trial_fn','trial_false_positive_rate','trial_false_negative_rate',
         'window_false_positive_rate','false_alarms_per_hour']

def main():
    p=argparse.ArgumentParser();p.add_argument('--allow-partial',action='store_true');a=p.parse_args()
    cfg=sc.load();root=Path(cfg['output_root']);plans=json.loads((sc.HERE/'prepared/plans.json').read_text());records=[];missing=[]
    audit=json.loads((sc.HERE/'prepared/input_audit.json').read_text())
    if sc.digest(sc.HERE/'config.json')!=audit['config_sha256']:raise ValueError('Configuration changed since preparation')
    for plan in plans:
        for seed in cfg['seeds']:
            path=root/plan['key']/f'seed_{seed:05d}'/'metrics.json'
            if not path.exists():missing.append(str(path));continue
            result=json.loads(path.read_text())
            if len(result)!=2 or {m['threshold_mode'] for m in result}!={'fixed_0.5','validation_balanced_accuracy'}:
                raise ValueError('Incomplete threshold metrics: '+str(path))
            if any(m['signature']!=fingerprint(cfg,plan,seed,audit) for m in result):
                raise ValueError('Results from a different protocol: '+str(path))
            records.extend(result)
    if missing and not a.allow_partial:raise ValueError(f'{len(missing)} runs missing. Complete evaluate or use --allow-partial for diagnostics.')
    if not records:raise ValueError('No evaluated runs')
    out=root/'comparison';out.mkdir(exist_ok=True);df=pd.DataFrame(records)
    df.to_csv(out/'all_runs.csv',index=False)
    keys=['fold','subjects','synthetic_percent','threshold_mode']
    folds=df.groupby(keys)[METRICS].mean().reset_index();folds.to_csv(out/'fold_means.csv',index=False)
    summary=folds.groupby(['subjects','synthetic_percent','threshold_mode'])[METRICS].agg(['mean','std','count'])
    summary.to_csv(out/'summary.csv')
    baseline=df[df.synthetic_percent==0][['fold','subjects','seed','threshold_mode']+METRICS]
    paired=df.merge(baseline,on=['fold','subjects','seed','threshold_mode'],suffixes=('','_baseline'),validate='many_to_one')
    for m in METRICS:paired[m+'_delta_vs_same_tier']=paired[m]-paired[m+'_baseline']
    paired.to_csv(out/'paired_differences.csv',index=False)
    deltas=[m+'_delta_vs_same_tier' for m in METRICS]
    paired.groupby(keys)[deltas].mean().reset_index().to_csv(out/'paired_fold_differences.csv',index=False)
    full=df[(df.subjects==10)&(df.synthetic_percent==0)][['fold','seed','threshold_mode']+METRICS]
    recovery=df.merge(full,on=['fold','seed','threshold_mode'],suffixes=('','_full_real'),validate='many_to_one')
    for m in METRICS:recovery[m+'_delta_vs_full_real']=recovery[m]-recovery[m+'_full_real']
    recovery.to_csv(out/'full_real_reference.csv',index=False)
    for mode in df.threshold_mode.unique():
        subset=folds[folds.threshold_mode==mode]
        fig,axes=plt.subplots(1,3,figsize=(14,4))
        for axis,m,label in zip(axes,['trial_accuracy','trial_f1','trial_fp'],['Accuracy','Fall F1','False-positive ADL trials']):
            for n in sorted(subset.subjects.unique(),reverse=True):
                g=subset[subset.subjects==n].groupby('synthetic_percent')[m].mean()
                axis.plot(g.index,g.values,marker='o',label=f'{n} subjects')
            axis.set(xlabel='Synthetic dose (% of full real fall count)',ylabel=label);axis.grid(alpha=.25)
        axes[0].legend();fig.tight_layout();fig.savefig(out/f'{mode}_dose_curves.png',dpi=180);plt.close(fig)
    (out/'STATUS.json').write_text(json.dumps(dict(expected_runs=len(plans)*len(cfg['seeds']),completed_runs=len(records)//2,
        partial=bool(missing),missing=missing,uncertainty='SD across five seed-averaged folds; not a confidence interval',
        warning='One nested subject subset per fold. Test-informed dose selection is exploratory.'),indent=2))
    print(f'Comparison saved: {len(records)//2} evaluated runs; partial={bool(missing)}')
if __name__=='__main__':main()
