#!/usr/bin/env python3
"""Paired direct/PEP runs on identical two-segment network. Dry-run by default."""
import argparse,csv,json,subprocess,sys,shlex
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser()
p.add_argument('--execute',action='store_true');p.add_argument('--wrapper',default='/usr/local/sbin/connection-splitting-dynamic-run')
p.add_argument('--trials',type=int,default=20);p.add_argument('--bandwidths',type=int,nargs='+',default=[10])
p.add_argument('--delays',type=int,nargs='+',default=[20,100]);p.add_argument('--means',type=float,nargs='+',default=[0,1,2,3,4])
p.add_argument('--cv',type=float,nargs='+',default=[0,0.1,0.25,0.5]);p.add_argument('--rho',type=float,nargs='+',default=[0.8])
p.add_argument('--profiles',nargs='+',choices=['constant','ar1','iid'],default=['constant','ar1'])
p.add_argument('--interval',type=float,default=1.0);p.add_argument('--timeout',type=int,default=600)
p.add_argument('--data-size',type=int,default=10000000);p.add_argument('--seed',type=int,default=20261120)
p.add_argument('--protocol',choices=['tcp-cubic','tcp-bbr','picoquic-cubic'],default='tcp-cubic')
p.add_argument('--far-delay',type=int,default=20);p.add_argument('--far-bw',type=int,default=10)
p.add_argument('--out',type=Path,default=ROOT/'out/dynamic_packet_loss')
a=p.parse_args()
if a.trials<1 or a.timeout<1: p.error('trials and timeout must be positive')
a.out.mkdir(parents=True,exist_ok=True)
rows=[]
for bw in a.bandwidths:
 for delay in a.delays:
  for mean in a.means:
   for cv in a.cv:
    for rho in a.rho:
     for profile in a.profiles:
      if profile=='constant' and cv!=0: continue
      if profile!='constant' and cv==0: continue
      if mean==0 and cv!=0: continue
      sd=mean*cv
      for pep in ([False,True] if a.protocol.startswith('tcp') else [False]):
       tag=f'{a.protocol}_'+('pep' if pep else 'end_to_end')+f'_{profile}_bw{bw}_d{delay}_mean{mean:g}_cv{cv:g}_rho{rho:g}'
       dest=a.out/tag
       proto='picoquic' if a.protocol.startswith('picoquic') else 'tcp'
       cca='bbr' if 'bbr' in a.protocol else 'cubic'
       cmd=[a.wrapper,'--timeout',str(a.timeout),'--topology','two_segment',
            '--bw1',str(bw),'--delay1',str(delay),'--loss1',str(mean),'--bw2',str(a.far_bw),
            '--delay2',str(a.far_delay),'--loss2','0','--qdisc','red','--dynamic-profile',profile,
            '--dynamic-mean',str(mean),'--dynamic-sd',str(sd),'--dynamic-rho',str(rho),
            '--dynamic-interval',str(a.interval),'--dynamic-seed',str(a.seed),
            '--dynamic-segment','near','--dynamic-outdir',str(dest),'-t',str(a.trials),'--label',tag]
       if pep: cmd+=['--pep']
       cmd += [proto,'-cca',cca,'-n',str(a.data_size)]
       row=dict(tag=tag,protocol=a.protocol,pep=pep,topology='two_segment',bw1_mbps=bw,delay1_ms=delay,
                bw2_mbps=a.far_bw,delay2_ms=a.far_delay,loss2_percent=0,mean_loss_percent=mean,
                sd_pp=sd,cv=cv,rho=rho,profile=profile,interval_s=a.interval,seed=a.seed,
                trials=a.trials,timeout_s=a.timeout,transfer_bytes=a.data_size,command=shlex.join(cmd))
       if a.execute:
        dest.mkdir(parents=True,exist_ok=True)
        with (dest/'console.log').open('w') as log: result=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        row['exit_code']=result.returncode
        print(tag,'exit=',result.returncode,flush=True)
       else: print('DRY RUN:',row['command'])
       rows.append(row)
with (a.out/'manifest.csv').open('w',newline='') as f:
 w=csv.DictWriter(f,fieldnames=list(rows[0]) if rows else ['tag']);w.writeheader();w.writerows(rows)
print('Manifest:',a.out/'manifest.csv')
