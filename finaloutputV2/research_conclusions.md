# Final research conclusions

Validated configurations: 112; raw measurements: 2240.

## Hypothesis 1 — change in gain under time-varying loss

- QUIC BBRv1: 0/6 conditions reject H0 after Holm adjustment; 0 positive, 0 negative. Non-rejection does not establish equivalence.
- QUIC CUBIC: 3/6 conditions reject H0 after Holm adjustment; 1 positive, 2 negative. Non-rejection does not establish equivalence.
  - 20 ms, 2% loss, CV 0.25: difference -53.122; adjusted p=0.000102991.
  - 20 ms, 2% loss, CV 0.5: difference -48.637; adjusted p=0.00139186.
  - 20 ms, 4% loss, CV 0.25: difference 41.484; adjusted p=0.00116545.
- TCP BBR: 0/4 conditions reject H0 after Holm adjustment; 0 positive, 0 negative. Non-rejection does not establish equivalence.
- TCP CUBIC: 0/6 conditions reject H0 after Holm adjustment; 0 positive, 0 negative. Non-rejection does not establish equivalence.

## Hypothesis 2 — split vs end-to-end under time-varying loss

- QUIC BBRv1: 5/6 conditions reject H0 after Holm adjustment; 5 positive, 0 negative. Non-rejection does not establish equivalence.
  - 20 ms, 1% loss, CV 0.25: difference 0.236; adjusted p=6.39287e-11.
  - 20 ms, 2% loss, CV 0.25: difference 0.302; adjusted p=7.32907e-07.
  - 20 ms, 2% loss, CV 0.5: difference 0.209; adjusted p=2.13697e-05.
  - 20 ms, 3% loss, CV 0.25: difference 0.324; adjusted p=2.75976e-05.
  - 20 ms, 4% loss, CV 0.25: difference 0.562; adjusted p=0.00016233.
- QUIC CUBIC: 6/6 conditions reject H0 after Holm adjustment; 5 positive, 1 negative. Non-rejection does not establish equivalence.
  - 100 ms, 2% loss, CV 0.25: difference -0.870; adjusted p=0.019032.
  - 20 ms, 1% loss, CV 0.25: difference 0.914; adjusted p=0.0178943.
  - 20 ms, 2% loss, CV 0.25: difference 1.983; adjusted p=3.06544e-07.
  - 20 ms, 2% loss, CV 0.5: difference 2.057; adjusted p=2.16743e-06.
  - 20 ms, 3% loss, CV 0.25: difference 2.486; adjusted p=2.477e-07.
  - 20 ms, 4% loss, CV 0.25: difference 2.587; adjusted p=1.8917e-11.
- TCP BBR: 4/4 conditions reject H0 after Holm adjustment; 4 positive, 0 negative. Non-rejection does not establish equivalence.
  - 20 ms, 1% loss, CV 0.25: difference 0.161; adjusted p=0.0178943.
  - 20 ms, 2% loss, CV 0.25: difference 0.208; adjusted p=4.23524e-05.
  - 20 ms, 3% loss, CV 0.25: difference 0.460; adjusted p=1.10106e-05.
  - 20 ms, 4% loss, CV 0.25: difference 0.459; adjusted p=4.4483e-05.
- TCP CUBIC: 6/6 conditions reject H0 after Holm adjustment; 6 positive, 0 negative. Non-rejection does not establish equivalence.
  - 100 ms, 2% loss, CV 0.25: difference 0.158; adjusted p=1.10106e-05.
  - 20 ms, 1% loss, CV 0.25: difference 1.914; adjusted p=1.29263e-09.
  - 20 ms, 2% loss, CV 0.25: difference 1.236; adjusted p=3.36145e-14.
  - 20 ms, 2% loss, CV 0.5: difference 1.386; adjusted p=1.7909e-08.
  - 20 ms, 3% loss, CV 0.25: difference 0.921; adjusted p=5.51484e-14.
  - 20 ms, 4% loss, CV 0.25: difference 0.738; adjusted p=1.14776e-11.

## Limitations
- TCP split is measured; QUIC split is predicted as the minimum of independently measured segment throughputs per trial. Proxy overhead and interactions are not modeled.
- Reduced 10 Mbps grid; CV 0.50 and 100 ms have limited coverage; no generalization to untested conditions.
- Matching seed/schedule is not identical realized packet drops; transfer duration changes exposure. Pairing and normality diagnostics should be reviewed.
- Confidence intervals are unadjusted; Holm families are defined across all four algorithms and may differ from prior QUIC-only results.
- Cross-protocol tests are exploratory; repeated conditions and differing measurement methods limit interpretation.
- Original-paper replication requires separate original-paper comparison files; the dynamic project archive does not contain those comparison CSVs.