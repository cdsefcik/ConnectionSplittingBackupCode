# Research-ready dynamic packet-loss extension (experimental, not yet Mininet-validated)

## Sources and what they actually establish
- Yuan, Rossman, Winstein (USENIX ATC 2025): original constant-loss reference, TCP/QUIC throughput characterization and split-throughput heuristic. https://github.com/StanfordSNR/connection-splitting
- Wu, Wu, Deng (Electronics 2023), doi:10.3390/electronics12051103: windowed non-stationary loss rates, time-varying autoregressive prediction, and a three-state improved Gilbert–Elliott simulation with state-specific Gaussian loss rates. **This package implements a simpler correlated AR(1) window-level sensitivity model, NOT the paper's full TVAR predictor or three-state GE process.**
- Chydzinski & Adamczyk (Informatica 2023), doi:10.15388/23-INFOR509: burst ratio and temporal clustering; does NOT prescribe SD or correlation for a 2% mean.

## Experimental assumptions, not paper-derived estimates
- Mean loss levels: 0%,1%,2%,3%,4% (Yuan comparison grid)
- Coefficient of variation SD/mean: 0, 0.1, 0.25, 0.5 (sensitivity levels, not empirical estimates)
- AR(1) rho=0.8 (assumption, not estimated from production measurements)
- Window length/update interval 1 second (design choice; not Wu's 10-second measurement windows)
- Loss is applied to both emulator interfaces of the *near segment*, as in original topology. The far segment has 0% loss.
- Fixed bandwidth/delay across paired conditions. TCP PEP vs TCP without PEP both use **two_segment**, preventing topology confounding.
- QUIC direct can be measured on two_segment, but PEPsal does not transparently split encrypted QUIC. Do not claim QUIC PEP measurements.

## Mathematical model
For window t, X_t = rho X_(t-1) + sqrt(1-rho^2)*epsilon_t, epsilon~N(0,1).
Normalize the generated finite sequence to mean 0, population SD 1; then p_t = clip(mu + sigma * X_t,0,100) percent. Finite-schedule normalization alters exact AR(1) statistics. Clipping alters achieved mean/SD near boundaries. The actual applied trace is authoritative. The *configured netem loss probability* is not measured packet-loss ratio.

## Critical integration details
The code modifies `tc qdisc change ... root handle 2: netem ...` rather than replacing the qdisc, preserving the original HTB/queue hierarchy. Each controller applies the first loss setting before the transfer. Subsequent settings change every interval while the client runs. It logs actual application times and configured values. An exception aborts the run; do not silently use partial results.

## Running
From the extracted project root, using the same Mininet-enabled Ubuntu environment:

```
python3 dynamic_experiments/run_grid.py --protocol tcp-cubic --bandwidths 10 --delays 20 --means 2 --cv 0 0.25 --rho 0.8 --trials 1
```

Dry run only. Review commands. Your privileged wrapper must invoke **this extracted project's** `emulation/main.py`, not the old repository. The wrapper previously installed for the old project may be hard-coded; inspect and update it before `--execute`.

```
python3 dynamic_experiments/run_grid.py --protocol tcp-cubic --bandwidths 10 --delays 20 --means 2 --cv 0 0.25 --rho 0.8 --trials 1 --execute
python3 dynamic_experiments/compare.py
```

After validation, increase trials to 20, add means 0..4 and delays 20/100. Use `--protocol tcp-bbr` separately, and `--protocol picoquic-cubic` for QUIC end-to-end only. If PicoQUIC times out, treat those as failures, not zero throughput. `--data-size` must be matched to original reference configurations. For 0% loss use only constant condition.

## Data products
`out/dynamic_packet_loss/manifest.csv` holds every configuration, command, transfer size, topology, PEP status and expected conditions. Each condition has `result.json`, per-trial `loss_trace_trial_NNN.csv` and `console.log`. Run `compare.py` to create `trial_results.csv`, `summary.csv`, `paired_configuration_comparison.csv` and labeled loss plots. `result.json` records realized applied schedule mean and SD for each trial. Failed trials are counted separately.

## Relating results to Yuan et al.
1. Match transfer bytes, CCA implementation, link delays, bandwidth, topology, qdisc, and original loss placement to the original baseline.
2. Verify *constant* 2% E2E and PEP outcomes against the corresponding original Yuan condition, ideally by importing original trial data into a separate comparison table. This package does NOT contain Yuan's full raw reference dataset and does not assert reproduction.
3. Within this project compare matched constant vs dynamic E2E and PEP outcomes, and compute PEP/E2E throughput ratio and success rates. Compare that ratio to the original paper's split-throughput heuristic only for matching topology and CCA.
4. Compare ratio changes, not only absolute throughputs; use trial-level uncertainty intervals and account for failures. Avoid claiming statistical significance from summary means alone.
5. For a fair *identical loss schedule* pair, this package uses the same seed and trial index across PEP/E2E. **Different transfer durations mean the realized prefix of that schedule may differ**. Check realized trace summaries; compare fixed-duration schedules or use matched time windows for stronger control.

## Limits
The experiment has NOT been run with Mininet in this environment. The 2023 model is adapted, not reproduced exactly. No universal SD is established by cited literature. The AR(1) controller changes window-level configured loss; it does not implement per-packet Gilbert–Elliott burst correlations. The CSV outputs alone cannot establish that split connections are statistically superior; run trials and analyze uncertainty first.
