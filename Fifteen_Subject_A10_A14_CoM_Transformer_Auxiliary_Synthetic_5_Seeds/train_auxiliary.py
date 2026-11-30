from __future__ import annotations
import argparse
import hashlib
import json
import shutil
import time
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader
import detector_core as core
from training_utils import build_model, model_hash, make_dataset, evaluate, plot_history, parse_int_list
from auxiliary import PairedSampler, auxiliary_loss, auxiliary_batchnorm, sequence_update
from provenance import audit

HERE = Path(__file__).resolve().parent


def data_fingerprint(rows, root):
    digest=hashlib.sha256()
    digest.update((root/'dataset_manifest.csv').read_bytes())
    for row in sorted(rows, key=lambda r:r['sample_id']):
        digest.update(row['sample_id'].encode()); digest.update((root/row['data_file']).read_bytes())
    return digest.hexdigest()


def signature(config, condition, fold, seed, data_hash):
    c={k:v for k,v in config.items() if k not in ['config_path','output_root','data_root']}
    digest=hashlib.sha256(json.dumps([c,condition,fold,seed,data_hash],sort_keys=True).encode())
    for p in sorted(HERE.glob('*.py')): digest.update(p.name.encode()); digest.update(p.read_bytes())
    digest.update((HERE/'generator_folds.json').read_bytes())
    return digest.hexdigest()


def loader(dataset):
    # Private generator avoids consuming model/dropout RNG during iteration.
    return DataLoader(dataset,batch_size=128,shuffle=False,num_workers=0,collate_fn=core.collate_windows,generator=torch.Generator().manual_seed(9181))


def score(model, dataset, device, directory, prefix, threshold=None):
    loss, windows=evaluate(model,loader(dataset),device)
    trials=core.aggregate_trials(windows)
    if threshold is None: threshold=core.select_threshold(trials.label,trials.probability)
    for frame in [windows,trials]: frame['prediction']=(frame.probability>=threshold).astype(int)
    windows.to_csv(directory/f'{prefix}_window_predictions.csv',index=False); trials.to_csv(directory/f'{prefix}_trial_predictions.csv',index=False)
    result={f'{prefix}_loss':loss,'validation_threshold':threshold}
    for kind,frame in [('window',windows),('trial',trials)]:
        result.update({f'{prefix}_{kind}_{k}':v for k,v in core.binary_metrics(frame.label,frame.probability,threshold).items()})
    for k,v in core.activity_sensitivity(trials,threshold).items(): result[k.replace('test_',prefix+'_',1)]=v
    rate,events,minutes=core.false_positive_events_per_adl_minute(windows,threshold)
    result.update({f'{prefix}_false_positive_events_per_adl_minute':rate,f'{prefix}_false_positive_events':events,f'{prefix}_adl_minutes':minutes})
    return result


def state_dict(model): return {k:v.detach().cpu().clone() for k,v in model.state_dict().items()}


