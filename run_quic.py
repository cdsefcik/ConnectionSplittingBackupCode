"""Run from existing project root; separate output, no TCP changes."""
import argparse,csv,json,math,subprocess,shlex
from pathlib import Path
from datetime import datetime
import run_remaining_study as old
ROOT=Path.cwd(); OUT=ROOT/'out/quic_extension'; PLAN=ROOT/'quic_plan.csv'
rows=list(csv.DictReader(PLAN.open()))
def valid(d,r):
    e=old.expected(r);e['topology']='two_segment' if r['path']=='end_to_end' else 'direct'
    i=d.get('inputs',{}); o=d.get('outputs',[])
    if i.get('protocol')!='PICOQUIC' or i.get('qdisc')!='red' or len(o)!=e['num_trials']:return False
    for k,v in e.items():
        if k=='protocol':continue
        a=i.get(k)
        if isinstance(v,bool):
            if a is not v:return False
        elif isinstance(v,(float,int)):
            try:
                if not math.isclose(float(a),v,abs_tol=1e-7):return False
            except (ValueError,TypeError):return False
        elif a!=v:return False
    return all(x.get('success') is True and x.get('timeout') is False and math.isfinite(x.get('throughput_mbps',0)) and x['throughput_mbps']>0 for x in o)
def locate(r):
    candidates=list(OUT.glob(r['tag']+'*/result.json'))
    if r['path']=='end_to_end':candidates+=list((ROOT/'out/notebook_runs').glob(r['tag']+'*/result.json'))
    for p in sorted(candidates):
        try:
            if valid(json.loads(p.read_text()),r):return p
        except (ValueError,OSError,TypeError):pass
    return None
def main():
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--limit',type=int,default=1000);p.add_argument('--smoke',action='store_true');a=p.parse_args();count=0
    selected=rows if not a.smoke else [r for r in rows if '_constant_bw10_d20_mean2_' in r['tag']]
    for original in selected:
        r=dict(original)
        if a.smoke:r.update(trials='1',tag='smoke_'+r['tag'])
        if locate(r):print('SKIP',r['tag']);continue
        if count>=a.limit:break
        dest=OUT/(r['tag']+'_'+datetime.now().strftime('%Y%m%d_%H%M%S_%f'))
        cmd=old.command(r,dest);cmd[cmd.index('--topology')+1]='two_segment' if r['path']=='end_to_end' else 'direct'
        print(shlex.join(cmd),flush=True);count+=1
        if not a.execute:continue
        dest.mkdir(parents=True);(dest/'command.txt').write_text(shlex.join(cmd))
        with (dest/'console.log').open('w') as f:proc=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,cwd=ROOT)
        if proc.returncode or not locate(r):raise SystemExit('Failed: '+str(dest/'console.log'))
if __name__=='__main__':main()
