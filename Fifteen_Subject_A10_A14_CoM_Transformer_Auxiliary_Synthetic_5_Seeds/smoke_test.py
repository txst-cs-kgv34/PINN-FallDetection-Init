import argparse
from pathlib import Path
import torch
import detector_core as core
from train_auxiliary import run_one,data_fingerprint
HERE=Path(__file__).resolve().parent

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=HERE/'config.json');p.add_argument('--data-root',type=Path);p.add_argument('--device',default='auto',choices=['auto','cpu','mps','cuda']);a=p.parse_args()
    c=core.load_config(a.config)
    if a.data_root:c['data_root']=str(a.data_root.resolve())
    c.update(max_epochs=2,steps_per_epoch=2,output_root=str(HERE/'outputs_smoke'))
    torch.set_num_threads(2)
    rows=core.read_manifest(Path(c['data_root'])); fingerprint=data_fingerprint(rows,Path(c['data_root']))
    results=[run_one(condition,0,11,c,rows,core.choose_device(a.device),fingerprint,overwrite=True) for condition in c['conditions']]
    for key in ['initialization_sha256','real_sequence_sha256','optimizer_updates','real_fall_draws','real_adl_draws']:
        assert len({r[key] for r in results})==1,key
    assert all(r['optimizer_updates']==4 for r in results)
    assert [r['synthetic_draws'] for r in results]==[0,120,120]
    assert not list((HERE/'outputs_smoke').rglob('test_*predictions.csv'))
    print('PASS: all three arms train, save and reload checkpoints; matched real stream/exposure; validation only. Smoke outputs are isolated.')
if __name__=='__main__':main()
