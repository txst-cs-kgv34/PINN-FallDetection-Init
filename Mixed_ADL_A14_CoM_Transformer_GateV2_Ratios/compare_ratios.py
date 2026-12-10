#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import wilcoxon

import detector_core as core


HERE = Path(__file__).resolve().parent
def holm(rows: list[dict]) -> None:
    order=sorted(range(len(rows)),key=lambda i:rows[i]["p_value"]); running=0.0; total=len(rows)
    for rank,index in enumerate(order):
        adjusted=min(1.0,(total-rank)*rows[index]["p_value"]); running=max(running,adjusted); rows[index]["p_value_holm"]=running


def main() -> None:
    parser=argparse.ArgumentParser(description="Compare seven controlled source-composition conditions."); parser.add_argument("--config",type=Path,default=HERE/"config.json"); args=parser.parse_args()
    config=core.load_config(args.config); output=Path(config["output_root"]); conditions=list(config["conditions"]); records=[]
    for condition in conditions:
        for path in sorted((output/condition).glob("fold_*/seed_*/metrics.json")): records.append(json.loads(path.read_text()))
    frame=pd.DataFrame(records)
    expected=len(conditions)*len(config["folds"])*len(config["seeds"])
    if len(frame)!=expected: raise ValueError(f"Expected {expected} completed runs, found {len(frame)}")
    counts=frame.groupby("condition").size().to_dict()
    if any(counts.get(condition)!=len(config["folds"])*len(config["seeds"]) for condition in conditions): raise ValueError(f"Incomplete conditions: {counts}")
    destination=output/"comparison"; destination.mkdir(parents=True,exist_ok=True); frame.sort_values(["condition","fold_index","seed"]).to_csv(destination/"all_run_metrics.csv",index=False)
    metrics=list(config["comparison_metrics"])+[f"test_{activity}_sensitivity" for activity in core.FALL_ACTIVITIES]
    metrics += [f"test_{activity}_specificity" for activity in ("A08_TUG", "A08_WALK", "A09_SITSTAND")]
    fold_frame=frame.groupby(["condition","fold_index"],as_index=False)[metrics].mean(); fold_frame.to_csv(destination/"fold_seed_averaged_metrics.csv",index=False)
    summary=[]
    for condition in conditions:
        subset=frame[frame.condition==condition]
        for metric in metrics:
            values=pd.to_numeric(subset[metric],errors="coerce"); summary.append({"condition":condition,"metric":metric,"mean":values.mean(),"standard_deviation":values.std(ddof=1),"minimum":values.min(),"maximum":values.max()})
    pd.DataFrame(summary).to_csv(destination/"condition_summary.csv",index=False)
    tests=[]
    for metric in metrics:
        metric_rows=[]
        for second in conditions[1:]:
            first = "real_only"
            left=fold_frame[fold_frame.condition==first].sort_values("fold_index")[metric].to_numpy(float); right=fold_frame[fold_frame.condition==second].sort_values("fold_index")[metric].to_numpy(float); differences=right-left
            try: statistic,p_value=wilcoxon(left,right,alternative="two-sided")
            except ValueError: statistic,p_value=0.0,1.0
            metric_rows.append({"metric":metric,"first":first,"second":second,"mean_second_minus_first":float(np.mean(differences)),"median_second_minus_first":float(np.median(differences)),"wilcoxon_statistic":float(statistic),"p_value":float(p_value)})
        holm(metric_rows); tests.extend(metric_rows)
    pd.DataFrame(tests).to_csv(destination/"paired_wilcoxon_holm.csv",index=False)
    best={}
    summary_frame=pd.DataFrame(summary)
    for metric in metrics:
        subset=summary_frame[summary_frame.metric==metric]; maximize=metric!="false_positive_events_per_adl_minute"; row=subset.loc[subset["mean"].idxmax() if maximize else subset["mean"].idxmin()]; best[metric]={"condition":row.condition,"mean":float(row["mean"])}
    core.write_json(destination/"comparison_summary.json",{"completed_runs":len(frame),"conditions":conditions,"folds":len(config["folds"]),"seeds":config["seeds"],"inference_unit":"seed-averaged fold","best_mean_by_metric":best})
    lines=["# Mixed ADL/A10–A14 detector ratio comparison","",f"Completed runs: **{len(frame)}/{expected}**.","","All conditions use identical folds, seeds, architecture, optimizer, real-only normalization, and real-only validation/test sets.","","| Metric | Best mean condition | Mean |","|:--|:--|--:|"]
    for metric,value in best.items(): lines.append(f"| {metric} | {value['condition']} | {value['mean']:.4f} |")
    lines.extend(["","Baseline comparisons use five seed-averaged fold pairs per metric with Holm adjustment across six conditions. Five folds have limited power; interpret effect direction and fold consistency alongside p-values."])
    (destination/"COMPARISON.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    print(f"Saved comparison to {destination}")


if __name__ == "__main__":
    main()
