#!/usr/bin/env python3
"""Independent checks of the saved dynamic packet-loss study (read-only)."""
import argparse
from pathlib import Path
import json
import numpy as np
import pandas as pd

KEYS=['protocol','cca','pep','profile','mean_loss_percent','sd_pp','rho','interval_s','bw1_mbps','bw2_mbps','delay1_ms','delay2_ms','data_size','base_seed']

def check(condition, message, problems):
    print(('PASS' if condition else 'FAIL') + ': ' + message)
    if not condition: problems.append(message)

def trace_path(root, value):
    if pd.isna(value) or not str(value).strip(): return None
    p=Path(str(value))
    if p.exists(): return p
    parts=p.parts
    if 'out' in parts:
        candidate=root.joinpath(*parts[parts.index('out')+1:])
        if candidate.exists(): return candidate
    candidate=root/p
    return candidate if candidate.exists() else None

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--out',default='out',help='Project out directory')
    ap.add_argument('--baseline',help='Optional original FrozenCopy.zip or original out directory (not compared automatically)')
    args=ap.parse_args()
    root=Path(args.out).expanduser().resolve()
    analysis=root/'research_analysis'
    problems=[]
    print('Data directory:',root)
    required=['experiment_plan.csv','all_trials.csv','summary_statistics.csv','statistical_comparisons.csv','selection_audit.csv','source_provenance.csv']
    for f in required:
        if not (analysis/f).is_file():
            problems.append('Missing analysis file: '+f)
    if problems:
        for p in problems:print('FAIL:',p)
        return 1
    plan=pd.read_csv(analysis/'experiment_plan.csv')
    trials=pd.read_csv(analysis/'all_trials.csv')
    summary=pd.read_csv(analysis/'summary_statistics.csv')
    comp=pd.read_csv(analysis/'statistical_comparisons.csv')
    provenance=pd.read_csv(analysis/'source_provenance.csv')
    print('\n=== 1. Completeness ===')
    check(len(plan)==42,f'42 planned configurations (found {len(plan)})',problems)
    check(plan['tag'].is_unique,'Unique planned tags',problems)
    check(plan['status'].astype(str).str.contains('complete',case=False,na=False).all(),'All planned configurations marked complete',problems)
    check(len(trials)==840,f'840 selected trial rows (found {len(trials)})',problems)
    check(trials['success'].astype(str).str.lower().eq('true').all(),'All selected trial success flags true',problems)
    check(~trials['timeout'].astype(str).str.lower().eq('true').any(),'No selected trial timeout flags',problems)
    check(np.isfinite(pd.to_numeric(trials['throughput_mbps'],errors='coerce')).all() and (pd.to_numeric(trials['throughput_mbps'],errors='coerce')>0).all(),'All selected throughput values positive and finite',problems)
    check((pd.to_numeric(trials['time_s'],errors='coerce')>0).all(),'All selected transfer times positive',problems)
    check(not trials.duplicated(KEYS+['trial']).any(),'No duplicated configuration/trial identifiers',problems)
    counts=trials.groupby(KEYS,dropna=False).size()
    check(len(counts)==42 and counts.eq(20).all(),f'42 groups with exactly 20 trials (found {len(counts)} groups)',problems)
    check(all(set(x)==set(range(1,21)) for x in trials.groupby(KEYS,dropna=False)['trial'].apply(list)),'Each configuration has trials 1–20',problems)
    check(trials['provenance_type'].astype(str).str.contains('native',case=False).all(),'All selected rows marked native',problems)
    print('\n=== 2. Independent summary recalculation ===')
    recalculated=trials.groupby(KEYS,dropna=False)['throughput_mbps'].agg(n='size',mean_calc='mean',sd_calc='std').reset_index()
    merged=summary.merge(recalculated,on=KEYS,how='outer',indicator=True)
    check(merged['_merge'].eq('both').all() and len(merged)==42,'All summary groups match selected trial groups',problems)
    if merged['_merge'].eq('both').all():
        mean_err=(merged['mean_mbps']-merged['mean_calc']).abs().max()
        sd_err=(merged['sd_mbps']-merged['sd_calc']).abs().max()
        n_ok=(merged['n_x']==merged['n_y']).all()
        check(n_ok and mean_err<1e-6 and sd_err<1e-6,f'Mean/SD/count independently match (max errors {mean_err:.2g}, {sd_err:.2g})',problems)
    print('\n=== 3. Raw result consistency ===')
    source_fail=[]
    for source,group in trials.groupby('source'):
        path=Path(str(source))
        if not path.is_file(): path=root/str(source).removeprefix('out/')
        if not path.is_file():
            source_fail.append((source,'source missing'));continue
        if path.suffix=='.json':
            try:
                rec=json.loads(path.read_text())
                outs=rec.get('outputs',[])
                if len(outs)!=20:source_fail.append((source,f'raw output count {len(outs)}'))
                elif any(not o.get('success') or o.get('timeout') for o in outs):source_fail.append((source,'raw trial failure'))
                else:
                    a=np.array([o.get('throughput_mbps',np.nan) for o in outs],float)
                    b=group.sort_values('trial')['throughput_mbps'].to_numpy(float)
                    if not np.allclose(a,b,atol=1e-7,rtol=1e-9):source_fail.append((source,'throughput mismatch'))
            except Exception as e:source_fail.append((source,str(e)))
    check(not source_fail,f'Raw result source consistency ({len(source_fail)} issues)',problems)
    for item in source_fail[:12]:print('  ',item)
    print('\n=== 4. Loss-trace checks ===')
    trace_fail=[]; trace_rows=[]
    for row in trials.itertuples(index=False):
        p=trace_path(root,row.trace)
        if p is None:trace_fail.append((row.label,row.trial,'trace missing'));continue
        try:
            df=pd.read_csv(p)
            x=pd.to_numeric(df['configured_loss_percent'],errors='coerce').to_numpy(float)
            if len(x)<1 or not np.isfinite(x).all() or np.any((x<0)|(x>100)):
                trace_fail.append((row.label,row.trial,'invalid trace values'));continue
            if row.profile=='constant' and not np.allclose(x,float(row.mean_loss_percent),atol=1e-8):
                trace_fail.append((row.label,row.trial,'constant trace not constant'))
            if row.profile=='ar1' and len(x)>2 and float(row.sd_pp)>0 and np.std(x)<1e-10:
                trace_fail.append((row.label,row.trial,'dynamic trace has zero variation'))
            trace_rows.append(dict(label=row.label,trial=row.trial,profile=row.profile,target_mean=row.mean_loss_percent,target_sd=row.sd_pp,observed_mean=float(np.mean(x)),observed_sd=float(np.std(x,ddof=1)) if len(x)>1 else np.nan,n_samples=len(x)))
        except Exception as e:trace_fail.append((row.label,row.trial,str(e)))
    check(not trace_fail,f'All trace files readable and basic conditions valid ({len(trace_fail)} issues)',problems)
    for item in trace_fail[:12]:print('  ',item)
    if trace_rows:
        td=pd.DataFrame(trace_rows)
        td.to_csv(analysis/'independent_trace_audit.csv',index=False)
        print('Saved:',analysis/'independent_trace_audit.csv')
        print('Trace mean deviation (absolute) summary, percentage points:')
        print(td.assign(deviation=lambda d:(d.observed_mean-d.target_mean).abs()).groupby('profile')['deviation'].agg(['count','mean','max']).to_string())
        print('Note: short AR(1) traces need not match target moments exactly; this is NOT a test of empirical packet drops.')
    print('\n=== 5. Independent PEP gains at 2% loss, 20 ms ===')
    focus=trials[(trials['mean_loss_percent']==2)&(trials['delay1_ms']==20)&(trials['bw1_mbps']==10)&(trials['sd_pp'].isin([0,0.5]))]
    for (protocol,cca,profile,sd),g in focus.groupby(['protocol','cca','profile','sd_pp']):
        if g['pep'].nunique()!=2:continue
        a=g.loc[g.pep==True,'throughput_mbps'].to_numpy(float)
        b=g.loc[g.pep==False,'throughput_mbps'].to_numpy(float)
        if len(a)==20 and len(b)==20:
            print(f'{protocol}/{cca} {profile} SD={sd:g}: PEP={a.mean():.4f}, direct={b.mean():.4f}, difference={a.mean()-b.mean():+.4f} Mbps, gain={(a.mean()/b.mean()-1)*100:+.2f}%')
    print('\n=== 6. Comparison metadata ===')
    check(not comp.empty,'Statistical comparison table present',problems)
    check(comp['p_value'].dropna().between(0,1).all(),'Raw p-values in [0,1]',problems)
    check(comp['p_holm'].dropna().between(0,1).all(),'Holm-adjusted p-values in [0,1]',problems)
    print('Comparison rows:',len(comp),'| Provenance rows:',len(provenance))
    print('Caution: independent verification of confidence intervals, pairing, and Holm family definitions requires additional statistical checks.')
    print('\n=== RESULT ===')
    if problems:
        print(f'{len(problems)} check(s) failed. Review above before interpreting the study.')
        return 1
    print('All automated integrity checks passed. This does not prove causal validity or that applied packet drops matched configured probabilities.')
    return 0

if __name__=='__main__':
    raise SystemExit(main())
