import argparse,json
from pathlib import Path
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import detector_core as core
HERE=Path(__file__).resolve().parent

def compare(root,config):
    paths=sorted(root.glob('alpha_*/fold_*/seed_*/metrics.json'))
    if not paths: raise ValueError('No completed runs')
    records=[json.loads(p.read_text()) for p in paths]; frame=pd.DataFrame(records)
    if frame.duplicated(['condition','fold','seed']).any():raise ValueError('Duplicate runs')
    counts=frame.groupby(['fold','seed']).condition.nunique()
    if not (counts==len(config['conditions'])).all(): raise ValueError('Incomplete paired conditions. Finish the same fold/seed combinations before comparison.')
    expected_keys=pd.MultiIndex.from_product([[f['name'] for f in config['folds']],sorted(frame.seed.unique())])
    if set(counts.index)!=set(expected_keys): raise ValueError('Missing folds for one or more seeds; comparison requires all folds')
    for (f,s),g in frame.groupby(['fold','seed']):
        for col in ['initialization_sha256','real_sequence_sha256','optimizer_updates','real_adl_draws','real_fall_draws','epochs_completed']:
            if g[col].nunique()!=1: raise AssertionError(f'Paired control differs: {f}/{s}/{col}')
        scalers=[]; configs=[]; val_ids=[]
        for c in g.condition:
            d=root/c/f/f'seed_{s:05d}'; scalers.append(json.loads((d/'scaler.json').read_text())); configs.append(json.loads((d/'run_configuration.json').read_text())); val_ids.append(sorted(pd.read_csv(d/'validation_trial_predictions.csv').sample_id))
        if any(v!=scalers[0] for v in scalers) or any(v!=val_ids[0] for v in val_ids): raise AssertionError('Paired scaler/evaluation identities differ')
        if any(v['data_sha256']!=configs[0]['data_sha256'] for v in configs): raise AssertionError('Data fingerprints differ')
    out=root/'comparison'; out.mkdir(exist_ok=True)
    metrics=['validation_trial_balanced_accuracy','validation_trial_sensitivity','validation_trial_specificity','validation_trial_f1','validation_trial_auroc','validation_false_positive_events_per_adl_minute']
    frame.to_csv(out/'all_run_metrics.csv',index=False)
    frame.groupby('condition')[metrics].agg(['mean','std']).to_csv(out/'condition_summary.csv')
    folds=frame.groupby(['condition','fold'])[metrics].mean(); folds.to_csv(out/'fold_seed_averaged_metrics.csv')
    deltas=[]
    for c in config['conditions']:
        if c=='alpha_000':continue
        d=folds.loc[c]-folds.loc['alpha_000']; d['condition']=c; deltas.append(d.reset_index())
    pd.concat(deltas).to_csv(out/'paired_fold_deltas.csv',index=False)
    secondary=pd.DataFrame([{**json.loads((p.parent/'best_validation_metrics.json').read_text()),**{k:r[k] for k in ['condition','fold','seed']}} for p,r in zip(paths,records)])
    secondary.to_csv(out/'best_checkpoint_secondary.csv',index=False)
    text='# Auxiliary synthetic experiment: development diagnostic\n\n'
    text+=f'Completed {len(frame)} runs; paired initialization, real-example order, fixed update counts, real exposure, scalers, and evaluation sample identities match.\n\n'
    text+='Primary: final fixed-budget checkpoint. Secondary best-validation checkpoint is selected at different exposure and must not replace the primary endpoint.\n\n'
    text+='Existing generator folds overlap detector-held-out subjects. These validation comparisons are optimization diagnostics, not an unbiased model-selection or generalization claim. No test predictions are generated.\n\n'
    text+='| Condition | Validation BA | Sensitivity | Specificity | FP events / ADL min |\n|:--|--:|--:|--:|--:|\n'
    means=frame.groupby('condition').mean(numeric_only=True)
    for c in config['conditions']:
        row=means.loc[c]; text+=f'| {c} | {row[metrics[0]]*100:.2f}% | {row[metrics[1]]*100:.2f}% | {row[metrics[2]]*100:.2f}% | {row[metrics[-1]]:.3f} |\n'
    (out/'COMPARISON.md').write_text(text)
    core.write_json(out/'comparison_summary.json',{'runs':len(frame),'seeds':sorted(int(s) for s in frame.seed.unique()),'paired_checks_passed':True,'scope':'development diagnostic','test_evaluated':False})
    fig,ax=plt.subplots(figsize=(7,4)); order=list(config['conditions'])
    wide=folds[metrics[0]].unstack(0)[order]*100
    for _,row in wide.iterrows(): ax.plot(order,row,marker='o',alpha=.7)
    ax.set(ylabel='Validation balanced accuracy (%)',title='Fixed-budget diagnostic: five seed-averaged folds'); ax.grid(alpha=.2); fig.tight_layout(); fig.savefig(out/'paired_fold_validation.png',dpi=160); plt.close(fig)
    print(text)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--config',type=Path,default=HERE/'config.json');p.add_argument('--output-root',type=Path);a=p.parse_args();c=core.load_config(a.config);compare(a.output_root.resolve() if a.output_root else Path(c['output_root']),c)
if __name__=='__main__':main()
