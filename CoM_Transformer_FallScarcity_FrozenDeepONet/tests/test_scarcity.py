import json
import tempfile
import unittest
from pathlib import Path
import numpy as np
import torch
import scarcity as sc
import train


def fixture():
    rows=[];subjects=[f'S{i:02d}' for i in range(15)]
    for subject in subjects:
        for a in [*sc.core.FALL_ACTIVITIES,'A08_WALK']:
            fall=a in sc.core.FALL_ACTIVITIES
            key=subject+a
            row=dict(sample_id=key,subject=subject,source_subject=subject,split_group=subject,
                source_kind='real_fall' if fall else 'real_adl',label=str(int(fall)),activity=a,activity_code=a,
                source_real_trial=key,trial=key,data_file=key+'.npz',sample_count='70',duration_s=str(70/30),generator_fold='')
            rows.append(row)
            if fall and subject in subjects[:10]:
                for seed in [1,2]:
                    rows.append(dict(row,sample_id=key+f'syn{seed}',data_file=key+f'syn{seed}.npz',source_kind='synthetic_fall',
                                     generator_fold='1',detector_eligible='true'))
    cfg=sc.load();cfg['folds']=[dict(name='fold_01',train=subjects[:10],validation=subjects[10:12],test=subjects[12:])]
    return rows,cfg

class ScarcityTests(unittest.TestCase):
    def test_nested_and_excluded(self):
        rows,cfg=fixture();plans=sc.build_plans(rows,cfg)
        self.assertEqual(len(plans),35)
        prev=set()
        for n in [2,4,6,8,10]:
            p=next(p for p in plans if p['subjects']==n and p['synthetic_percent']==0)
            self.assertTrue(prev<=set(p['active_subjects']));prev=set(p['active_subjects'])
            split=sc.rows_for(p,rows)
            self.assertEqual(len([r for r in split['train'] if r['source_kind']=='real_fall']),5*n)
            self.assertEqual(len([r for r in split['train'] if r['source_kind']=='real_adl']),10)
            for role in ['validation','test']:self.assertTrue(all(r['source_kind'].startswith('real_') for r in split[role]))
        for p in plans:
            self.assertEqual(p['validation_ids'],plans[0]['validation_ids']);self.assertEqual(p['test_ids'],plans[0]['test_ids'])

    def test_dose_unique_nested_shared(self):
        rows,cfg=fixture();plans=sc.build_plans(rows,cfg);previous=set()
        for pct in cfg['synthetic_percentages']:
            p=next(p for p in plans if p['subjects']==2 and p['synthetic_percent']==pct)
            syn={r['sample_id'] for r in sc.rows_for(p,rows)['train'] if r['source_kind']=='synthetic_fall'}
            self.assertEqual(len(syn),(50*pct+50)//100);self.assertTrue(previous<=syn);previous=syn
            q=next(q for q in plans if q['subjects']==10 and q['synthetic_percent']==pct)
            self.assertEqual(syn,{r['sample_id'] for r in sc.rows_for(q,rows)['train'] if r['source_kind']=='synthetic_fall'})

    def test_invalid_partition(self):
        rows,cfg=fixture();cfg['folds'][0]['test'].append('S00')
        with self.assertRaises(ValueError):sc.build_plans(rows,cfg)

    def test_source_outside_train(self):
        rows,cfg=fixture()
        next(r for r in rows if r['source_kind']=='synthetic_fall')['source_subject']='S14'
        with self.assertRaises(ValueError):sc.build_plans(rows,cfg)

    def test_insufficient_pool(self):
        rows,cfg=fixture();rows=[r for r in rows if not r['source_kind'].startswith('synthetic')]
        with self.assertRaises(ValueError):sc.build_plans(rows,cfg)

    def test_comparison_complete_and_missing(self):
        from unittest.mock import patch
        import compare
        rows,cfg=fixture();cfg['seeds']=[11]
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);cfg['output_root']=str(root/'outputs')
            (root/'prepared').mkdir();(root/'config.json').write_text(json.dumps(cfg))
            audit={'config_sha256':sc.digest(root/'config.json')}
            (root/'prepared/input_audit.json').write_text(json.dumps(audit))
            plans=sc.build_plans(rows,cfg);(root/'prepared/plans.json').write_text(json.dumps(plans))
            with patch.object(sc,'HERE',root),patch.object(sc,'load',return_value=cfg),patch('sys.argv',['compare.py']):
                for plan in plans:
                    folder=Path(cfg['output_root'])/plan['key']/'seed_00011';folder.mkdir(parents=True)
                    records=[]
                    for mode in ['fixed_0.5','validation_balanced_accuracy']:
                        record={k:plan[k] for k in ['fold','subjects','synthetic_percent']}
                        record.update(seed=11,threshold_mode=mode,signature=train.fingerprint(cfg,plan,11,audit))
                        record.update({m:0.8 for m in compare.METRICS});records.append(record)
                    (folder/'metrics.json').write_text(json.dumps(records))
                compare.main()
                self.assertTrue((Path(cfg['output_root'])/'comparison/paired_fold_differences.csv').exists())
                (folder/'metrics.json').unlink()
                with self.assertRaises(ValueError):compare.main()

    def test_cpu_train_evaluate_resume(self):
        rows,cfg=fixture();torch.set_num_threads(1)
        with tempfile.TemporaryDirectory() as tmp:
            cfg.update(data_root=tmp,output_root=str(Path(tmp)/'out'),max_epochs=1,steps_per_epoch=1)
            rng=np.random.default_rng(123)
            for r in rows:
                values=rng.normal(size=(70,2)).astype('float32')
                np.savez(Path(tmp)/r['data_file'],theta_rad=values[:,0],x_m=values[:,1],valid_mask=np.ones(70,dtype=bool))
            plan=sc.build_plans(rows,cfg)[-1]
            train.train_one(cfg,plan,11,rows,torch.device('cpu'),{'fixture':True})
            train.train_one(cfg,plan,11,rows,torch.device('cpu'),{'fixture':True})
            train.evaluate_one(cfg,plan,11,rows,torch.device('cpu'),{'fixture':True})
            results=json.loads((Path(cfg['output_root'])/plan['key']/'seed_00011/metrics.json').read_text())
            self.assertEqual(len(results),2);self.assertTrue(all(np.isfinite(m['false_alarms_per_hour']) for m in results))
            cfg['learning_rate']*=2
            with self.assertRaises(ValueError):train.train_one(cfg,plan,11,rows,torch.device('cpu'),{'fixture':True})
if __name__=='__main__':unittest.main()
