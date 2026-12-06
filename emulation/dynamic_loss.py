"""Window-level correlated loss schedule; percent and percentage-point units."""
import csv, math, random, statistics, threading, time
from pathlib import Path


def schedule(mean, sd, rho, count, seed, model='ar1'):
    """Deterministic schedules. AR(1) is a *simplified* correlated model, not Wu et al TVAR."""
    if not (0 <= mean <= 100 and sd >= 0 and -0.99 < rho < 0.99 and count > 0):
        raise ValueError('Invalid loss schedule parameters')
    if mean == 0 and sd: raise ValueError('A zero mean cannot have positive SD without negative loss')
    r=random.Random(seed)
    if model == 'constant' or sd == 0: return [float(mean)]*count
    if model not in ('ar1','iid'): raise ValueError(model)
    x=r.gauss(0,1); z=[]
    for _ in range(count):
        if model == 'iid': x=r.gauss(0,1)
        else: x=rho*x+math.sqrt(1-rho*rho)*r.gauss(0,1)
        z.append(x)
    # Finite-run normalization reduces accidental mean differences between matched runs.
    zm=statistics.mean(z)
    zs=statistics.pstdev(z)
    if zs < 1e-12: return [float(mean)]*count
    vals=[max(0.,min(100.,mean+sd*(v-zm)/zs)) for v in z]
    # Near physical bounds, clipping changes realized moments; record, never mislabel.
    return vals

class DynamicLoss:
    def __init__(self, network, topology, mean, sd, interval, seed, profile, outdir, trial,
                 rho=0.8, duration=600, segment='near'):
        self.network=network; self.mean=float(mean); self.sd=float(sd)
        self.interval=float(interval); self.seed=int(seed); self.profile=profile
        self.rho=float(rho); self.segment=segment; self.duration=float(duration)
        if self.interval<=0 or self.duration<=0: raise ValueError('Invalid duration/interval')
        if segment not in ('near','far'): raise ValueError(segment)
        if topology=='direct' and segment=='far': raise ValueError('No far segment in direct topology')
        self.ifaces=['e1-eth0','e1-eth1'] if segment=='near' else ['e2-eth0','e2-eth1']
        self.delay=float(network.dynamic_delay_ms if segment=='near' else network.dynamic_delay2_ms)
        self.values=schedule(self.mean,self.sd,self.rho,math.ceil(self.duration/self.interval)+1,
                             self.seed,self.profile)
        self.outfile=Path(outdir)/f'loss_trace_trial_{trial:03d}.csv'
        self.outfile.parent.mkdir(parents=True,exist_ok=True)
        self.stop_event=threading.Event(); self.thread=None; self.samples=[]; self.error=None
        self.started=None; self.file=None; self.writer=None
    def apply(self, value):
        for iface in self.ifaces:
            host=self.network.iface_to_host[iface]
            self.network.popen(host, f'tc qdisc change dev {iface} root handle 2: netem delay {self.delay:g}ms loss {value:.6f}%', console_logger=lambda msg:None)
    def _run(self):
        try:
            for i in range(1,len(self.values)):
                if self.stop_event.wait(max(0,self.started+i*self.interval-time.monotonic())): break
                self._write(i)
        except Exception as exc: self.error=repr(exc); self.stop_event.set()
    def _write(self,i):
        v=self.values[i]; self.apply(v)
        elapsed=time.monotonic()-self.started
        self.samples.append(v)
        self.writer.writerow([i,round(elapsed,5),v,self.mean,self.sd,self.rho,self.profile,self.interval,self.seed,self.segment,';'.join(self.ifaces)])
        self.file.flush()
    def start(self):
        self.file=self.outfile.open('w',newline='')
        self.writer=csv.writer(self.file)
        self.writer.writerow(['window','elapsed_s','configured_loss_percent','target_mean_percent','target_sd_pp','rho','model','interval_s','seed','segment','interfaces'])
        self.started=time.monotonic()
        try: self._write(0) # apply initial loss BEFORE starting client
        except BaseException: self.file.close(); raise
        self.thread=threading.Thread(target=self._run,daemon=True); self.thread.start()
    def stop(self):
        self.stop_event.set()
        if self.thread: self.thread.join(timeout=15)
        if self.file: self.file.close()
        if self.thread and self.thread.is_alive(): raise RuntimeError('Loss controller did not stop')
        if self.error: raise RuntimeError('Loss controller failed: '+self.error)
    def metadata(self):
        return {'dynamic_loss_trace':str(self.outfile),'scheduled_loss_samples':len(self.samples),
                'realized_schedule_mean_percent':statistics.mean(self.samples) if self.samples else None,
                'realized_schedule_sd_pp':statistics.pstdev(self.samples) if len(self.samples)>1 else 0.,
                'dynamic_model':self.profile,'dynamic_rho':self.rho,'dynamic_seed':self.seed,
                'dynamic_interval_s':self.interval,'dynamic_segment':self.segment}