def run_one(condition,fold_index,seed,config,rows,device,data_hash,overwrite=False,strict=False):
    fold=config['folds'][fold_index]['name']; alpha=float(config['conditions'][condition]['alpha'])
    target=Path(config['output_root'])/condition/fold/f'seed_{seed:05d}'
    split,groups=core.split_rows(rows,config,fold_index,True)
    provenance=audit(split,groups,config)
    if strict and not provenance['strict_pass']: raise ValueError(f'{fold}: generator provenance overlaps held-out subjects; retrain aligned generators before strict evaluation')
    sig=signature(config,condition,fold,seed,data_hash)
    if (target/'metrics.json').is_file() and not overwrite:
        old=json.loads((target/'metrics.json').read_text())
        if old['run_signature'] != sig: raise ValueError(f'Configuration/code/data changed at {target}; use a new output root or --overwrite')
        print(f'Skip completed {condition}/{fold}/{seed}',flush=True); return old
    if target.exists():
        if overwrite: shutil.rmtree(target)
        else: raise ValueError(f'Partial run exists: {target}. Use --overwrite to restart it explicitly.')
    target.mkdir(parents=True)
    core.write_json(target/'provenance_audit.json',provenance)
    real_rows=sorted([r for r in split['train'] if r['source_kind']!='synthetic_fall'],key=lambda r:r['sample_id'])
    syn_rows=sorted([r for r in split['train'] if r['source_kind']=='synthetic_fall'],key=lambda r:r['sample_id'])
    scaler=core.fit_real_training_scaler(real_rows,Path(config['data_root'])); core.write_json(target/'scaler.json',scaler)
    real=make_dataset(real_rows,config,scaler,True); syn=make_dataset(syn_rows,config,scaler,True)
    validation=make_dataset(split['validation'],config,scaler,False)
    sampler=PairedSampler(real,syn,seed,int(config['synthetic_batch_size']))
    core.set_seed(seed); model=build_model(config).to(device); init_hash=model_hash(model)
    optimizer=torch.optim.AdamW(model.parameters(),lr=float(config['learning_rate']),weight_decay=float(config['weight_decay']))
    real_digest=hashlib.sha256(); syn_digest=hashlib.sha256(); best=float('inf'); best_epoch=0; history=[]; start=time.time()
    epochs=int(config['max_epochs']); steps=int(config['steps_per_epoch'])
    core.write_json(target/'run_configuration.json',{'config':config,'condition':condition,'fold':fold,'seed':seed,'alpha':alpha,'run_signature':sig,'data_sha256':data_hash,'initialization_sha256':init_hash,'split_groups':{k:sorted(v) for k,v in groups.items()},'real_batch':{'adl':30,'fall':30},'auxiliary_synthetic_batch':int(config['synthetic_batch_size']) if alpha else 0,'scope':provenance['scope']})
    for epoch in range(1,epochs+1):
        totals=[]; parts=[]; model.train()
        for step,(ri,si) in enumerate(sampler.batches(epoch,steps)):
            # Reset dropout streams per update: extra synthetic forward passes
            # cannot advance the next real-forward RNG stream (CPU/MPS/CUDA).
            update=(epoch-1)*steps+step
            core.set_seed((seed*1000003+update*2) % (2**31-1))
            x,mask,y,_=core.collate_windows([real[i] for i in ri])
            optimizer.zero_grad(set_to_none=True)
            logits=model(x.to(device),mask.to(device)); syn_logits=None
            if alpha:
                sx,sm,sy,_=core.collate_windows([syn[i] for i in si])
                if not torch.all(sy==1): raise ValueError('Synthetic sample has non-fall label')
                core.set_seed((seed*1000003+update*2+1) % (2**31-1))
                with auxiliary_batchnorm(model): syn_logits=model(sx.to(device),sm.to(device))
                sequence_update(syn_digest,syn,si)
            loss,components=auxiliary_loss(logits,y.to(device),syn_logits,alpha)
            if not torch.isfinite(loss): raise FloatingPointError(f'Non-finite loss at {condition}/{fold}/{seed}/{epoch}/{step}')
            loss.backward(); torch.nn.utils.clip_grad_norm_(model.parameters(),float(config['gradient_clip_norm'])); optimizer.step()
            totals.append(float(loss.detach().cpu())); parts.append({k:float(v.cpu()) for k,v in components.items()})
            sequence_update(real_digest,real,ri)
        val_loss,_=evaluate(model,loader(validation),device)
        if not np.isfinite(val_loss): raise FloatingPointError('Non-finite validation loss')
        history.append({'epoch':epoch,'train_loss':float(np.mean(totals)),'validation_loss':val_loss,'learning_rate':float(optimizer.param_groups[0]['lr']),**pd.DataFrame(parts).mean().to_dict(),'optimizer_updates':epoch*steps,'real_adl_draws':epoch*steps*30,'real_fall_draws':epoch*steps*30,'synthetic_draws':epoch*steps*int(config['synthetic_batch_size']) if alpha else 0,'real_sequence_sha256':real_digest.hexdigest()})
        if val_loss < best-1e-6:
            best=val_loss; best_epoch=epoch
            torch.save({'model_state_dict':state_dict(model),'epoch':epoch,'run_signature':sig},target/'best_model.pt')
        pd.DataFrame(history).to_csv(target/'history.csv',index=False)
        if epoch==1 or epoch%10==0 or epoch==epochs: print(f'{condition} {fold} seed={seed} epoch={epoch}/{epochs} val_BCE={val_loss:.5f}',flush=True)
    # Primary endpoint: identical number of updates in every condition.
    torch.save({'model_state_dict':state_dict(model),'epoch':epochs,'run_signature':sig},target/'final_model.pt')
    metrics={'condition':condition,'fold':fold,'fold_index':fold_index+1,'seed':seed,'alpha':alpha,'run_signature':sig,'initialization_sha256':init_hash,'epochs_completed':epochs,'best_epoch':best_epoch,'optimizer_updates':epochs*steps,'real_adl_draws':epochs*steps*30,'real_fall_draws':epochs*steps*30,'synthetic_draws':epochs*steps*int(config['synthetic_batch_size']) if alpha else 0,'real_sequence_sha256':real_digest.hexdigest(),'synthetic_sequence_sha256':syn_digest.hexdigest(),'elapsed_seconds':time.time()-start,'checkpoint_endpoint':'final_fixed_budget','scope':provenance['scope'],'generator_provenance_strict_pass':provenance['strict_pass']}
    metrics.update(score(model,validation,device,target,'validation'))
    model.load_state_dict(torch.load(target/'best_model.pt',map_location='cpu',weights_only=True)['model_state_dict'])
    secondary={'checkpoint_endpoint':'best_validation_loss_secondary','best_epoch':best_epoch,'real_fall_draws':best_epoch*steps*30,**score(model,validation,device,target,'best_validation')}
    core.write_json(target/'best_validation_metrics.json',secondary)
    plot_history(pd.DataFrame(history),target/'training_history.png')
    core.write_json(target/'metrics.json',metrics)
    return metrics


