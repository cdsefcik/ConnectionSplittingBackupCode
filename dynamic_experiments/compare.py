#!/usr/bin/env python3
"""Analyze observed results, do not silently treat failures as zero throughput."""
import csv,json,math,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
out=ROOT/'out/dynamic_packet_loss'
manifest=out/'manifest.csv'
if not manifest.exists(): raise SystemExit('Run run_grid.py first')
rows=list(csv.DictReader(manifest.open()))
records=[]
for row in rows:
 result=out/row['tag']/'result.json'
 if not result.exists(): continue
 d=json.loads(result.read_text())
 for i,v in enumerate(d['outputs'],1):
  meta=v.get('additional_data',{})
  records.append({**{k:row[k] for k in row if k!='command'},'trial':i,
                  'success':v.get('success',False),'timeout':v.get('timeout',False),
                  'throughput_mbps':v.get('throughput_mbps',''),
                  'time_s':v.get('time_s',''),
                  'observed_schedule_mean_percent':meta.get('realized_schedule_mean_percent',''),
                  'observed_schedule_sd_pp':meta.get('realized_schedule_sd_pp',''),
                  'loss_trace':meta.get('dynamic_loss_trace','')})
if not records: raise SystemExit('No result.json files yet; run experiments with --execute')
with (out/'trial_results.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(records[0]));w.writeheader();w.writerows(records)
groups={}
for r in records:
 key=(r['protocol'],r['pep'],r['bw1_mbps'],r['delay1_ms'],r['mean_loss_percent'],r['cv'],r['rho'],r['profile'])
 groups.setdefault(key,[]).append(r)
summary=[]
for key,rs in groups.items():
 vals=[float(r['throughput_mbps']) for r in rs if r['success'] and r['throughput_mbps']!='']
 summary.append(dict(zip(['protocol','pep','bw1_mbps','delay1_ms','mean_loss_percent','cv','rho','profile'],key),
                     n_total=len(rs),n_success=len(vals),n_failed=len(rs)-len(vals),
                     success_rate=len(vals)/len(rs),mean_success_throughput_mbps=statistics.mean(vals) if vals else '',
                     sd_success_throughput_mbps=statistics.stdev(vals) if len(vals)>1 else ''))
with (out/'summary.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
# Compare PEP and E2E under same network and loss schedule parameters.
comparisons=[]
for r in summary:
 if r['pep']!='True': continue
 match=next((x for x in summary if x['pep']=='False' and all(x[k]==r[k] for k in ['protocol','bw1_mbps','delay1_ms','mean_loss_percent','cv','rho','profile'])),None)
 if match and r['mean_success_throughput_mbps']!='' and match['mean_success_throughput_mbps']!='':
  p=float(r['mean_success_throughput_mbps']);e=float(match['mean_success_throughput_mbps'])
  comparisons.append({**{k:r[k] for k in ['protocol','bw1_mbps','delay1_ms','mean_loss_percent','cv','rho','profile']},
                      'pep_mean_mbps':p,'e2e_mean_mbps':e,'pep_minus_e2e_mbps':p-e,
                      'pep_over_e2e_ratio':p/e if e else '', 'pep_success_rate':r['success_rate'],
                      'e2e_success_rate':match['success_rate']})
if comparisons:
 with (out/'paired_configuration_comparison.csv').open('w',newline='') as f:
  w=csv.DictWriter(f,fieldnames=list(comparisons[0]));w.writeheader();w.writerows(comparisons)
try:
 import matplotlib;matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 for r in records:
  trace=r['loss_trace']
  if not trace or not Path(trace).exists(): continue
  points=list(csv.DictReader(open(trace)))
  if not points:continue
  fig,ax=plt.subplots(figsize=(9,4));ax.step([float(p['elapsed_s']) for p in points],
    [float(p['configured_loss_percent']) for p in points],where='post')
  ax.set(xlabel='Elapsed seconds',ylabel='Configured loss (%)',title=f"{r['protocol']} | PEP={r['pep']} | BW1={r['bw1_mbps']} Mbps | delay1={r['delay1_ms']} ms\nmean={r['mean_loss_percent']}% SD={float(r['mean_loss_percent'])*float(r['cv']):.3f} pp rho={r['rho']} trial={r['trial']}")
  fig.tight_layout();fig.savefig(out/r['tag']/f"loss_trial_{int(r['trial']):03d}.png",dpi=140);plt.close(fig)
except ImportError: print('matplotlib not installed; CSVs still generated')
print('Wrote trial_results.csv, summary.csv, and any available comparisons/plots')
