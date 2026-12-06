#!/usr/bin/env python3
import csv,json,statistics
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
root=Path(__file__).resolve().parents[1]/'out/dynamic_packet_loss'
rows=[]
for file in root.glob('*/result.json'):
 d=json.loads(file.read_text());i=d['inputs']
 vals=[o.get('throughput_mbps') for o in d['outputs'] if o.get('success') and o.get('throughput_mbps') is not None]
 rows.append(dict(run=file.parent.name,mode=i['label'].split('_')[0],topology=i['topology'],profile=i['dynamic_profile'],bw_mbps=i['bw1_mbps'],delay_ms=i['delay1_ms'],mean_loss_percent=i['dynamic_mean_percent'],sd_loss_pp=i['dynamic_sd_percentage_points'],interval_s=i['dynamic_interval_s'],seed=i['dynamic_seed'],trials=len(d['outputs']),successful=len(vals),timeouts=sum(bool(o.get('timeout')) for o in d['outputs']),mean_throughput_mbps=statistics.mean(vals) if vals else '',sd_throughput_mbps=statistics.stdev(vals) if len(vals)>1 else '',transfer_bytes=i['data_size']))
if not rows: raise SystemExit('No completed result.json files found')
with (root/'summary.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=rows[0].keys());w.writeheader();w.writerows(rows)
for r in rows:
 trace=root/r['run']/'loss_trace_trial_001.csv'
 if not trace.exists():continue
 with trace.open() as f: data=list(csv.DictReader(f))
 if not data:continue
 fig,ax=plt.subplots(figsize=(9,4))
 ax.step([float(x['elapsed_s']) for x in data],[float(x['loss_percent']) for x in data],where='post')
 ax.set(xlabel='Elapsed transfer time (s)',ylabel='Configured packet loss (%)',title=f"{r['run']} | {r['bw_mbps']} Mbps | {r['delay_ms']} ms | mean {r['mean_loss_percent']}% | SD {r['sd_loss_pp']} pp | every {r['interval_s']} s")
 fig.tight_layout();fig.savefig(root/r['run']/'loss_trace_trial_001.png',dpi=160);plt.close(fig)
print('Wrote summary.csv and loss trace plots. Failed trials are not treated as zero throughput.')
