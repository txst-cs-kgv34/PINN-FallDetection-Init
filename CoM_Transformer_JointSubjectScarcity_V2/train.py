"""Train or evaluate frozen-generator scarcity scenarios on real held-out subjects."""
import argparse
import hashlib
import json
from pathlib import Path
import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader
import detector_core as core
import scarcity as sc
from model import CoMTemporalTransformer


def model(cfg):
    return CoMTemporalTransformer(window_length=cfg['window_length'],d_model=cfg['d_model'],
        nhead=cfg['nhead'],num_layers=cfg['num_transformer_layers'],
        dim_feedforward=cfg['dim_feedforward'],dropout=cfg['dropout'])

def dataset(rows,cfg,scaler,training):
    return core.TrajectoryWindowDataset(rows,Path(cfg['data_root']),scaler,cfg['window_length'],
        cfg['adl_stride'],training,cfg['max_train_adl_windows_per_trial'] if training else None)

def balanced_batches(training,cfg,seed,epoch):
    if cfg['batch_size'] % 2:raise ValueError('Class-balanced batch size must be even')
    fall=torch.tensor([i for i,y in enumerate(training.labels) if y==1])
    adl=torch.tensor([i for i,y in enumerate(training.labels) if y==0])
    if not len(fall) or not len(adl):raise ValueError('Both classes required')
    g=torch.Generator().manual_seed(seed*10000+epoch)
    half=cfg['batch_size']//2
    for _ in range(cfg['steps_per_epoch']):
        indices=torch.cat((fall[torch.randint(len(fall),(half,),generator=g)],
                           adl[torch.randint(len(adl),(half,),generator=g)]))
        yield indices[torch.randperm(len(indices),generator=g)].tolist()

@torch.no_grad()
def predict(net,ds,device):
    net.eval();loss=0.;size=0;scores=[];labels=[];meta=[]
    for x,mask,y,m in DataLoader(ds,batch_size=128,collate_fn=core.collate_windows):
        logits=net(x.to(device),mask.to(device)).cpu()
        loss+=torch.nn.functional.binary_cross_entropy_with_logits(logits,y,reduction='sum').item()
        size+=len(y);scores.extend(torch.sigmoid(logits).numpy());labels.extend(y.numpy().astype(int));meta.extend(m)
    return loss/size,core.prediction_frame(scores,labels,meta)

def atomic_json(path,value):
    temp=path.with_suffix('.tmp');core.write_json(temp,value);temp.replace(path)

def fingerprint(cfg,plan,seed,audit):
    code={p.name:sc.digest(p) for p in sc.HERE.glob('*.py') if p.name in ('train.py','model.py','scarcity.py','detector_core.py')}
    return hashlib.sha256(json.dumps(dict(config=cfg,plan=plan,seed=seed,audit=audit,code=code),sort_keys=True).encode()).hexdigest()

def train_one(cfg,plan,seed,rows,device,audit):
    out=Path(cfg['output_root'])/plan['key']/f'seed_{seed:05d}';out.mkdir(parents=True,exist_ok=True)
    signature=fingerprint(cfg,plan,seed,audit)
    complete=out/'training_complete.json'
    if complete.exists():
        if json.loads(complete.read_text())['signature']!=signature:raise ValueError(f'Changed run inputs: {out}')
        if not (out/'best_model.pt').exists():raise ValueError('Completed run checkpoint missing')
        print('Skip',out,flush=True);return
    core.set_seed(seed)
    split=sc.rows_for(plan,rows)
    scaler=core.fit_real_training_scaler(split['train'],Path(cfg['data_root']))
    core.write_json(out/'scaler.json',scaler);core.write_json(out/'scenario.json',plan)
    training=dataset(split['train'],cfg,scaler,True);validation=dataset(split['validation'],cfg,scaler,False)
    net=model(cfg).to(device)
    initial=hashlib.sha256(b''.join(t.detach().cpu().numpy().tobytes() for t in net.state_dict().values())).hexdigest()
    optimizer=torch.optim.AdamW(net.parameters(),lr=cfg['learning_rate'],weight_decay=cfg['weight_decay'])
    scheduler=torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer,mode='min',factor=.5,patience=5)
    best=float('inf');stale=0;history=[]
    for epoch in range(cfg['max_epochs']):
        loader=DataLoader(training,batch_sampler=list(balanced_batches(training,cfg,seed,epoch)),collate_fn=core.collate_windows)
        net.train();losses=[];drawn={}
        for x,mask,y,metadata in loader:
            if int(y.sum())*2!=len(y):raise AssertionError('Training batch lost class balance')
            optimizer.zero_grad(set_to_none=True)
            loss=torch.nn.functional.binary_cross_entropy_with_logits(net(x.to(device),mask.to(device)),y.to(device))
            loss.backward();torch.nn.utils.clip_grad_norm_(net.parameters(),cfg['gradient_clip_norm']);optimizer.step()
            losses.append(loss.item())
            for r in metadata:drawn[r['source_kind']]=drawn.get(r['source_kind'],0)+1
        val,_=predict(net,validation,device);scheduler.step(val)
        history.append(dict(epoch=epoch+1,train_loss=float(np.mean(losses)),validation_loss=val,**drawn))
        pd.DataFrame(history).to_csv(out/'history.csv',index=False)
        if val<best-1e-6:
            best=val;stale=0;best_epoch=epoch+1
            torch.save({'model_state_dict':net.state_dict(),'signature':signature},out/'best_model.tmp')
            (out/'best_model.tmp').replace(out/'best_model.pt')
        else:stale+=1
        if stale>=cfg['early_stopping_patience']:break
    atomic_json(complete,dict(signature=signature,best_epoch=best_epoch,epochs_completed=epoch+1,
        best_validation_loss=best,initialization_sha256=initial,train_windows=len(training),seed=seed))
    print('Trained',plan['key'],seed,flush=True)

