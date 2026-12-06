# Connection-splitting — Dynamic Packet Loss extension

This is a modified copy of the supplied repository, **not** a verified Mininet runtime test. The original constant-loss input behavior remains the default when `--dynamic-profile` is omitted.

## Method

`--dynamic-mean 2 --dynamic-sd 0.5 --dynamic-profile normal` samples the configured loss probability once per `--dynamic-interval` seconds from N(2%, 0.5 percentage points), clipped to [0,100]%. This is **not** the same as constraining every sample to 1.5–2.5%. ±1 SD describes roughly 68% of an untruncated normal distribution. Clipping changes the actual mean/SD near 0% and 100%. The trace contains the actual configured sequence; it does not measure actual dropped-packet percentage. `alternating` gives exactly mean ± SD at alternating time steps, and `step` starts at mean-SD and switches to mean+SD after one interval (not necessarily a 50/50 split). `constant` gives the same mean throughout. Independent Bernoulli loss is still applied by netem **within** each interval.

The controller changes netem's root qdisc in place (`tc qdisc change ... root handle 2:`) on both emulation interfaces for link 1, preserving bandwidth HTB and queue setup. For two-segment PEP runs, link 2 remains fixed at `--loss2`; this is a deliberately asymmetric experiment. Every trial has a seeded loss trace CSV. Changing the loss profile while the connection is active is the experimental treatment.

## Run from repository root

Start with a dry run:

```
python3 dynamic_experiments/run_grid.py --mode tcp-cubic --bandwidths 10 --delays 20 --means 2 --sds 0.5 --profiles normal --trials 1
```

After confirming that your existing privileged wrapper runs this **modified** `emulation/main.py`, execute:

```
python3 dynamic_experiments/run_grid.py --execute --mode tcp-cubic --bandwidths 10 --delays 20 --means 2 --sds 0.5 --profiles normal --trials 1
python3 dynamic_experiments/plot_results.py
```

Run the same parameters with `--mode pep-cubic` to evaluate splitting, but note this uses the two-segment topology and is not a strictly matched topology comparison to `direct`. For a fair PEP effect comparison, use `--mode tcp-cubic-two-segment` against `--mode pep-cubic`, or `--mode tcp-bbr-two-segment` against `--mode pep-bbr`, holding both links constant except PEP. The supplied scripts are an initial experimental framework, not proof of equivalent topology.

For a constant-loss control, use `--profiles constant --sds 0` with otherwise matched parameters. Change `--mode` to `tcp-bbr`, `picoquic-cubic`, or `pep-bbr` for supported treatments. PicoQUIC and PEP dependencies must already work. The runner defaults to 20 trials and 10 MB transfers, and can be overridden. **Do not assume these transfer sizes equal the paper's.**

## Outputs

`out/dynamic_packet_loss/manifest.csv` records all requested configurations and commands. Each configuration folder contains `result.json`, `loss_trace_trial_XXX.csv`, and `console.log`. Run `plot_results.py` to create `summary.csv` and `loss_trace_trial_001.png`. Charts identify profile, bandwidth, delay, mean, SD, and interval; metadata includes seed, transfer size, topology and protocol. `result.json` records trial success and throughput. Failed transfers are excluded from mean throughput but their failure counts remain visible.

## Validation before publication

1. Verify `tc -s qdisc show dev e1-eth0` and `e1-eth1` inside the Mininet emulator while the client runs, and confirm HTB remains configured.
2. Confirm loss changes occur during long-running transfers (short transfers may complete before the second change).
3. Confirm the `loss_trace_trial_XXX.csv` values, timing, and observed network behavior.
4. Compare same topology, same data size, same bandwidth/delay, same trial count, and same loss schedules/seed where applicable. Measure the realized packet drop rate separately using qdisc statistics or packet traces.
5. If using production data, estimate SD from **fixed-duration windows of measured packet loss**, not individual Bernoulli packet outcomes. Report measurement interval, sample size, direction, and autocorrelation. A Gaussian is an assumption, not an established universal production loss distribution.

## Important limitation

The code was syntax-checked but cannot be end-to-end validated without root Mininet, PEPsal, and PicoQUIC. Running this copy alongside the old installation is not safe unless your sudo wrapper points to this copy rather than the original repository. No previous data are included or overwritten.
