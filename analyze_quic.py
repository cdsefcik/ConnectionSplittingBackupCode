import json
import pandas as pd
import numpy as np
from scipy.stats import ttest_rel
import matplotlib.pyplot as plt
from run_quic import rows,locate,OUT
records=[]; missing=[]
for r in rows:
    p=locate(r)
    if p is None:missing.append(r['tag']);continue
    for j,x in enumerate(json.loads(p.read_text())['outputs'],1):
        records.append(dict(tag=r['tag'],cca=r['cca'],condition=r['tag'].split('_',2)[2] if r['path']!='end_to_end' else r['tag'].split('end_to_end_',1)[1],path=r['path'],trial=j,throughput=x['throughput_mbps'],source=str(p)))
OUT.mkdir(parents=True,exist_ok=True)
(OUT/'missing.txt').write_text('\n'.join(missing))
if missing:raise SystemExit(f'{len(missing)} missing configurations; see missing.txt')
# use explicit condition suffix for every path
for x in records:x['condition']=x['tag'].split('_'+x['path']+'_',1)[1]
df=pd.DataFrame(records);df.to_csv(OUT/'measurements.csv',index=False)
w=df.pivot(index=['cca','condition','trial'],columns='path',values='throughput').reset_index();w['predicted_split']=w[['near','far']].min(axis=1);w['gain_percent']=100*(w.predicted_split/w.end_to_end-1);w.to_csv(OUT/'trial_predictions.csv',index=False)
summary=[]
for (cca,c),g in w.groupby(['cca','condition']):
    t,p=ttest_rel(g.predicted_split,g.end_to_end);summary.append(dict(cca=cca,condition=c,n=len(g),direct=g.end_to_end.mean(),predicted=g.predicted_split.mean(),gain_percent=100*(g.predicted_split.mean()/g.end_to_end.mean()-1),p_value=p))
s=pd.DataFrame(summary);order=s.p_value.fillna(1).sort_values().index;s['holm_p']=np.nan;s.loc[order,'holm_p']=np.minimum(1,np.maximum.accumulate(s.loc[order,'p_value'].fillna(1).to_numpy()*np.arange(len(s),0,-1)));s.to_csv(OUT/'summary.csv',index=False)
for cca,g in s.groupby('cca'):
    ax=g.set_index('condition')[['direct','predicted']].plot.bar(figsize=(13,5));ax.set_ylabel('Throughput (Mbps)');ax.set_title('QUIC '+cca+' — measured direct vs predicted split');plt.tight_layout();plt.savefig(OUT/f'{cca}_throughput.png',dpi=160);plt.close()
print(s.to_string(index=False))