def evaluate_one(cfg,plan,seed,rows,device,audit):
    out=Path(cfg['output_root'])/plan['key']/f'seed_{seed:05d}'
    info=json.loads((out/'training_complete.json').read_text())
    signature=fingerprint(cfg,plan,seed,audit)
    if info['signature']!=signature:raise ValueError('Evaluation configuration differs from training')
    scaler=json.loads((out/'scaler.json').read_text());split=sc.rows_for(plan,rows)
    net=model(cfg).to(device);checkpoint=torch.load(out/'best_model.pt',map_location=device,weights_only=True)
    if checkpoint['signature']!=signature:raise ValueError('Checkpoint mismatch')
    net.load_state_dict(checkpoint['model_state_dict'])
    frames={}
    for role in ('validation','test'):
        _,w=predict(net,dataset(split[role],cfg,scaler,False),device)
        frames[role]=(w,core.aggregate_trials(w))
        w.to_csv(out/f'{role}_window_predictions.csv',index=False)
        frames[role][1].to_csv(out/f'{role}_trial_predictions.csv',index=False)
    val=frames['validation'][1];tuned=core.select_threshold(val.label,val.probability)
    results=[]
    for name,threshold in [('fixed_0.5',.5),('validation_balanced_accuracy',tuned)]:
        w,t=frames['test'];m={k:plan[k] for k in ('key','fold','subjects','synthetic_percent','real_falls','synthetic_falls','real_adl_trials','real_adl_windows')}
        m.update(seed=seed,threshold_mode=name,threshold=threshold,signature=signature)
        for unit,df in [('trial',t),('window',w)]:
            m.update({unit+'_'+k:v for k,v in core.binary_metrics(df.label,df.probability,threshold).items()})
            m[unit+'_false_positive_rate']=1-m[unit+'_specificity']
            m[unit+'_false_negative_rate']=m[unit+'_fn']/(m[unit+'_fn']+m[unit+'_tp'])
        rate,events,minutes=core.false_positive_events_per_adl_minute(w,threshold)
        m.update(false_alarm_events=events,adl_hours=minutes/60,false_alarms_per_hour=rate*60)
        results.append(m)
        detail=[]
        for groupkey in ['subject','activity']:
            for group,part in t.groupby(groupkey):
                pred=part.probability>=threshold
                detail.append(dict(group_type=groupkey,group=group,n=len(part),falls=int(part.label.sum()),
                    tp=int(((part.label==1)&pred).sum()),fn=int(((part.label==1)&~pred).sum()),
                    fp=int(((part.label==0)&pred).sum()),tn=int(((part.label==0)&~pred).sum())))
        pd.DataFrame(detail).to_csv(out/f'{name}_subject_activity_counts.csv',index=False)
    atomic_json(out/'metrics.json',results);print('Evaluated',plan['key'],seed,flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('stage',choices=['train','evaluate']);p.add_argument('--folds',nargs='+',type=int)
    p.add_argument('--seeds',nargs='+',type=int);p.add_argument('--subjects',nargs='+',type=int);p.add_argument('--percentages',nargs='+',type=int)
    p.add_argument('--device',default='auto',choices=['auto','cuda','cpu','mps']);a=p.parse_args()
    cfg=sc.load();audit=json.loads((sc.HERE/'prepared/input_audit.json').read_text())
    if sc.digest(sc.HERE/'config.json')!=audit['config_sha256']:raise ValueError('Run prepare after changing config')
    if sc.digest(Path(cfg['data_root'])/'dataset_manifest.csv')!=audit['manifest_sha256']:raise ValueError('Manifest changed')
    rows=core.read_manifest(Path(cfg['data_root']));plans=json.loads((sc.HERE/'prepared/plans.json').read_text())
    if plans!=sc.build_plans(rows,cfg):raise ValueError('Scenario plans changed')
    for values,allowed in [(a.folds,list(range(1,6))),(a.seeds,cfg['seeds']),(a.subjects,cfg['subject_tiers']),(a.percentages,cfg['synthetic_percentages'])]:
        if values and not set(values)<=set(allowed):raise ValueError('Unknown run selection')
    chosen=[q for q in plans if (not a.folds or q['fold'] in a.folds) and (not a.subjects or q['subjects'] in a.subjects)
        and (not a.percentages or q['synthetic_percent'] in a.percentages)]
    ids=set(i for q in chosen for role in ('train','validation','test') for i in q[role+'_ids'])
    for r in rows:
        if r['sample_id'] in ids and sc.digest(Path(cfg['data_root'])/r['data_file'])!=audit['array_sha256'][r['sample_id']]:
            raise ValueError('Prepared array changed: '+r['sample_id'])
    device=core.choose_device(a.device);torch.set_num_threads(2)
    torch.use_deterministic_algorithms(True)
    torch.backends.cudnn.benchmark=False
    for q in chosen:
        for seed in a.seeds or cfg['seeds']:
            (train_one if a.stage=='train' else evaluate_one)(cfg,q,seed,rows,device,audit)
if __name__=='__main__':main()
