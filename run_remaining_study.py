#!/usr/bin/env python3
"""Terminal launcher for the reviewed Jupyter experiment_plan.csv.
Runs one configuration at a time with interactive sudo; never runs Jupyter as root.
"""
import argparse, csv, json, subprocess, shlex, sys
from pathlib import Path
from datetime import datetime

ROOT=Path(__file__).resolve().parent
WRAPPER='/usr/local/sbin/connection-splitting-dynamic-run'
PLAN=ROOT/'out/research_analysis/experiment_plan.csv'
RUNS=ROOT/'out/notebook_runs'

def num(v): return float(v)
def expected(row):
    return {'protocol':row['protocol'], 'cca':row['cca'], 'pep':row['pep'].lower()=='true',
      'topology':'two_segment','dynamic_profile':row['profile'],'dynamic_segment':'near',
      'bw1_mbps':num(row['bw']),'delay1_ms':num(row['delay']),
      'bw2_mbps':num(row['far_bw']),'delay2_ms':num(row['far_delay']),
      'loss1_percent':num(row['mean']),'loss2_percent':0.,
      'dynamic_mean_percent':num(row['mean']),'dynamic_sd_percentage_points':num(row['sd']),
      'dynamic_rho':num(row['rho']),'dynamic_interval_s':num(row['interval']),
      'dynamic_seed':int(float(row['seed'])),'data_size':int(float(row['data_size'])),
      'num_trials':int(float(row['trials']))}

def valid(record,row):
    if not isinstance(record,dict): return False
    i=record.get('inputs',{}); outs=record.get('outputs',[]); e=expected(row)
    if len(outs)!=e['num_trials'] or not all(isinstance(o,dict) and o.get('success') is True and o.get('timeout') is False and isinstance(o.get('throughput_mbps'),(int,float)) and o['throughput_mbps']>0 for o in outs): return False
    p=str(i.get('protocol','')).upper()
    if e['protocol'].startswith('tcp') and p!='LINUX_TCP':return False
    if e['protocol'].startswith('picoquic') and 'PICOQUIC' not in p:return False
    for k,v in e.items():
        if k=='protocol':continue
        actual=i.get(k)
        if isinstance(v,bool):
            if actual is not v:return False
        elif isinstance(v,(int,float)):
            try:
                if abs(float(actual)-v)>1e-7:return False
            except (ValueError,TypeError):return False
        elif actual!=v:return False
    return True

def has_native(row):
    # Existing final results are recognized even when the notebook was interrupted.
    for path in (ROOT/'out').rglob('result.json'):
        try:
            if valid(json.loads(path.read_text()),row):return str(path)
        except (OSError,ValueError):pass
    return None

def command(row,dest):
    c=expected(row)
    cmd=['sudo',WRAPPER,'--timeout',str(int(float(row['timeout']))),
      '--topology','two_segment','--bw1',str(int(c['bw1_mbps'])),
      '--delay1',str(int(c['delay1_ms'])),'--loss1',str(c['loss1_percent']),
      '--bw2',str(int(c['bw2_mbps'])),'--delay2',str(int(c['delay2_ms'])),
      '--loss2','0','--qdisc','red','--dynamic-profile',c['dynamic_profile'],
      '--dynamic-mean',str(c['dynamic_mean_percent']),
      '--dynamic-sd',str(c['dynamic_sd_percentage_points']),
      '--dynamic-rho',str(c['dynamic_rho']),
      '--dynamic-interval',str(c['dynamic_interval_s']),
      '--dynamic-seed',str(c['dynamic_seed']),
      '--dynamic-segment','near','--dynamic-outdir',str(dest),
      '-t',str(c['num_trials']),'--label',row['tag']]
    if c['pep']:cmd+=['--pep']
    cmd+=['tcp' if c['protocol'].startswith('tcp') else 'picoquic','-cca',c['cca'],'-n',str(c['data_size'])]
    return cmd

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--execute',action='store_true',help='Actually launch simulations; otherwise preview only')
    ap.add_argument('--limit',type=int,default=100,help='Maximum new configurations this invocation')
    args=ap.parse_args()
    if not PLAN.exists():sys.exit('Missing '+str(PLAN)+'; generate it from notebook planning cell first.')
    rows=list(csv.DictReader(PLAN.open()))
    if not rows:sys.exit('Empty experiment plan.')
    if args.execute and not Path(WRAPPER).is_file():sys.exit('Wrapper missing: '+WRAPPER)
    RUNS.mkdir(parents=True,exist_ok=True)
    attempted=0; skipped=0
    for row in rows:
        # Preserve the original audited four final datasets, including reconstructed PEP.
        # Re-check disk for all other results on each launch.
        if row.get('status','').startswith('SKIP') and row.get('found_at','').strip():
            print('SKIP previously audited:',row['tag']);skipped+=1;continue
        native=has_native(row)
        if native:
            print('SKIP validated:',row['tag'],native);skipped+=1;continue
        if attempted>=args.limit:break
        if not args.execute:
            print('WOULD RUN:',row['tag']);attempted+=1;continue
        dest=RUNS/row['tag']
        if dest.exists():dest=RUNS/(row['tag']+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        dest.mkdir(parents=True,exist_ok=False)
        cmd=command(row,dest)
        (dest/'command.txt').write_text(shlex.join(cmd)+'\n')
        print('\nRUN',row['tag'],'\n',shlex.join(cmd),flush=True)
        attempted+=1
        # Terminal owns stdin, so sudo can prompt safely. Never store a password.
        with (dest/'console.log').open('w') as log:
            proc=subprocess.run(cmd,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT)
        try:record=json.loads((dest/'result.json').read_text())
        except (OSError,ValueError):record=None
        if proc.returncode!=0 or not valid(record,row):
            print('FAILED / INCOMPLETE; stopped. Log:',dest/'console.log')
            sys.exit(1)
        print('COMPLETE:',row['tag'],flush=True)
    print(f'Finished invocation: {attempted} new configurations; {skipped} skipped.')
    if not args.execute:print('DRY RUN ONLY: add --execute to run simulations.')

if __name__=='__main__':main()