def main():
    parser=argparse.ArgumentParser(description='Fixed-budget diagnostic with real-data exposure preserved. Validation only; no automatic test evaluation.')
    parser.add_argument('--config',type=Path,default=HERE/'config.json'); parser.add_argument('--device',choices=['auto','cpu','mps','cuda'],default='auto')
    parser.add_argument('--conditions',nargs='+'); parser.add_argument('--folds',nargs='+'); parser.add_argument('--seeds',nargs='+')
    parser.add_argument('--full',action='store_true',help='Use all five seeds instead of pilot seeds')
    parser.add_argument('--data-root',type=Path); parser.add_argument('--output-root',type=Path); parser.add_argument('--overwrite',action='store_true')
    parser.add_argument('--strict-provenance',action='store_true',help='Reject existing data if any generator used held-out subjects')
    args=parser.parse_args(); config=core.load_config(args.config)
    if args.data_root: config['data_root']=str(args.data_root.resolve())
    if args.output_root: config['output_root']=str(args.output_root.resolve())
    conditions=args.conditions or list(config['conditions']); folds=parse_int_list(args.folds) or list(range(1,len(config['folds'])+1)); seeds=parse_int_list(args.seeds) or config['seeds' if args.full else 'pilot_seeds']
    if set(conditions)-set(config['conditions']) or any(f<1 or f>len(config['folds']) for f in folds): raise ValueError('Invalid condition or fold')
    from validate_setup import validate
    rows=validate(config,strict=args.strict_provenance)
    data_hash=data_fingerprint(rows,Path(config['data_root'])); device=core.choose_device(args.device)
    print(f'Development diagnostic; validation only. Device={device}. Runs={len(conditions)*len(folds)*len(seeds)}. Fixed epochs={config["max_epochs"]}',flush=True)
    for condition in conditions:
        for fold in folds:
            for seed in seeds: run_one(condition,fold-1,seed,config,rows,device,data_hash,args.overwrite,args.strict_provenance)

if __name__=='__main__': main()
