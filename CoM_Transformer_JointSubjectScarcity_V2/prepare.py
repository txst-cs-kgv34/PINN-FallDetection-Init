"""Audit prepared young ADLs and freeze the joint-subject scarcity scenarios."""
import json
from pathlib import Path
import scarcity as sc
import detector_core as core

def main():
    cfg=sc.load();root=Path(cfg['data_root'])
    manifest=root/'dataset_manifest.csv'
    info=json.loads((root/'dataset_info.json').read_text())
    if info['folds']!=cfg['folds']:raise ValueError('Source folds changed')
    if info['source_manifest_sha256']!=cfg['expected_manifest_sha256'] or info['audit_csv_sha256']!=sc.digest(cfg['audit_csv']):
        raise ValueError('Prepared data source or young-ADL trial audit changed')
    rows=core.read_manifest(root);plans=sc.build_plans(rows,cfg)
    needed=set(i for p in plans for role in ('train','validation','test') for i in p[role+'_ids'])
    hashes={}
    for r in rows:
        if r['sample_id'] not in needed:continue
        p=(root/r['data_file']).resolve()
        if not p.is_relative_to(root):raise ValueError('Data file outside source directory')
        x,mask=core.load_trajectory(str(p))
        if len(x)!=int(r['sample_count']) or not mask.any():raise ValueError(f'Invalid samples: {p}')
        if int(r['label'])==1 and not mask[max(0,len(mask)-cfg['window_length']):].any():
            raise ValueError('Empty final fall window')
        hashes[r['sample_id']]=sc.digest(p)
    target=sc.HERE/'prepared';target.mkdir(exist_ok=True)
    core.write_json(target/'plans.json',plans)
    core.write_json(target/'input_audit.json',dict(config_sha256=sc.digest(sc.HERE/'config.json'),
        manifest_sha256=sc.digest(manifest),array_sha256=hashes,protocol='class_balanced_joint_subject_scarcity_v2'))
    sc.save_scenarios(plans,target/'scenario_counts.csv')
    print(f'Validated {len(hashes)} arrays; prepared {len(plans)} scenarios and {len(plans)*len(cfg["seeds"])} runs.')
if __name__=='__main__':main()
